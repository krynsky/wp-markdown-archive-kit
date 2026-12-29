"""One-command build into an empty location. Never overwrite an existing vault."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from archive import generate
from media import cache
from verify import verify


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, default=Path(".cache"))
    parser.add_argument(
        "--external",
        action="store_true",
        help="Include third-party image hosts from this trusted export",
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
    a = parser.parse_args()
    if a.output.exists():
        parser.error(
            "Choose a new output directory. Existing notes are never overwritten."
        )
    if not a.offline:
        cache(
            a.xml,
            a.cache,
            a.external,
            a.audio,
            a.retry,
            json.loads(a.local_map.read_text(encoding="utf-8-sig"))
            if a.local_map
            else None,
        )
    a.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=a.output.parent) as work:
        dest = Path(work) / "vault"
        summary = generate(a.xml, dest, a.cache)
        verify(dest)
        dest.rename(a.output)
        print(
            json.dumps(
                {k: v for k, v in summary.items() if k not in ("notices", "missing")},
                indent=2,
            )
        )


if __name__ == "__main__":
    build()
