"""Build or update a portable archive from a WXR export with WP Markdown Archive Kit."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError

from defusedxml.common import DefusedXmlException

from sync_archive import run


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, default=Path(".cache"))
    parser.add_argument(
        "--external",
        action="store_true",
        help="Allow third-party media hosts, including redirects, for this trusted export",
    )
    parser.add_argument(
        "--local-map",
        type=Path,
        help="JSON object mapping absolute HTTPS URLs to backup paths",
    )
    parser.add_argument(
        "--audio", type=Path, help="Folder of local MP3s matching attachment filenames"
    )
    parser.add_argument(
        "--retry", action="store_true", help="Retry previously unavailable media"
    )
    parser.add_argument(
        "--offline", action="store_true", help="Build using cached files only"
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Merge by site and WordPress ID into an existing vault",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview an update without writing to the vault",
    )
    a = parser.parse_args()
    if a.dry_run and not a.update:
        parser.error("--dry-run requires --update")
    if a.output.exists() != a.update:
        parser.error("Use --update for an existing vault or choose a new output path")
    if a.cache.resolve().is_relative_to(a.output.resolve()):
        parser.error("Keep the cache outside the vault")
    a.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=a.output.parent) as work:
        try:
            result = run(a, Path(work))
        except (ValueError, OSError, ParseError, DefusedXmlException) as exc:
            parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if result.get("conflicts"):
        raise SystemExit(2)


if __name__ == "__main__":
    build()
