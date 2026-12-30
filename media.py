"""Read WXR and cache verified local copies. Untrusted hosts require explicit opt-in."""

import ipaddress
import json
import re
import socket
import warnings
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from defusedxml import ElementTree as ET
from PIL import Image


def get(x, k):
    return (x.findtext("{*}" + k) or "").strip()


def digest(data):
    return sha256(data).hexdigest()


def read(xml):
    ch = ET.parse(xml).find("channel")
    if ch is None:
        raise ValueError("Missing WXR channel")
    site = get(ch, "link")
    parsed = urlsplit(site)
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
    ):
        raise ValueError("Expected an HTTP or HTTPS site link in the WXR channel")
    return (
        site.rstrip("/") + "/",
        [
            x
            for x in ch.findall("item")
            if get(x, "post_type") in ("post", "page") and get(x, "status") != "trash"
        ],
        [x for x in ch.findall("item") if get(x, "post_type") == "attachment"],
    )


def absolute(site, url):
    u = urlsplit(urljoin(site, url.strip()))
    if u.scheme not in ["http", "https"] or not u.hostname or u.username:
        return ""
    return urlunsplit(("https", u.netloc.lower(), u.path, u.query, ""))


def collect(site, posts, attachments):
    urls = {get(x, "attachment_url") for x in attachments}
    for p in posts:
        doc = BeautifulSoup(get(p, "encoded"), "html.parser")
        for t in doc.select("img[src],video[src],audio[src],source[src],a[href]"):
            u = t.get("href" if t.name == "a" else "src", "")
            if t.name != "a" or re.search(
                r"\.(jpe?g|webp|png|gif|pdf|mp4|mp3)(\?|$)", u, re.IGNORECASE
            ):
                urls.add(u)
    return sorted({absolute(site, u) for u in urls if u} - {""})


def fetch(url, *, site_host, external=False, limit=80000000):
    with requests.Session() as s:
        for _ in range(6):
            u = urlsplit(url)
            if (
                u.scheme != "https"
                or not u.hostname
                or u.port not in (None, 443)
                or u.username is not None
            ):
                raise ValueError("unsupported URL")
            if u.hostname != site_host and not external:
                raise ValueError("external")
            if u.hostname in (
                "www.assoc-amazon.com",
                "counters.gigya.com",
                "c.gigcount.com",
            ):
                raise ValueError("tracking host")
            if any(
                not ipaddress.ip_address(a[4][0]).is_global
                for a in socket.getaddrinfo(u.hostname, 443)
            ):
                raise ValueError("nonpublic host")
            with s.get(url, timeout=(5, 15), stream=True, allow_redirects=False) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers["Location"])
                    continue
                r.raise_for_status()
                data = bytearray()
                for b in r.iter_content(65536):
                    data.extend(b)
                    if len(data) > limit:
                        raise ValueError("size limit")
                return bytes(data)
    raise ValueError("redirect limit")


def identify(b, allow_pixel=False):
    if b[4:8] == b"ftyp" and b[8:12] in (b"isom", b"mp41", b"mp42", b"avc1"):
        return {"ext": "mp4"}
    if b.startswith(b"%PDF-"):
        return {"ext": "pdf"}
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(BytesIO(b)) as im:
            if max(im.size) <= 2 and not allow_pixel:
                raise ValueError("pixel")
            ext = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}[im.format]
            im.load()
            return {"ext": ext, "width": im.width, "height": im.height}


def cache(xml, folder, external=False, audio=None, retry=False, local=None):
    local = local or {}
    site, posts, attachments = read(xml)
    folder.mkdir(exist_ok=True, parents=True)
    urls = collect(site, posts, attachments)

    def one(url):
        key = digest(url.encode())
        meta = folder / (key + ".json")
        file = folder / key
        if meta.exists():
            old = json.loads(meta.read_text())
            if (
                url not in local
                and file.exists()
                and old.get("sha256") == digest(file.read_bytes())
            ):
                return old
            if (
                not retry
                and "error" in old
                and url not in local
                and not (external and old["error"] == "external")
                and not (audio and old["error"] == "local audio needed")
                and old["error"] != "pixel"
            ):
                return old
        host = urlsplit(url).hostname
        name = unquote(urlsplit(url).path.split("/")[-1])
        info = {"url": url}
        try:
            if url in local:
                b = Path(local[url]).read_bytes()
                info.update(identify(b), origin="local backup")
            elif name.lower().endswith((".mp3", ".wav", ".m4a", ".ogg")):

                def norm(s):
                    return re.sub("[^a-z0-9]", "", s.lower())

                matches = (
                    [x for x in audio.glob("*.mp3") if norm(x.name) == norm(name)]
                    if audio
                    else []
                )
                if len(matches) != 1:
                    raise ValueError("local audio needed")
                b = matches[0].read_bytes()
                info.update(ext="mp3", origin="local audio")
            else:
                if host != urlsplit(site).hostname and not external:
                    raise ValueError("external")
                candidates = [url]
                if external and host.endswith(
                    ("static.flickr.com", "staticflickr.com")
                ):
                    candidates.insert(
                        0, "https://live.staticflickr.com" + urlsplit(url).path
                    )
                for target in candidates:
                    try:
                        b = fetch(
                            target, site_host=urlsplit(site).hostname, external=external
                        )
                        info.update(identify(b, host == urlsplit(site).hostname))
                        info["retrieved_from"] = target
                        break
                    except Exception:
                        if target == candidates[-1]:
                            raise
            file.write_bytes(b)
            info.update(sha256=digest(b), bytes=len(b))
        except (
            OSError,
            ValueError,
            KeyError,
            SyntaxError,
            Image.DecompressionBombWarning,
            Image.DecompressionBombError,
            requests.RequestException,
        ) as exc:
            info["error"] = (
                str(exc)[:120]
                if isinstance(exc, (ValueError, requests.HTTPError))
                else type(exc).__name__
            )
        meta.write_text(json.dumps(info))
        return info

    print("Media URLs:", len(urls), flush=True)
    with ThreadPoolExecutor(6) as pool:
        for n, x in enumerate(pool.map(one, urls), 1):
            if n % 100 == 0:
                print(n, flush=True)
    return urls
