"""One-way WXR upserts. Stage a complete snapshot, commit only changed managed files."""

import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring

from archive import generate, js
from media import cache, digest, get, read
from verify import verify

STATE = "Metadata/import-state.json"
MANIFEST = "Metadata/manifest.json"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def checksum(path):
    return digest(path.read_bytes()) if path.is_file() else None


def compact(item):
    """Retain only WXR fields used by the converter. No passwords, commenter IPs or emails."""
    allowed = {
        "post_id",
        "post_type",
        "status",
        "post_name",
        "title",
        "creator",
        "link",
        "category",
        "encoded",
        "post_date",
        "post_date_gmt",
        "post_modified",
        "post_modified_gmt",
        "post_password",
        "post_parent",
        "attachment_url",
        "postmeta",
        "comment",
    }
    fields = {
        "id",
        "parent",
        "type",
        "approved",
        "author",
        "author_url",
        "date",
        "date_gmt",
        "content",
    }
    result = ET.Element("item")
    for child in item:
        name = child.tag.split("}")[-1]
        if name not in allowed:
            continue
        if name == "postmeta":
            key = get(child, "meta_key")
            if key not in (
                "_thumbnail_id",
                "_wp_attachment_image_alt",
            ) and not key.startswith("_oembed_"):
                continue
            meta = ET.SubElement(result, "postmeta")
            ET.SubElement(meta, "meta_key").text = key
            ET.SubElement(meta, "meta_value").text = get(child, "meta_value")
        elif name == "comment":
            comment = ET.SubElement(result, "comment")
            for key in sorted(fields):
                ET.SubElement(comment, "comment_" + key).text = get(
                    child, "comment_" + key
                )
        else:
            attr = child.attrib if name == "category" else {}
            ET.SubElement(result, child.tag, attr).text = (
                "protected" if name == "post_password" and child.text else child.text
            )
    return ET.tostring(result, encoding="unicode")


def merge(xml, prior, work):
    site, posts, attachments = read(xml)
    if prior and site != prior["site"]:
        raise ValueError("Export site does not match this vault")
    records = dict(prior["records"]) if prior else {}
    seen = set()
    skipped = []
    for item in posts + attachments:
        key = str(int(get(item, "post_id")))
        if key in seen:
            raise ValueError("Duplicate WordPress ID " + key)
        seen.add(key)
        if key in records:
            old = fromstring(records[key])
            if get(old, "post_type") != get(item, "post_type"):
                raise ValueError("WordPress ID changed type: " + key)
            for field in ("post_modified_gmt", "post_modified"):
                a, b = get(old, field), get(item, field)
                if a and b and not a.startswith("0000") and not b.startswith("0000"):
                    if b < a:
                        skipped.append(int(key))
                    break
            if int(key) in skipped:
                continue
        records[key] = compact(item)
    doc = ET.Element("rss")
    ch = ET.SubElement(doc, "channel")
    ET.SubElement(ch, "link").text = site
    for value in records.values():
        ch.append(fromstring(value))
    merged = work / "merged.xml"
    ET.ElementTree(doc).write(merged, encoding="utf-8", xml_declaration=True)
    return merged, records, skipped


def seed_media(root, folder):
    """A vault remains updatable after moving it or losing the download cache."""
    for url, info in load(root / "Metadata/media.json").items():
        if "path" not in info:
            continue
        key = digest(url.encode())
        meta = folder / (key + ".json")
        if meta.exists() and (folder / key).exists():
            continue
        src = inside(root, info["path"])
        if checksum(src) != info["sha256"]:
            raise ValueError("Cannot reuse modified or missing asset " + info["path"])
        folder.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, folder / key)
        js(meta, {k: v for k, v in info.items() if k not in ("path", "attachments")})


def inside(root, name):
    if (
        not name
        or Path(name).is_absolute()
        or ".." in Path(name).parts
        or Path(name).parts[0].lower() == ".obsidian"
    ):
        raise ValueError("Unsafe generated path: " + name)
    target = root / name
    if target.resolve() != target.absolute() or not target.resolve().is_relative_to(
        root.resolve()
    ):
        raise ValueError("Symlink or path outside vault: " + name)
    return target


