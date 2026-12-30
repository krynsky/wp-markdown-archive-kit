# WordPress Markdown Archive Kit

**A Markdown-based preservation toolkit for WordPress blogs.**

Turn a WordPress XML export into a portable archive you can read in a text editor, explore in Obsidian, or search in a browser. Your writing, downloaded media, and saved comment history stay on your computer even if the original site goes offline.

## Three ways to read your archive

| Open | What you get |
| --- | --- |
| A file in `Posts/` or `Pages/` | One Markdown file per article, organized by year, with YAML metadata, captions, local media paths, and links to other archived posts. |
| The output folder as an Obsidian vault | A **Home** note, a photo gallery, and dashboard views for the timeline, categories, media, and statistics. The kit uses Obsidian's built-in Bases feature and requires no community plugins. |
| `index.html` in a browser | A standalone reader with full-text search, year filtering, and article navigation. No server, database, or Obsidian installation is required. |

The gallery shows articles with cover images. **Timeline** includes every published article, including text-only posts. You can also browse the Markdown indexes by date, category, or tag.

## What the kit preserves

- **Writing and history.** Original WordPress IDs, permalinks, authors, publication and modification times, categories, tags, and excerpts when available. IDs distinguish posts that share a title or slug.
- **Media.** Downloaded images and supported attachments, featured images, alt text, captions, and links to videos. You can supply local copies to recover missing files.
- **Conversations.** Separate JSON files retain comments, replies, moderation status, pingbacks, and trackbacks. The kit omits dedicated commenter email and IP fields.
- **Source material and search data.** Original article HTML, plain text for search or AI indexing, a media inventory, and a versioned manifest with SHA-256 checksums.
- **Future changes.** Preview a later export, add new posts, and update edited articles. The kit detects conflicting local edits and backs up files before replacing them.

**Offline access covers the files you save.** YouTube and X embeds still depend on their providers. Obsidian can display supported embeds inline. The browser reader uses linked YouTube thumbnails. When the export contains cached X text, the kit keeps it with the article.

## Quick start on Windows

Use Python 3.12, Node.js 20.12.2 or newer, and npm. In PowerShell, run these commands from the project folder.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --ignore-scripts
.\.venv\Scripts\python.exe -m unittest -v
~~~

In WordPress, choose **Tools → Export → All content** to include attachment records. Keep the original XML. Choose a new output folder outside the repository and a separate download cache for each site.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\blog.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog"
~~~

Open `Home.md` in Obsidian or double-click `index.html`. Review `Metadata/conversion-report.json` for missing media, duplicate permalinks, omitted scripts, and articles without readable text.

## Update an existing archive

Use a full or partial export from the same site. Include complete metadata and comments for each supplied article. Pause editing and syncing while you apply an update.

**1. Preview the changes.** The preview lists added and updated WordPress IDs, skipped older revisions, and file conflicts. It can populate the download cache without changing the vault.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\new.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog" --update --dry-run
~~~

**2. Apply the update.** Use the same XML, cache, and media options as the preview.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\new.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog" --update
~~~

### How updates work

- The kit matches the site URL and WordPress ID. It skips older revisions when timestamps are comparable. An equal timestamp still allows comment changes. Omitted and trashed records stay archived. An explicit draft status removes an article from published views.
- The kit rebuilds the archive in a temporary folder and installs only changed files. It leaves personal notes, `Dashboard.base`, and `.obsidian` settings alone. Check links from personal notes after a title change.
- `local_changes_kept` lists local edits with no incoming change. The viewer and search data reflect the exported content. The kit never publishes changes back to WordPress.
- If both versions changed, the update stops with exit code 2 before writing to the vault. Save your edits separately, restore the generated version, rerun the update, and merge your edits manually.
- The kit saves replaced files in a timestamped folder beside the vault, such as `My Blog backups/`. Each backup contains a `changes.json` log and the previous versions of affected files. The installer attempts to roll back write errors.
- To initialize a vault made before update support, run `--update` with the exact original XML and cache. The first pass verifies the generated files and adds `Metadata/import-state.json`. Keep that private file with the vault.

## Media options

| Option | Behavior |
| --- | --- |
| `--external` | Try third-party images as well as assets from the original site. |
| `--audio "D:\Audio"` | Match local MP3s by filename, ignoring punctuation. Review the matches. |
| `--local-map fixes.json` | Recover missing media using a JSON map of normalized HTTPS URLs to local files. |
| `--retry` | Retry previously unavailable URLs. Successful downloads are reused. |
| `--offline` | Use the cache without making download requests during conversion. |

For example, this `fixes.json` entry supplies a backup for a missing photograph.

~~~json
{
  "https://old.example/photo.jpg": "D:/Backup/photo.jpg"
}
~~~

Downloads use HTTPS and have an 80 MB limit per remote file. Redirects can reach other hosts. Requests may include media referenced by drafts. Use a trusted export and choose `--offline` if you want to prevent network access during conversion.

## Verify an archive

~~~powershell
.\.venv\Scripts\python.exe verify.py "D:\Vaults\My Blog"
~~~

Verification checks article IDs, checksums, metadata, and local links. Editing a generated note changes its checksum. Keep an untouched snapshot if you need a reproducible baseline.

## Privacy and scope

**Keep the full archive private.** The browser reader and published indexes exclude drafts, private posts, and password-protected posts. The vault, cache, and backups can still contain private writing, comments, and attachments. Review the files before sharing them.

The kit processes WordPress eXtended RSS (WXR) exports containing posts and pages. It skips revisions, custom post types, and trash. Themes, plugin behavior, legacy shortcodes, and complex layouts may need manual attention. Keep the original export for reference.

## How it works

Python reads WordPress records and processes media. [Lonekorean's wordpress-export-to-markdown](https://github.com/lonekorean/wordpress-export-to-markdown) converts article HTML into Markdown. [Markdown-it](https://github.com/markdown-it/markdown-it) generates the browser view and plain text.

## Documentation

| Guide | What you'll find |
| --- | --- |
| [Archive format](FORMAT.md) | Read the manifest, resolve media and import records into another application. |
| [Architecture](ARCHITECTURE.md) | Trace an export through conversion, verification and repeat imports. |
| [Preservation decisions](DECISIONS.md) | Understand converter choices, embed fallbacks, privacy and stable IDs. |
| [Related projects](RELATED.md) | Compare tools for other WordPress workflows. |
| [Contributor guide](AGENTS.md) | Work on the code and test changes safely. |
| [Roadmap](ROADMAP.md) | Review release preparation and possible improvements. |
| [Changelog](CHANGELOG.md) | Follow development milestones and compatibility changes. |
