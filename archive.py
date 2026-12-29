"""Transform a WXR file into a portable Markdown archive and a machine-readable manifest."""

import html
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit
from xml.sax.saxutils import escape

import yaml
from bs4 import BeautifulSoup
from ftfy import fix_encoding

from media import absolute, collect, digest, get, read

HERE = Path(__file__).resolve().parent


def plain(s):
    return (
        BeautifulSoup(s, "html.parser").get_text(" ", strip=True)
        if "<" in s
        else html.unescape(s)
    )


def safe(s):
    return (
        re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*#\[\]\^%\x00-\x1f]', " ", s))
        .strip(" .")[:98]
        .rstrip(" .")
    )


def label(t):
    return re.sub(r"[\[\]\r\n]", " ", t).strip()


def link(name, url):
    return "[" + label(name) + "](" + quote(url, safe="/:%?&=,+@~#;$!-._") + ")"


def rel(src, target):
    return os.path.relpath(target, Path(src).parent).replace("\\", "/")


def note(src, e):
    return link(e["title"], rel(src, e["path"]))


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((s.strip() + "\n").encode())
    return digest(p.read_bytes())


def js(p, obj):
    return write(p, json.dumps(obj, ensure_ascii=False, indent=2))


def timestamp(t):
    return t.replace(" ", "T") if t and not t.startswith("0000") else None


def metas(p):
    return {get(m, "meta_key"): get(m, "meta_value") for m in p.findall("{*}postmeta")}


def slug(s):
    return re.sub(r"[^\w/-]+", "-", s.lower()).strip("-/") or "other"


def record(site, p):
    key = int(get(p, "post_id"))
    status = get(p, "status")
    kind = get(p, "post_type")
    title = fix_encoding(html.unescape(get(p, "title"))) or f"Untitled {key}"
    date = timestamp(get(p, "post_date"))
    year = int(date[:4]) if date else None
    public = status == "publish" and not get(p, "post_password")
    group = ("Posts" if kind == "post" else "Pages") if public else "Drafts"
    name = safe(title) or "Untitled"

    def cats(d):
        return [
            t.text for t in p.findall("category") if t.get("domain") == d and t.text
        ]

    tags = cats("post_tag")
    return {
        "id": site + "#wp-" + str(key),
        "wordpress_id": key,
        "title": title,
        "site": site,
        "type": "blog-post" if kind == "post" else "page",
        "source_platform": "wordpress",
        "content_type": "blog_post" if kind == "post" else "web_page",
        "status": status,
        "public": public,
        "source": get(p, "link"),
        "slug": get(p, "post_name"),
        "author": get(p, "creator"),
        "created": date[:10] if date else None,
        "year": year,
        "published": date if status == "publish" else None,
        "post_date": date,
        "post_date_gmt": timestamp(get(p, "post_date_gmt")),
        "modified": timestamp(get(p, "post_modified")),
        "modified_gmt": timestamp(get(p, "post_modified_gmt")),
        "categories": cats("category"),
        "tags": list(dict.fromkeys(slug(t) for t in tags)),
        "original_tags": tags,
        "excerpt": plain(
            p.findtext("{http://wordpress.org/export/1.2/excerpt/}encoded") or ""
        ),
        "path": f"{group}/{year or 'Undated'}/{name} - {key}.md",
    }


def comments(p):
    keys = [
        "comment_id",
        "comment_parent",
        "comment_type",
        "comment_approved",
        "comment_author",
        "comment_author_url",
        "comment_date",
        "comment_date_gmt",
        "comment_content",
    ]
    return [{k[8:]: get(c, k) for k in keys} for c in p.findall("{*}comment")]