def inventory(dest):
    return {
        p.relative_to(dest).as_posix(): checksum(p)
        for p in dest.rglob("*")
        if p.is_file()
        and ".obsidian" not in p.parts
        and p != dest / STATE
        and p != dest / "Dashboard.base"
    }


def plan(root, old, new):
    changes = []
    conflicts = []
    local = []
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        actual = checksum(inside(root, name))
        if a == b:
            if actual != a:
                local.append(name)
            continue
        if actual == b:
            continue
        if actual != a:
            conflicts.append(name)
        else:
            changes.append(name)
    return changes, conflicts, local


def install(root, dest, old, changes):
    """Back up touched files outside the vault. Commit state last and roll back on errors."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    backup = root.parent / (root.name + " backups") / stamp
    backup.mkdir(parents=True)
    written = []
    js(
        backup / "changes.json",
        {"files": changes, "created": [n for n in changes if n not in old]},
    )
    try:
        for name in sorted(changes, key=lambda n: (n == STATE, n == MANIFEST)):
            target = inside(root, name)
            if checksum(target) != old.get(name):
                raise ValueError("Changed during update: " + name)
            if name in old:
                saved = backup / "previous" / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, saved)
            src = dest / name
            if src.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(src, target)
            else:
                target.unlink()
            written.append(name)
    except BaseException:
        for name in reversed(written):
            if name in old:
                shutil.copy2(backup / "previous" / name, root / name)
            else:
                (root / name).unlink()
        raise
    return backup


def run(a, work):
    root = a.output.resolve()
    dest = work / "vault"
    prior = None
    current = None
    state_hash = None
    if a.update:
        current = load(root / MANIFEST)
        if current.get("format") != "wordpress-archive-kit" or current["version"] != 1:
            raise ValueError("Unsupported WordPress Markdown Archive Kit vault")
        state_hash = checksum(root / STATE)
        if state_hash:
            prior = load(root / STATE)
            if prior["site"] != current["site"] or prior["files"][MANIFEST] != checksum(
                root / MANIFEST
            ):
                raise ValueError("Manifest differs from the last import")
        elif checksum(a.xml) != current["input_sha256"]:
            raise ValueError(
                "Initialize this older vault with --update and its original, unchanged WXR first"
            )
    merged, records, skipped = merge(a.xml, prior, work)
    if a.update:
        if read(merged)[0] != current["site"]:
            raise ValueError("Wrong site")
        seed_media(root, a.cache)
    if not a.offline:
        cache(
            merged,
            a.cache,
            a.external,
            a.audio,
            a.retry,
            json.loads(a.local_map.read_text(encoding="utf-8-sig"))
            if a.local_map
            else None,
        )
    source_hash = (
        current["input_sha256"]
        if prior and records == prior["records"]
        else checksum(a.xml)
    )
    report = generate(merged, dest, a.cache, input_hash=source_hash)
    verify(dest)
    manifest = load(dest / MANIFEST)
    files = inventory(dest)
    js(
        dest / STATE,
        {"version": 1, "site": manifest["site"], "records": records, "files": files},
    )
    if not a.update:
        dest.rename(a.output)
        return {k: v for k, v in report.items() if k not in ("notices", "missing")}
    if not prior:
        # A legacy baseline must reproduce every managed byte before it can be adopted.
        for name, h in files.items():
            if checksum(inside(root, name)) != h:
                raise ValueError(
                    "Legacy snapshot differs from regenerated file: " + name
                )
    old = dict(prior["files"] if prior else files)
    if state_hash:
        old[STATE] = state_hash
    files[STATE] = checksum(dest / STATE)
    changes, conflicts, local = plan(root, old, files)
    before = {e["wordpress_id"]: e for e in current["items"]}
    after = {e["wordpress_id"]: e for e in manifest["items"]}
    if before.keys() - after.keys():
        raise ValueError("Update would drop existing posts")
    result = {
        "added": sorted(after.keys() - before.keys()),
        "updated": sorted(k for k in before if before[k] != after[k]),
        "skipped_older": skipped,
        "files_changed": len(changes),
        "conflicts": conflicts,
        "local_changes_kept": local,
        "dry_run": a.dry_run,
    }
    if changes and not a.dry_run and not conflicts:
        result["backup"] = str(install(root, dest, old, changes))
    return result
