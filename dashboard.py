"""Native Bases views, Markdown indexes and starter vault preferences."""

import json
from collections import defaultdict
from urllib.parse import urlsplit

import yaml


def dashboard(out, site, posts, write, note, link):
    def save(path, s):
        write(out / path, s)

    def idx(name, rows):
        save(
            "Indexes/" + name + ".md",
            "[Home](../Home.md) · [Dashboard](../Dashboard.base)\n\n" + "\n".join(rows),
        )

    years = defaultdict(list)
    for e in posts:
        years[e["year"] or "Undated"].append(e)

    def row(e):
        return "- " + (e["created"] or "Undated") + " · " + note("Indexes/index.md", e)

    timeline = []
    stats = [
        "| Year | Posts | Photos | YouTube | X | Comments¹ |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for year, entries in years.items():
        timeline += ["\n## " + str(year) + "\n"] + [row(e) for e in entries]
        stats.append(
            "| "
            + str(year)
            + " | "
            + str(len(entries))
            + " | "
            + " | ".join(
                str(sum(e[k] for e in entries))
                for k in ["images", "youtube", "social", "comments"]
            )
            + " |"
        )
    idx("Timeline", timeline)
    idx(
        "Statistics",
        stats
        + [
            "\n¹ Includes pingbacks and trackbacks. Photo counts include repeated appearances."
        ],
    )
    for field in ["categories", "tags"]:
        groups = defaultdict(list)
        for e in posts:
            for v in e[field]:
                groups[v].append(e)
        lines = []
        for key in sorted(groups, key=str.casefold):
            lines += ["\n## " + key + "\n"] + [row(e) for e in groups[key]]
        idx(field.title(), lines)
    lines = []
    for k, title in [
        ("videos", "Local video"),
        ("audio", "Audio"),
        ("youtube", "YouTube"),
        ("social", "X"),
        ("images", "Photos"),
    ]:
        lines += ["\n## " + title + "\n"] + [
            row(e) + " × " + str(e[k]) for e in posts if e[k]
        ]
    idx("Media", lines)

    def view(name, cols, **extra):
        return dict(
            type="cards" if name == "Gallery" else "table",
            name=name,
            order=["file.name"] + ["note." + k for k in cols.split()],
            sort=[{"property": "note.created", "direction": "DESC"}],
            **extra,
        )

    sums = {f"note.{k}": "Sum" for k in ["images", "youtube", "social", "comments"]}
    views = [
        view(
            "Gallery",
            "created",
            image="note.cover",
            imageAspectRatio=0.56,
            cardSize=275,
            filters={"and": ["!cover.isEmpty()"]},
        ),
        view("Timeline", "created categories comments"),
        view("Categories", "categories tags created"),
        view(
            "Media",
            "images youtube social audio videos",
            filters={
                "or": [
                    k + " > 0"
                    for k in ["images", "youtube", "social", "videos", "audio"]
                ]
            },
        ),
        view(
            "Statistics",
            "images youtube social comments",
            groupBy={"property": "note.year", "direction": "DESC"},
            summaries=sums,
        ),
    ]
    base = {
        "filters": {
            "and": [
                'file.inFolder("Posts") || file.inFolder("Pages")',
                "public == true",
            ]
        },
        "properties": {
            k: {"displayName": v}
            for k, v in zip(
                [
                    "file.name",
                    "note.created",
                    "note.images",
                    "note.youtube",
                    "note.social",
                    "note.videos",
                    "note.categories",
                    "note.comments",
                    "note.audio",
                ],
                [
                    "Post",
                    "Published",
                    "Photos",
                    "YouTube",
                    "X",
                    "Local video",
                    "Categories",
                    "Comments",
                    "Audio",
                ],
            )
        },
        "views": views,
    }
    save("Dashboard.base", yaml.safe_dump(base, sort_keys=False, allow_unicode=True))
    nav = " · ".join(
        link(k, "Indexes/" + k + ".md")
        for k in ["Timeline", "Categories", "Tags", "Media", "Statistics"]
    )
    gallery = sum("cover" in p for p in posts)
    span = list(years)
    save(
        "Home.md",
        f"""**{urlsplit(site).hostname.upper()}**　 /　{span[-1] if span else ""} – {span[0] if span else ""}

{len(posts)} published articles · {gallery} with photos · [Full dashboard](Dashboard.base)

{nav}

## Recent writing

"""
        + "\n".join("- " + note("Home.md", e) for e in posts[:4])
        + """

## Photo gallery

![[Dashboard.base#Gallery]]
""",
    )
    save(
        ".obsidian/app.json",
        json.dumps(
            {
                "newLinkFormat": "relative",
                "useMarkdownLinks": True,
                "attachmentFolderPath": "Assets",
                "propertiesInDocument": "hidden",
                "defaultViewMode": "preview",
            }
        ),
    )
    save(
        ".obsidian/types.json",
        json.dumps(
            {
                "types": {
                    "created": "date",
                    "published": "datetime",
                    "modified": "datetime",
                    "tags": "tags",
                    "categories": "multitext",
                }
            }
        ),
    )
