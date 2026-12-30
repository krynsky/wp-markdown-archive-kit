"""Make a fictional WXR, original landscape illustrations and a local recovery map."""

import argparse
import json
import random
from math import sin
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw

SITE = "https://fieldnotes.example/"
STORIES = [
    (
        "Last ferry to Alder Bay",
        "Coast",
        "The last ferry carried two bicycles, a crate of pears and us. From the stern we watched the lighthouse blink twice.",
    ),
    (
        "Above the tree line",
        "Walking",
        "We started before dawn. By the first switchback the valley had filled with clouds.",
    ),
    (
        "A night on Mirror Lake",
        "Camp",
        "A loon called from the reeds. We put the paddles down and let the canoe drift.",
    ),
    (
        "The long way to Juniper",
        "Walking",
        "We followed the old rail bed until the path turned to red sand.",
    ),
    (
        "Low tide at North Point",
        "Coast",
        "The tide left a line of green glass and a single blue feather on the beach.",
    ),
    (
        "The quiet side of winter",
        "Camp",
        "Snow fell through the night. In the morning the only tracks led from the pines to the water.",
    ),
]
PALETTES = [
    "f6af76 ffe3aa dc7750 835369 24445b 122f40",
    "94c9c5 fde9b1 78a798 3e7774 205558 11363b",
    "343959 fde2ab 68658b 434d76 253754 101e31",
    "ffd490 fff3cd e79057 c3573f 7b3440 42283b",
    "76babb fce6bb 66a39c 297482 214761 152e41",
    "c8dae9 fffaf2 91aec8 617998 334962 1b2b41",
]


def landscape(path, index):
    rng = random.Random(index)
    sky, light, far, mid, water, ink = ["#" + v for v in PALETTES[index].split()]
    im = Image.new("RGB", (1200, 660), sky)
    draw = ImageDraw.Draw(im)
    x = [850, 370, 710, 480, 330, 800][index]
    if index == 2:
        for _ in range(110):
            draw.circle((rng.randrange(1200), rng.randrange(300)), 2, light)
    draw.circle((x, 202), 98 if index != 2 else 56, light)
    for layer, color in enumerate([far, mid, water, ink]):
        y = 265 + 95 * layer
        phase = index * 3 + layer * 2
        ridge = [
            (
                i,
                y
                + 64 * sin(i / 155 + phase)
                + 32 * sin(i / 64 + phase)
                + rng.randrange(6),
            )
            for i in range(0, 1205, 4)
        ]
        draw.polygon(ridge + [(1200, 660), (0, 660)], color)
        if index in (1, 2, 5) and layer > 0:
            for i, j in ridge[::3]:
                h = rng.randint(12, 32) * layer
                draw.polygon(
                    [(i - h / 4, j + 9), (i, j - h), (i + h / 4, j + 9)], color
                )
    if index in (0, 2, 4):
        draw.rectangle((0, 423, 1200, 660), water)
        for _ in range(110):
            j = rng.randrange(428, 660)
            i = x + rng.gauss(0, (j - 300) / 3)
            draw.line(
                (i, j, i + rng.randrange(5, 70), j), rng.choice([mid, sky, light]), 3
            )
        draw.polygon(
            [(0, 378), (270, 413), (480, 516), (630, 569), (760, 660), (0, 660)], ink
        )
        if index != 2:
            draw.polygon([(211, 425), (242, 195), (301, 195), (328, 445)], light)
            draw.rectangle((235, 187, 307, 235), ink)
            draw.rectangle((246, 195, 295, 223), sky)
            draw.polygon([(222, 187), (271, 144), (320, 187)], ink)
            draw.polygon([(230, 282), (312, 282), (318, 328), (224, 328)], mid)
            draw.rectangle((261, 371, 285, 435), ink)
    im.resize((900, 495), Image.Resampling.LANCZOS).save(path)


def create(folder):
    folder.mkdir(parents=True)
    rss = ET.Element(
        "rss",
        version="2.0",
        attrib={
            "xmlns:wp": "http://wordpress.org/export/1.2/",
            "xmlns:content": "http://purl.org/rss/1.0/modules/content/",
            "xmlns:dc": "http://purl.org/dc/elements/1.1/",
        },
    )
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Field Notes"
    ET.SubElement(channel, "link").text = SITE
    ET.SubElement(channel, "wp:wxr_version").text = "1.2"
    files = {}

    def article(num, title, body, kind="post", status="publish", password=""):
        record = ET.SubElement(channel, "item")
        for field, value in {
            "title": title,
            "link": f"{SITE}{num}/",
            "dc:creator": "Robin Reed",
            "wp:post_id": str(num),
            "wp:post_type": kind,
            "wp:status": status,
            "wp:post_date": f"{2025 - (num - 1) // 2}-{12 - num:02d}-14 09:00:00",
            "wp:post_password": password,
            "content:encoded": body,
        }.items():
            ET.SubElement(record, field).text = value
        return record

    for i, (title, category, story) in enumerate(STORIES):
        url = SITE + f"view-{i}.png"
        path = folder / f"view-{i}.png"
        landscape(path, i)
        files[url] = str(path.resolve())
        body = f'<p>{story}</p><figure><img src="{url}" alt="{title}"/><figcaption>{title}, from my sketchbook.</figcaption></figure>'
        if i == 0:
            body += '<p>Next walk: <a href="/2/">Above the tree line</a>.</p>'
        record = article(i + 1, title, body)
        ET.SubElement(record, "category", domain="category").text = category
        if i == 0:
            comment = ET.SubElement(record, "wp:comment")
            for field, value in {
                "id": "1",
                "approved": "1",
                "author": "Lee",
                "content": "I remember that ferry bell.",
            }.items():
                ET.SubElement(comment, "wp:comment_" + field).text = value
    article(
        7,
        "About this journal",
        "<p>Sketches from the road.</p><iframe src='https://www.youtube.com/embed/abcdefghijk'></iframe>",
        kind="page",
    )
    article(8, "Unfinished route", "Draft itinerary", status="draft")
    article(9, "Private log", "Private itinerary", status="private")
    article(10, "Locked journal", "Protected itinerary", password="demo-only")
    ET.ElementTree(rss).write(
        folder / "field-notes.xml", encoding="utf-8", xml_declaration=True
    )
    (folder / "map.json").write_text(json.dumps(files, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New folder outside the checkout")
    create(parser.parse_args().folder)