def prepare_media(site, posts, attachments, cache, out):
    media = {}
    for u in collect(site, posts, attachments):
        key = digest(u.encode())
        meta = cache / (key + ".json")
        d = (
            json.loads(meta.read_text())
            if meta.exists()
            else {"url": u, "error": "not cached"}
        )
        if "sha256" in d:
            ext = d["ext"]
            folder = {"mp3": "Audio", "mp4": "Videos", "pdf": "Documents"}.get(
                ext, "Images"
            )
            stem = (
                re.sub("[^A-Za-z0-9_-]", "-", Path(unquote(urlsplit(u).path)).stem)[:43]
                or "media"
            )
            path = f"Assets/{folder}/{stem}-{d['sha256'][:12]}.{ext}"
            dst = out / path
            dst.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(cache / key, dst)
            if digest(dst.read_bytes()) != d["sha256"]:
                raise ValueError("Corrupt cache: " + u)
            d["path"] = path
        media[u] = d
    for a in attachments:
        u = absolute(site, get(a, "attachment_url"))
        if u in media:
            media[u].setdefault("attachments", []).append(
                {
                    "wordpress_id": get(a, "post_id"),
                    "parent": get(a, "post_parent"),
                    "title": get(a, "title"),
                    "alt": metas(a).get("_wp_attachment_image_alt", ""),
                    "caption": plain(
                        a.findtext("{http://wordpress.org/export/1.2/excerpt/}encoded")
                        or ""
                    ),
                    "original": get(a, "attachment_url"),
                }
            )
    return media


def urlkey(u):
    t = urlsplit(u)
    q = parse_qs(t.query)
    return (t.hostname or "").removeprefix("www."), (
        "?p=" + q["p"][0] if "p" in q else unquote(t.path).rstrip("/")
    )


def youtube(u):
    v = urlsplit(u)
    host = (v.hostname or "").removeprefix("www.").removeprefix("m.")
    if host not in ["youtube.com", "youtu.be", "youtube-nocookie.com"]:
        return
    code = (
        parse_qs(v.query).get("v", [""])[0]
        if v.path == "/watch"
        else v.path.split("/")[-1].split("&")[0]
    )
    if re.fullmatch("[a-zA-Z0-9_-]{11}", code):
        return code


def twitter(u):
    return re.search(r"^https?://(?:www\.)?(?:twitter|x)\.com/[\w]+/status/(\d+)", u)


def xcache(p):
    result = {}
    for k, v in metas(p).items():
        if k.startswith("_oembed_") and "twitter-tweet" in v:
            doc = BeautifulSoup(v, "html.parser")
            for a in doc.select("a[href]"):
                t = twitter(a["href"])
                if t and doc.p:
                    result[t[1]] = fix_encoding(doc.p.get_text(" ", strip=True))
    return result


