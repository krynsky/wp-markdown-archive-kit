"""Offline integration tests for importing WXR snapshots into an existing vault."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from sync_archive import MANIFEST, STATE, install, inventory, load, run
from verify import verify


def item(num, body, title="Article", status="publish", changed="2025-01-01", extra=""):
    return f"""<item><title>{title}</title><link>https://example.org/{num}/</link>
    <post_id>{num}</post_id><status>{status}</status><post_type>post</post_type>
    <post_date>2020-01-01 00:00:00</post_date><post_modified>{changed} 10:00:00</post_modified>
    <encoded><![CDATA[<p>{body}</p>]]></encoded>{extra}</item>"""


class Updates(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        # Windows runners can use a short TEMP path. Match run()'s resolved vault root.
        self.root = Path(td.name).resolve()
        self.vault = self.root / "Vault"

    def apply(self, *rows, site="https://example.org/", preview=False):
        xml = self.root / "export.xml"
        xml.write_text(
            f"<rss><channel><link>{site}</link>{''.join(rows)}</channel></rss>",
            encoding="utf8",
        )
        args = SimpleNamespace(
            xml=xml,
            output=self.vault,
            cache=self.root / "cache",
            offline=True,
            update=self.vault.exists(),
            dry_run=preview,
        )
        with tempfile.TemporaryDirectory(dir=self.root) as work:
            return run(args, Path(work))

    def entries(self):
        return {e["wordpress_id"]: e for e in load(self.vault / MANIFEST)["items"]}

    def test_partial_rename_and_repeat(self):
        self.apply(
            item(1, "old"),
            item(2, '<a href="/1/">first</a>'),
            item(3, "hidden", status="draft"),
        )
        initial = self.entries()
        first = self.vault / initial[1]["path"]
        settings = self.vault / ".obsidian/app.json"
        settings.write_text("{}")
        custom = self.vault / "Personal.md"
        custom.write_text("my own note")
        rows = [
            item(1, "new body", "Retitled", changed="2026-01-01"),
            item(4, "brand new"),
        ]
        trial = self.apply(*rows, preview=True)
        self.assertEqual(trial["added"], [4])
        self.assertTrue(first.exists())
        self.assertEqual(initial, self.entries())
        done = self.apply(*rows)
        self.assertEqual(done["updated"], [1, 2])
        final = self.entries()
        self.assertEqual(set(final), {1, 2, 3, 4})
        self.assertFalse(first.exists())
        self.assertTrue(
            (Path(done["backup"]) / "previous" / initial[1]["path"]).exists()
        )
        self.assertIn(
            "Retitled", (self.vault / final[2]["path"]).read_text(encoding="utf8")
        )
        self.assertIn("new body", (self.vault / final[1]["text_path"]).read_text())
        html = (self.vault / "index.html").read_text(encoding="utf8")
        self.assertIn("brand new", html)
        self.assertNotIn("hidden draft text", html)
        self.assertEqual(settings.read_text(), "{}")
        self.assertEqual(custom.read_text(), "my own note")
        self.assertEqual(self.apply(*rows)["files_changed"], 0)
        verify(self.vault)
        older = self.apply(item(1, "obsolete"))
        self.assertEqual(older["skipped_older"], [1])
        self.assertEqual(older["files_changed"], 0)
        self.assertEqual(self.entries(), final)

    def test_local_conflict_and_site(self):
        self.apply(item(1, "original"))
        file = self.vault / self.entries()[1]["path"]
        file.write_text("local edit")
        before = inventory(self.vault)
        result = self.apply(item(1, "remote change"), item(2, "new"))
        self.assertEqual(len(result["conflicts"]), 1)
        self.assertEqual(before, inventory(self.vault))
        self.assertEqual(self.apply(item(2, "new"))["added"], [2])
        self.assertEqual(file.read_text(), "local edit")
        with self.assertRaisesRegex(ValueError, "site"):
            self.apply(item(7, "wrong blog"), site="https://other.example/")

    def test_private_and_comments(self):
        self.apply(
            item(
                9,
                "secret article",
                extra="<post_password>SECRET_PASS</post_password><comment><comment_id>3</comment_id><comment_author_email>private@example.org</comment_author_email><comment_content>Old</comment_content></comment>",
            )
        )
        for needle in ("SECRET_PASS", "private@example.org"):
            self.assertNotIn(needle, (self.vault / STATE).read_text())
        self.assertNotIn(
            "secret article", (self.vault / "index.html").read_text(encoding="utf8")
        )
        self.apply(
            item(
                9,
                "published today",
                extra="<comment><comment_id>3</comment_id><comment_content>New</comment_content></comment>",
            )
        )
        self.assertTrue(self.entries()[9]["public"])
        self.assertIn(
            "published today", (self.vault / "index.html").read_text(encoding="utf8")
        )
        self.assertEqual(
            load(self.vault / self.entries()[9]["comments_path"])[0]["content"], "New"
        )
        self.apply(item(9, "hidden draft text", status="draft"))
        self.assertNotIn(
            "hidden draft text", (self.vault / "index.html").read_text(encoding="utf8")
        )
        self.assertFalse((self.vault / "Metadata/comments/9.json").exists())
        verify(self.vault)

    def test_rollback(self):
        self.vault.mkdir()
        dest = self.root / "stage"
        dest.mkdir()
        for f in ("a", "b"):
            (self.vault / f).write_text("old")
            (dest / f).write_text("changed")
        import os

        replace = os.replace

        def unreliable(src, target):
            if target.name == "b":
                raise PermissionError("simulated failure")
            replace(src, target)

        with (
            patch("sync_archive.os.replace", side_effect=unreliable),
            self.assertRaisesRegex(PermissionError, "simulated failure"),
        ):
            install(self.vault, dest, inventory(self.vault), ["a", "b"])
        self.assertEqual((self.vault / "a").read_text(), "old")
        self.assertEqual((self.vault / "b").read_text(), "old")
