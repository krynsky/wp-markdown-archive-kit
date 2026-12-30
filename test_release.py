"""Offline checks for download policy, the example site and untrusted paths."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from examples.demo import create
from media import fetch, read
from sync_archive import MANIFEST, STATE, load, merge
from verify import inside, verify


class DownloadPolicy(unittest.TestCase):
    def setUp(self):
        session = patch("media.requests.Session")
        dns = patch(
            "media.socket.getaddrinfo",
            return_value=[(None, None, None, None, ("8.8.8.8", 443))],
        )
        self.get = self.enterContext(session).return_value.__enter__.return_value.get
        self.dns = self.enterContext(dns)
        self.url = "https://fieldnotes.example/image.png"

    def redirect(self, target):
        redirect, final = MagicMock(), MagicMock()
        redirect.__enter__.return_value.headers = {"Location": target}
        redirect.__enter__.return_value.is_redirect = True
        final.__enter__.return_value.is_redirect = False
        final.__enter__.return_value.iter_content.return_value = [b"picture"]
        self.get.side_effect = [redirect, final]

    def test_external_redirect_requires_opt_in_before_lookup(self):
        self.redirect("https://cdn.example/photo")
        with self.assertRaisesRegex(ValueError, "external"):
            fetch(self.url, site_host="fieldnotes.example")
        self.dns.assert_called_once_with("fieldnotes.example", 443)
        self.assertEqual(self.get.call_count, 1)

    def test_opted_in_redirect(self):
        self.redirect("https://cdn.example/photo")
        self.assertEqual(
            fetch(self.url, site_host="fieldnotes.example", external=True), b"picture"
        )
        self.assertEqual(self.get.call_args.args[0], "https://cdn.example/photo")

    def test_relative_redirect_and_size_limit(self):
        self.redirect("/next")
        with self.assertRaisesRegex(ValueError, "size limit"):
            fetch(self.url, site_host="fieldnotes.example", limit=3)
        self.assertEqual(self.get.call_args.args[0], "https://fieldnotes.example/next")

    def test_disallowed_redirects_with_external(self):
        for target in [
            "http://cdn.example/photo",
            "https://counters.gigya.com/photo",
            "https://cdn.example:8080/photo",
        ]:
            with self.subTest(target=target):
                self.get.reset_mock()
                self.redirect(target)
                with self.assertRaises(ValueError):
                    fetch(self.url, site_host="fieldnotes.example", external=True)
                self.assertEqual(self.get.call_count, 1)

    def test_private_address_blocked(self):
        self.dns.return_value = [(None, None, None, None, ("127.0.0.1", 443))]
        with self.assertRaisesRegex(ValueError, "nonpublic"):
            fetch(self.url, site_host="fieldnotes.example", external=True)
        self.get.assert_not_called()


class ArchiveSafety(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.xml = self.root / "site.xml"
        self.vault = self.root / "Field Notes"

    def cli(self, *args):
        return subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("build.py")),
                self.xml,
                self.vault,
                "--cache",
                self.root / "cache",
                *args,
            ],
            check=False,
            capture_output=True,
        )

    def test_invalid_export_is_rejected_before_install(self):
        for data in (
            "<rss>",
            "<rss/>",
            "<rss><channel/></rss>",
            "<rss><channel><link>bad</link></channel></rss>",
        ):
            with self.subTest(data=data):
                self.xml.write_text(data)
                result = self.cli("--offline")
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertFalse(self.vault.exists())

    def test_duplicate_id(self):
        item = "<item><post_id>1</post_id><post_type>post</post_type></item>"
        self.xml.write_text(
            f"<rss><channel><link>https://site.example/</link>{item}{item}</channel></rss>"
        )
        with self.assertRaisesRegex(ValueError, "Duplicate WordPress ID"):
            merge(self.xml, None, self.root)

    def test_local_paths(self):
        for name in (
            ".",
            "../outside",
            "/absolute",
            ".obsidian/app.json",
            str(self.root / "other"),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inside(self.root, name)

    def test_demo_privacy_and_paths(self):
        sample = self.root / "sample"
        create(sample)
        self.xml = sample / "field-notes.xml"
        _, items, _ = read(self.xml)
        self.assertEqual(len(items), 10)
        result = self.cli("--local-map", sample / "map.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        verify(self.vault)
        manifest = load(self.vault / MANIFEST)
        self.assertEqual(
            (manifest["format"], manifest["version"]), ("wordpress-archive-kit", 1)
        )
        self.assertEqual(len(manifest["items"]), 10)
        html = (self.vault / "index.html").read_text(encoding="utf8")
        data, _ = json.JSONDecoder().raw_decode(html.split("const posts = ", 1)[1])
        self.assertEqual(sorted(p["id"] for p in data), list(range(1, 8)))
        self.assertEqual(sum(bool(p["cover"]) for p in data), 6)
        public = [self.vault / "Home.md", *self.vault.glob("Indexes/*.md")]
        views = html + "".join(f.read_text(encoding="utf8") for f in public)
        for needle in (
            "Unfinished route",
            "Private log",
            "Locked journal",
            "Draft itinerary",
            "Private itinerary",
            "Protected itinerary",
            "demo-only",
            "ferry bell",
        ):
            self.assertNotIn(needle, views)
        self.assertNotIn("demo-only", (self.vault / STATE).read_text(encoding="utf8"))
        first = next(i for i in manifest["items"] if i["wordpress_id"] == 1)
        for field in ("source_path", "comments_path", "image", "path", "text_path"):
            with self.subTest(field=field):
                prior = first[field]
                first[field] = "../outside.json"
                (self.vault / MANIFEST).write_text(
                    json.dumps(manifest), encoding="utf8"
                )
                with self.assertRaisesRegex(ValueError, "Unsafe generated path"):
                    verify(self.vault)
                first[field] = prior