def prepare(p, e, media, targets):
    """Protect structured blocks with inert tokens while Lonekorean handles markup."""
    site = e["site"]
    tokens = {}
    refs = []
    embeds = []
    edges = set()
    warnings = []
    cached = xcache(p)

    def token(text):
        key = "WPKIT" + str(len(tokens)) + "END"
        tokens[key] = text
        return key

    def asset(url):
        return media.get(absolute(site, url), {})

    def embed(u):
        u = html.unescape(u.strip())
        yt = youtube(u)
        tw = twitter(u)
        if yt:
            embeds.append({"provider": "youtube", "id": yt, "url": u})
            watch = "https://www.youtube.com/watch?v=" + yt
            return (
                "![]("
                + watch
                + ")\n\n"
                + link(
                    "Watch on YouTube",
                    u if "/watch?" in u or "youtu.be/" in u else watch,
                )
            )
        if tw:
            text = cached.get(tw[1], "")
            embeds.append(
                {"provider": "x", "id": tw[1], "url": u, "archived_text": text}
            )
            return (
                "![]("
                + u
                + ")\n\n"
                + (
                    "> **Archived excerpt** · "
                    + html.escape(label(text), quote=False)
                    + "\n>\n"
                    if text
                    else ""
                )
                + "> "
                + link("Original post on X", u)
            )
        embeds.append({"provider": "external", "url": u})
        return link("External media · " + str(urlsplit(u).hostname), u)

    def destination(h):
        u = urljoin(site, h)
        d = asset(u)
        if d.get("path"):
            return rel(e["path"], d["path"])
        other = targets.get(urlkey(u))
        if other and other["public"] and not h.startswith("#"):
            edges.add(other["wordpress_id"])
            return rel(e["path"], other["path"]) + (
                "#" + urlsplit(h).fragment if "#" in h else ""
            )
        return u if not h.startswith("#") else h

    def shortcode(m):
        a = re.search(r'caption="([^"]+)"', m[1])
        content = m[2].strip()
        if a:
            caption = a[1]
        else:
            pair = re.match(
                r"((?:<a\b[^>]*>\s*)?<img\b[^>]*>(?:\s*</a>)?)(.*)",
                content,
                re.DOTALL | re.IGNORECASE,
            )
            if not pair:
                return content
            content, caption = pair[1], pair[2].strip()
        return (
            "<figure>" + content + "<figcaption>" + caption + "</figcaption></figure>"
        )

    raw = re.sub(
        r"\[caption([^\]]*)\](.*?)\[/caption\]",
        shortcode,
        get(p, "encoded"),
        flags=re.DOTALL | re.IGNORECASE,
    )
    raw = re.sub(
        r'\[flickr-gallery [^\]]*photoset="(\d+)"[^\]]*\]',
        r'<a href="https://www.flickr.com/photos/redirect/sets/?set_id=\1">Flickr photo set \1</a>',
        raw,
    )
    raw = re.sub(
        r"\[flickr[^\]]*\](.*?)\[/flickr\]", r'<a href="\1">Flickr photo</a>', raw
    )
    # Classic posts can use a single newline for every verse or list line.
    raw = fix_encoding(raw.replace("<!--more-->", ""))
    if not re.search(
        r"<(?:p|div|figure|pre|ul|table|br|blockquote|h[1-6])\b", raw, re.IGNORECASE
    ):
        raw = re.sub(r"(?<!\n)\n(?!\n)", "<br>", raw)
    doc = BeautifulSoup(raw, "html.parser")
    for t in doc.select("script,style,noscript"):
        if t.name == "script":
            warnings.append("script omitted")
        t.decompose()
    for t in doc.select(
        "figure.wp-block-embed,figure.wp-block-embed-youtube,blockquote.twitter-tweet"
    ):
        u = t.get_text(strip=True)
        if t.name == "blockquote" and t.select("a[href]"):
            u = t.select("a[href]")[-1]["href"]
        if u.startswith(("https://", "http://")):
            t.replace_with("\n\n" + token(embed(u)) + "\n\n")
    for t in doc.select("object,iframe,embed"):
        if not any(parent is doc for parent in t.parents):
            continue
        inner = t.select_one("embed[src],param[name=movie]")
        u = (
            t.get("src")
            or t.get("data")
            or (inner and (inner.get("src") or inner.get("value")))
        )
        if u and "rcm.amazon.com" in u:
            warnings.append("advertising omitted")
            t.decompose()
            continue
        if u and absolute(site, u):
            t.replace_with("\n\n" + token(embed(urljoin(site, u))) + "\n\n")
        else:
            warnings.append("legacy embed missing URL")
            t.decompose()
    for t in doc.select("img,video,audio"):
        source = t.find("source")
        u = t.get("src") or (source and source.get("src")) or ""
        a = t.find_parent("a", href=True)
        fig = t.find_parent("figure")
        cap = fig.find("figcaption") if fig else t.find_next_sibling("figcaption")
        d = asset(u)
        alt = label(t.get("alt", ""))
        ref = {
            "kind": t.name,
            "url": u,
            "media": absolute(site, u),
            "alt": alt,
            "caption": cap.get_text(" ", strip=True) if cap else "",
            "path": d.get("path"),
        }
        refs.append(ref)
        if d.get("width", 99) <= 2 and d.get("height", 99) <= 2:
            text = ""
        elif d.get("path"):
            target = rel(e["path"], d["path"])
            text = "!" + link(alt, target)
            if t.name != "img":
                text += "\n\n" + link("Open " + t.name, target)
        elif "plugins/lifestream/images/" in u or d.get("error") in [
            "tracking host",
            "pixel",
        ]:
            text = ""
        else:
            text = (
                link(alt or "Unavailable " + t.name, absolute(site, u))
                if u and absolute(site, u)
                else ""
            )
        if a and len(a.select("img")) == 1 and not a.get_text(strip=True):
            href = a["href"]
            ref["link"] = href
            if (
                text.startswith("!")
                and href
                and not href.lower().startswith("javascript:")
            ):
                text = (
                    "[" + text + "](" + quote(destination(href), safe="/:?&%=+#") + ")"
                )
            elif href and absolute(site, href):
                text = link(alt or "Original link", destination(href))
            t = a
        t.replace_with(
            ("\n\n" if t.name in ["audio", "video"] else "") + token(text)
            if text
            else ""
        )
    for t in doc.select("figcaption"):
        val = t.get_text(" ", strip=True)
        a = t.find("a", href=True)
        if a and a.get_text(strip=True) == val:
            val = link(val, destination(a["href"]))
        if val:
            t.replace_with("\n\n" + token("*" + val + "*") + "\n\n")
        else:
            t.decompose()
    for a in doc.select("a[href]"):
        a.attrs.pop("title", None)
        href = a["href"].strip()
        if urlsplit(href).scheme not in ("", "http", "https", "mailto", "tel"):
            a.unwrap()
            continue
        a["href"] = quote(destination(href), safe=":/?&%=+@#!,;")
    for t in doc.select("table"):
        if t.find("img") or "WPKIT" in str(t) or not t.find("th"):
            for cell in t.select("td,th"):
                cell.insert_after("\n\n")
                cell.unwrap()
            t.unwrap()
    e.update(
        media=refs, embeds=embeds, links=sorted(edges), notices=dict(Counter(warnings))
    )
    return str(doc), tokens


