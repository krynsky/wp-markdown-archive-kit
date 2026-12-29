import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote

import yaml


def verify(root):
    def data(f):
        return json.loads((root / f).read_text(encoding="utf8"))

    def check(f, h):
        target = (root / f).resolve()
        if (
            not target.is_relative_to(root.resolve())
            or sha256(target.read_bytes()).hexdigest() != h
        ):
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
        if e.get("image") and not (root / e["image"]).is_file():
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
        text = (root / e["path"]).read_text(encoding="utf8")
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
        s = f.read_text(encoding="utf8")
        if re.search(r"WPKIT\d+END|<script\b|<iframe\b", s, re.IGNORECASE):
            raise ValueError(str(f))
        for dest in re.findall(r"\]\(([^)\n]*)\)", s):
            if dest.startswith(("#", "http:", "https:", "mailto:", "tel:")):
                continue
            n += 1
            file = (f.parent / unquote(dest.split("#")[0])).resolve()
            if not file.is_relative_to(root.resolve()) or not file.is_file():
                missing.append((f.name, dest))
    if missing:
        raise ValueError((len(missing), missing[:8]))
    yaml.safe_load((root / "Dashboard.base").read_text(encoding="utf8"))
    print(len(ids), "records,", n, "local links validated")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
