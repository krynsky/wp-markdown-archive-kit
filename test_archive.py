"""Offline regression test with no material from any real blog."""

import tempfile
import unittest
from pathlib import Path

from defusedxml import ElementTree as ET
from PIL import Image

from archive import comments, generate, prepare, record
from media import cache
from verify import verify


class Conversion(unittest.TestCase):
    def test_old_player_and_caption(self):
        p = ET.fromstring("""<item><post_id>1</post_id><post_type>post</post_type>
        <status>publish</status><encoded><![CDATA[
        [caption id="example"]<a href="/photo.jpg"><img src="/photo.jpg"/></a>Clouds[/caption]
        <object><embed src="https://www.youtube.com/v/abcdefghijk"/></object>
        ]]></encoded></item>""")
        e = record("https://example.org/", p)
        _, tokens = prepare(p, e, {}, {})
        self.assertEqual(len(e["embeds"]), 1)
        self.assertEqual(e["media"][0]["caption"], "Clouds")
        self.assertIn("*Clouds*", tokens.values())
        self.assertIn(
            "![](https://www.youtube.com/watch?v=abcdefghijk)",
            "\\n".join(tokens.values()),
        )

    def test_comment_privacy_and_threads(self):
        p = ET.fromstring("""<item><comment><comment_id>5</comment_id>
        <comment_parent>2</comment_parent><comment_author_email>private</comment_author_email>
        <comment_author_IP>private</comment_author_IP><comment_content>Reply</comment_content>
        </comment></item>""")
        row = comments(p)[0]
        self.assertEqual(row["parent"], "2")
        self.assertEqual(row["content"], "Reply")
        self.assertNotIn("private", row.values())

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            xml = root / "export.xml"
            pic = root / "blue.png"
            Image.new("RGB", (24, 12), "navy").save(pic)
            site = "https://blog.example/"

            def item(i, body, status="publish"):
                return f"""<item><title>Same / Title</title><link>{site}post-{i}/</link>
                <wp:post_id>{i}</wp:post_id><wp:status>{status}</wp:status>
                <wp:post_type>post</wp:post_type><wp:post_name>same</wp:post_name>
                <wp:post_date>2020-01-01 23:30:00</wp:post_date>
                <content:encoded><![CDATA[{body}]]></content:encoded></item>"""

            a = item(
                1,
                '<a href="/post-2/">Other</a><figure><img src="/test.png" alt="Sky"/><figcaption>Blue</figcaption></figure><script>alert(1)</script>',
            )
            b = item(2, "one\ntwo\n\nthree")
            d = item(3, "SECRET_DRAFT", "draft")
            xml.write_text(
                f'<rss xmlns:wp="http://wordpress.org/export/1.2/" xmlns:content="urn:content"><channel><link>{site}</link>{a}{b}{d}</channel></rss>'
            )
            folder = root / "cache"
            cache(xml, folder, local={site + "test.png": str(pic)})
            dest = root / "out"
            report = generate(xml, dest, folder)
            verify(dest)
            self.assertEqual(report["status"], {"publish": 2, "draft": 1})
            self.assertEqual(report["linked_posts"], 1)
            self.assertEqual(report["local_files"], 1)
            viewer = (dest / "index.html").read_text(encoding="utf8")
            self.assertNotIn("SECRET_DRAFT", viewer)
            self.assertNotIn("alert(1)", viewer)
            self.assertIn("#wp-2", viewer)
            notes = list(dest.glob("Posts/*/*.md"))
            self.assertEqual(len(notes), 2)
            text = "".join(p.read_text(encoding="utf8") for p in notes)
            self.assertIn("*Blue*", text)
            self.assertIn("one  \ntwo", text)
            notes[0].write_text("edit")
            with self.assertRaises(ValueError):
                verify(dest)


if __name__ == "__main__":
    unittest.main()