def convert(batch):
    # Synthetic input keeps titles, user paths, and draft slugs out of the CLI filenames.
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "input.xml"
        dest = Path(folder) / "converted"
        rows = [
            '<rss xmlns:wp="http://wordpress.org/export/1.2/" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
        ]
        for key, (body, _) in batch.items():
            rows.append(
                f"<item><title>{key}</title><pubDate>Thu, 01 Jan 1970 00:00:00 +0000</pubDate><wp:post_id>{key}</wp:post_id><wp:post_name>wp-{key}</wp:post_name><wp:post_type>post</wp:post_type><wp:status>publish</wp:status><content:encoded>{escape(body or ' ')}</content:encoded></item>"
            )
        write(src, "".join(rows) + "</channel></rss>")
        cmd = [
            "node",
            str(HERE / "node_modules/wordpress-export-to-markdown/app.js"),
            "--wizard=false",
            "--post-folders=false",
            "--save-images=none",
            "--write-delay=1",
            "--frontmatter-fields=id",
            "--input=" + str(src),
            "--output=" + str(dest),
        ]
        r = subprocess.run(cmd, capture_output=True, check=False)
        if r.returncode:
            raise RuntimeError(
                (r.stderr + r.stdout[-600:]).decode(errors="replace")[:1200]
            )
        result = {}
        for f in dest.rglob("*.md"):
            _, head, s = f.read_text(encoding="utf8").split("---", 2)
            k = int(yaml.safe_load(head)["id"])
            tokens = batch[k][1]
            if any(t not in s for t in tokens):
                raise ValueError("lost token " + str(k))
            s = re.sub(r"WPKIT\d+END", lambda m, tokens=tokens: tokens[m[0]], s)
            result[k] = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", s).strip()
        if result.keys() != batch.keys():
            raise ValueError("post count mismatch")
        return result


