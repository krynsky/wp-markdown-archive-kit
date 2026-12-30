# How WP Markdown Archive Kit compares

**WP Markdown Archive Kit** turns a WordPress XML export (WXR) into a private archive you can read as Markdown, browse in Obsidian or search in a browser. The same folder holds downloaded media, original article HTML, comment threads, plain text and a [manifest with checksums](FORMAT.md). The browser reader and published indexes exclude drafts, private posts and password-protected posts. Keep the full folder private.

## Choosing a tool

| Project | When to choose it | How WP Markdown Archive Kit differs |
| --- | --- | --- |
| [WordPress WXR Import](https://notemods.com/plugins/wordpress-wxr-import/) | Import posts, pages and approved comments inside Obsidian. Pro puts new and changed notes in a review folder and reports removed IDs. Media remain links. | The kit downloads eligible media, saves discussions separately with moderation status and builds a browser reader. You can preview and apply changes to the same vault. Omitted IDs stay archived. |
| [WP Publisher](https://github.com/irisable/wp-publisher-for-obsidian) | Edit in Obsidian and WordPress, review changes in both directions and publish Gutenberg blocks to a live site. | The kit takes changes in one direction from exported files. You can maintain the archive after the site closes if you have the exports and media. Local edits never go back to WordPress. |
| [wordpress-to-obsidian](https://github.com/rollecode/wordpress-to-obsidian) | Collect posts from multiple RSS feeds in year and month folders, including on a schedule. | The kit reads one site’s WXR per vault. It can preserve older entries beyond the feed, pages, unpublished material and discussions when included in the export. Each update requires another export. |
| [wordpress-export](https://github.com/wttw/wordpress-export) | Retrieve published posts through the WordPress API without an export file. Save linked images and documents beside each Markdown post. | The kit requires a WXR file and can also preserve pages, drafts and comments. It keeps a shared media inventory and can recover missing files from local copies. |
| [wp2static](https://github.com/xlith/wp2static) | Build a static HTML site from WXR with individual article pages, local images, comment extraction and a searchable index with filters. | The kit also offers browser search. It embeds public articles in one reader alongside local assets and keeps Markdown notes, Obsidian views and separate discussion files for long-term use. |
| [Flowershow wordpress-to-markdown](https://github.com/flowershow/wordpress-to-markdown) | Prepare Markdown and assets for a static site. An option includes pages and custom post types. | The kit handles posts and pages only. It adds ID-based filenames, original HTML, discussion records, verified updates and ready-to-use Obsidian and browser views. |
| [Lonekorean wordpress-export-to-markdown](https://github.com/lonekorean/wordpress-export-to-markdown) | Choose your Markdown layout, frontmatter, date formatting and image downloads for a migration. | The kit uses this converter at version 3.0.6 for article markup. It manages media and metadata itself, resolves internal links, generates reading views and protects local edits during repeat imports. |

## What happens on a second import?

If a later export contains only this year’s posts, the kit keeps earlier years. It matches records by site and numeric WordPress ID. If you edited a generated note locally and the export changes it too, the update stops before writing to the vault. A supplied article replaces its archived comment set, so include complete comments for each article you update. See [the update guide](README.md#update-an-existing-archive).

This comparison uses the linked project documentation and the kit’s [conversion trials](DECISIONS.md). It highlights documented workflows. Features vary by version, and the comparison is not an exhaustive test of every tool.
