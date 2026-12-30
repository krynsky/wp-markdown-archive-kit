import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote

import yaml


def inside(root, name):
    if (
        not name
        or not Path(name).parts
        or Path(name).anchor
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


def verify(root):
    root = root.resolve()

    def data(f):
        return json.loads(inside(root, f).read_text(encoding="utf8"))

    def check(f, h):
        if sha256(inside(root, f).read_bytes()).hexdigest() != h:
            raise ValueError(f)

    m = data("Metadata/manifest.json")
    check(m["media_path"], m["media_sha256"])
    files = data(m["media_path"])
    for d in files.values():
        if "path" in d:
            check(d["path"], d["sha256"])
    ids = {e["wordpress_id"] for e in m["items"]}
    if len(ids) != len(m["items"]):
        raise ValueError("Duplicate id")
    for e in m["items"]:
        check(e["path"], e["sha256"])
        check(e["text_path"], e["text_sha256"])
        if e.get("image") and not inside(root, e["image"]).is_file():
            raise ValueError("Missing featured image")
        if e["comments"] and len(data(e["comments_path"])) != e["comments"]:
            raise ValueError("Incorrect comment count")
        if e["comments"]:
            check(e["comments_path"], e["comments_sha256"])
        if set(e["links"]) - ids:
            raise ValueError("Missing link")
        if (
            sha256(data(e["source_path"])["html"].encode()).hexdigest()
            != e["source_html_sha256"]
        ):
            raise ValueError("source")
        text = inside(root, e["path"]).read_text(encoding="utf8")
        _, head, body = text.split("---\n", 2)
        if yaml.safe_load(head)["wordpress_id"] != e["wordpress_id"]:
            raise ValueError("frontmatter")
        if (
            sha256(
                body.split("<!-- archive-navigation -->")[0].strip().encode()
            ).hexdigest()
            != e["body_sha256"]
        ):
            raise ValueError("body")
    missing = []
    n = 0
    for f in root.rglob("*.md"):
        if f.relative_to(root).parts[0].lower() == ".obsidian":
            continue
        s = inside(root, f.relative_to(root).as_posix()).read_text(encoding="utf8")
        if re.search(r"WPKIT\d+END|<script\b|<iframe\b", s, re.IGNORECASE):
            raise ValueError(str(f))
        for dest in re.findall(r"\]\(([^)\n]*)\)", s):
            if dest.startswith(("#", "http:", "https:", "mailto:", "tel:")):
                continue
            n += 1
            relative = Path(unquote(dest.split("#")[0]))
            if relative.anchor:
                missing.append((f.name, dest))
                continue
            file = (f.parent / relative).resolve()
            if not file.is_relative_to(root.resolve()) or not file.is_file():
                missing.append((f.name, dest))
    if missing:
        raise ValueError((len(missing), missing[:8]))
    yaml.safe_load(inside(root, "Dashboard.base").read_text(encoding="utf8"))
    print(len(ids), "records,", n, "local links validated")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