def generate(xml, out, cache, input_hash=None):
    site, posts, attachments = read(xml)
    records = [record(site, p) for p in posts]
    if not records or len({e["id"] for e in records}) != len(records):
        raise ValueError("Missing posts or duplicate WP IDs")
    targets = {}
    groups = defaultdict(list)
    for e in records:
        if e["public"]:
            if e["source"]:
                groups[urlkey(e["source"])].append(e)
            targets[urlkey(site + "?p=" + str(e["wordpress_id"]))] = e
    for key, group in groups.items():
        if len(group) == 1:
            targets[key] = group[0]
    media = prepare_media(site, posts, attachments, cache, out)
    byid = {
        get(a, "post_id"): absolute(site, get(a, "attachment_url")) for a in attachments
    }
    batch = {
        e["wordpress_id"]: prepare(p, e, media, targets) for p, e in zip(posts, records)
    }
    bodies = convert(batch)
    for p, e in zip(posts, records):
        n = e["wordpress_id"]
        body = bodies[n]
        cs = comments(p)
        e["comments"] = len(cs)
        if cs:
            e["comments_path"] = f"Metadata/comments/{n}.json"
            e["comments_sha256"] = js(out / e["comments_path"], cs)
        e["source_html_sha256"] = digest(get(p, "encoded").encode())
        e["source_path"] = f"Metadata/source/{n}.json"
        js(out / e["source_path"], {"html": get(p, "encoded"), "original_id": n})
        refs = e["media"]
        es = e["embeds"]
        featured = byid.get(metas(p).get("_thumbnail_id"))
        if featured:
            e["featured_url"] = featured
        image = media.get(featured, {}).get("path") or next(
            (r["path"] for r in refs if r["kind"] == "img" and r["path"]), None
        )
        if image:
            e.update(image=image, cover="[[" + image + "]]")
        e.update(
            images=sum(r["kind"] == "img" and bool(r["path"]) for r in refs),
            videos=sum(r["kind"] == "video" for r in refs),
            audio=sum(r["kind"] == "audio" for r in refs),
            youtube=sum(r["provider"] == "youtube" for r in es),
            social=sum(r["provider"] == "x" for r in es),
        )
        if not body:
            e["notices"]["no readable body"] = 1
        front = {
            k: v
            for k, v in e.items()
            if k
            not in (
                "id",
                "media",
                "embeds",
                "links",
                "path",
                "notices",
                "comments_sha256",
                "source_html_sha256",
                "source_path",
                "comments_path",
                "original_tags",
            )
            and v is not None
            and v != ""
        }
        e["body_sha256"] = digest(body.encode())
        e["body_bytes"] = len(body.encode())
        content = (
            "---\n"
            + yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=500)
            + "---\n\n"
            + body
        )
        footer = "[Home](../../Home.md) · [Timeline](../../Indexes/Timeline.md)"
        if e["source"]:
            footer += " · " + link("Original post", e["source"])
        e["sha256"] = write(
            out / e["path"],
            content + "\n\n<!-- archive-navigation -->\n\n---\n\n" + footer,
        )
    records.sort(key=lambda e: (e["post_date"] or "", e["wordpress_id"]), reverse=True)
    public = [e for e in records if e["public"]]
    kinds = Counter(c["type"] or "comment" for p in posts for c in comments(p))
    report = {
        "status": dict(Counter(e["status"] for e in records)),
        "comments": dict(kinds),
        "duplicate_permalinks": [
            [e["wordpress_id"] for e in g] for g in groups.values() if len(g) > 1
        ],
        "duplicate_slugs": {
            s: [e["wordpress_id"] for e in records if e["slug"] == s]
            for s, n in Counter(e["slug"] for e in records).items()
            if n > 1 and s
        },
        "attachments": len(attachments),
        "attachment_files": sum("path" in media.get(u, {}) for u in byid.values()),
        "media_urls": len(media),
        "local_files": len({d["path"] for d in media.values() if d.get("path")}),
        "missing": [
            {
                "url": u,
                "reason": d["error"],
                "category": (
                    "tracking"
                    if d["error"] in ("tracking host", "pixel")
                    else "service icon"
                    if "/plugins/lifestream/images/" in u
                    else "remote media"
                ),
                "post_ids": sorted(
                    {
                        e["wordpress_id"]
                        for e in records
                        for ref in e["media"]
                        if u in (ref["media"], absolute(site, ref.get("link", "")))
                    }
                ),
            }
            for u, d in media.items()
            if "error" in d
        ],
        "linked_posts": sum(len(e["links"]) for e in records),
        "embeds": dict(Counter(x["provider"] for e in records for x in e["embeds"])),
        "cached_x": sum(
            bool(x.get("archived_text")) for e in records for x in e["embeds"]
        ),
        "notices": {e["wordpress_id"]: e["notices"] for e in records if e["notices"]},
    }
    report["missing_counts"] = dict(Counter(d["category"] for d in report["missing"]))
    report["backup_recoveries"] = sum(
        d.get("origin") == "local backup" for d in media.values()
    )
    report["duplicate_bodies"] = [
        ids
        for ids in (
            [
                e["wordpress_id"]
                for e in records
                if e["body_sha256"] == key and e["body_bytes"]
            ]
            for key in sorted({e["body_sha256"] for e in records})
        )
        if len(ids) > 1
    ]
    js(out / "Metadata/conversion-report.json", report)
    manifest = {
        "format": "wordpress-archive-kit",
        "version": 1,
        "site": site,
        "input_sha256": input_hash or digest(xml.read_bytes()),
        "media_path": "Metadata/media.json",
        "media_sha256": js(out / "Metadata/media.json", media),
        "items": records,
    }
    js(out / "Metadata/manifest.json", manifest)
    from dashboard import dashboard

    dashboard(out, site, public, write, note, link)
    subprocess.run(["node", str(HERE / "text.js"), str(out)], check=True)
    subprocess.run(["node", str(HERE / "viewer.js"), str(out)], check=True)
    return report
