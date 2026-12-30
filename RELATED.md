# Related WordPress archive tools

This comparison draws on project documentation and the conversion trials described in [Preservation decisions](DECISIONS.md). Features vary by version.

| Project | What it does | When to consider it |
| --- | --- | --- |
| [WordPress WXR Import](https://notemods.com/plugins/wordpress-wxr-import/) | Creates Obsidian notes with approved comments. The Pro comparison creates a separate folder of new or edited notes and reports removed IDs. Media stay as links. | Review differences inside Obsidian before deciding what to keep. |
| [WP Publisher](https://github.com/irisable/wp-publisher-for-obsidian) | Pulls and compares live WordPress content and supports reviewed merges, publishing, and media reuse. | Edit on both sides and publish back to WordPress. |
| [wordpress-to-obsidian](https://github.com/rollecode/wordpress-to-obsidian) | Reads multiple RSS feeds and organizes Markdown by year and month. | Back up recent blog entries on a schedule. |
| [wordpress-export](https://github.com/wttw/wordpress-export) | Fetches public posts through the WordPress API, saves linked images and documents, and rewrites their links. | Archive a public site without a WXR export. |
| [wp2static](https://github.com/xlith/wp2static) | Creates a static HTML site and downloads images from WXR. | Read a local browser copy without installing Obsidian. |
| [Flowershow wordpress-to-markdown](https://github.com/flowershow/wordpress-to-markdown) | Converts WordPress exports to Markdown. | Try a standalone conversion and inspect how your captions and media paths translate. |
| [wordpress-export-to-markdown](https://github.com/lonekorean/wordpress-export-to-markdown) | Converts WordPress XML to Markdown with configurable frontmatter, dates and image downloads. | Convert a site into files for a static site generator. This kit uses its conversion engine. |

WordPress Markdown Archive Kit combines a private Obsidian vault, local media, comment records, plain-text search data, a browser reader and a manifest. It accepts repeated exports and applies changes in one direction. It does not poll a live website or publish edits back to WordPress.
