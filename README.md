# WP Markdown Archive Kit

**Preserve your WordPress blog for the long term.** Read it as Markdown, explore it in Obsidian, or browse it offline. Keep your writing, media, conversations and history under your control.

Start with a WordPress XML export (WXR). The kit creates a portable folder you can update with later exports, even if the original site goes offline.

WP Markdown Archive Kit is an independent project. It is not affiliated with or endorsed by the WordPress Foundation.

![Browser reader showing six illustrated articles from the fictional Field Notes blog](docs/reader.png)

[Try the demo](#try-the-demo) · [Install on Windows](#quick-start-on-windows) · [Update an archive](#update-an-existing-archive) · [Compare tools](RELATED.md)

## Three ways to read your archive

| Open | What you get |
| --- | --- |
| A file in `Posts/` or `Pages/` | One Markdown file per article, organized by year, with YAML metadata, captions, local media paths, and links to other archived posts. |
| The output folder as an Obsidian vault | A **Home** note, a photo gallery, and dashboard views for the timeline, categories, media, and statistics. The kit uses Obsidian's built-in Bases feature and requires no community plugins. |
| `index.html` in a browser | A standalone reader with full-text search, year filtering, and article navigation. No server, database, or Obsidian installation is required. |

The gallery shows articles with cover images. **Timeline** includes every published article, including text-only posts. You can also browse the Markdown indexes by date, category, or tag.

| Obsidian gallery | A Markdown note in reading view |
| --- | --- |
| ![Six local illustrations in the Gallery view](docs/gallery.jpg) | ![A ferry journal entry with its caption and internal link](docs/note.jpg) |

## What the kit preserves

- **Writing and history.** Original WordPress IDs, permalinks, authors, publication and modification times, categories, tags, and excerpts when available. IDs distinguish posts that share a title or slug.
- **Media.** Downloaded images and supported attachments, featured images, alt text, captions, and links to videos. You can supply local copies to recover missing files.
- **Conversations.** Separate JSON files retain comments, replies, moderation status, pingbacks, and trackbacks. The kit omits dedicated commenter email and IP fields.
- **Source material and search data.** Original article HTML, plain text for search or AI indexing, a media inventory, and a versioned manifest with SHA-256 checksums.
- **Future changes.** Preview a later export, add new posts, and update edited articles. The kit detects conflicting local edits and backs up files before replacing them.

**Offline access covers the files you save.** YouTube and X embeds still depend on their providers. Obsidian can display supported embeds inline. The browser reader can contact YouTube to load thumbnails when you open an article, even after an offline conversion. When the export contains cached X text, the kit keeps it with the article.

## Quick start on Windows

Install [Python 3.12](https://www.python.org/downloads/windows/) with the Python launcher and [Node.js 24 LTS or newer](https://nodejs.org/en/download) with npm. Download the source ZIP from GitHub and extract it, or clone the repository. Open PowerShell in the folder containing `build.py`.

Check the installed versions, install the dependencies and run the tests.

~~~powershell
py -3.12 --version
node --version
npm.cmd --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --ignore-scripts
.\.venv\Scripts\python.exe -m unittest -v
~~~

## Try the demo

After setup, run this example in the same PowerShell window. It creates a new temporary folder with a fictional export, six original illustrations and a map to those local files. No WordPress account or media downloads are needed.

~~~powershell
$demo = Join-Path $env:TEMP ("Field Notes " + [guid]::NewGuid())
$python = ".\.venv\Scripts\python.exe"
& $python examples/demo.py "$demo\sample"
& $python build.py "$demo\sample\field-notes.xml" "$demo\vault" --cache "$demo\cache" --local-map "$demo\sample\map.json"
& $python verify.py "$demo\vault"
Invoke-Item "$demo\vault\index.html"
~~~

The vault contains ten records. Search for **bicycles** to find the ferry story. Follow the link to the next walk and use Back to return. Open the vault folder in Obsidian and select **Home**. The gallery has six illustrations. Timeline includes a seventh entry, a page without a cover. The draft, private post and password-protected post stay in `Drafts/`. The video on the About page is a placeholder.

## Build your archive

**Keep the vault, cache and backups private.** Conversion can request media from unpublished articles. Add `--offline` to the build command to prevent download requests. With an empty cache, remote media will be missing.

In WordPress, choose **Tools → Export → All content** to include attachment records. Keep the original XML. Choose a new output folder outside the repository and a separate download cache for each site.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\blog.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog"
~~~

Open `Home.md` in Obsidian or double-click `index.html`. Review `Metadata/conversion-report.json` for missing media, duplicate permalinks, omitted scripts, and articles without readable text.

For a first pass without any media requests, use a separate new destination. Only files already in the cache can be included.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\blog.xml" "D:\Vaults\Offline Preview" --cache "D:\Caches\My Blog" --offline
~~~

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
| `--external` | Allow third-party media requests, including redirects to another host. |
| `--audio "D:\Audio"` | Match local MP3s by filename, ignoring punctuation. Review the matches. |
| `--local-map fixes.json` | Recover missing media using a JSON map of normalized HTTPS URLs to local files. |
| `--retry` | Retry previously unavailable URLs. Successful downloads are reused. |
| `--offline` | Use cached media only. This skips downloads and new `--local-map` and `--audio` imports. |

For example, this `fixes.json` entry supplies a backup for a missing photograph.

~~~json
{
  "https://old.example/photo.jpg": "D:/Backup/photo.jpg"
}
~~~

Downloads use HTTPS and have an 80 MB limit per remote file. By default, downloads and redirects stay on the hostname in the export. Media on a separate CDN may require `--external`. Previously cached files can be reused with either setting. Requests may include media referenced by drafts. Use a trusted export and choose `--offline` if you want to prevent network access during conversion.

## Verify an archive

~~~powershell
.\.venv\Scripts\python.exe verify.py "D:\Vaults\My Blog"
~~~

Verification checks article IDs, checksums, metadata, and local links. Editing a generated note changes its checksum. Keep an untouched snapshot if you need a reproducible baseline.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| PowerShell cannot find `py`, `node` or `npm.cmd` | Reopen PowerShell after installation. Check the version commands above and verify that Python 3.12 is installed. |
| Missing module or unsupported engine | Run the installation commands in the extracted folder containing `package-lock.json`. Check that Node.js is version 24 or newer. |
| Destination already exists | Choose an unused folder for a first build. Use `--update --dry-run` only for a vault created by this kit. |
| Images are missing | Check the conversion report and `Metadata/media.json`. Supply local copies or use `--retry` after resolving a download problem. Review the hosts before enabling external downloads. |
| Update interrupted | Pause syncing, preserve the current folder and the adjacent backup, then inspect `changes.json`. Restore a known good snapshot in a separate folder and verify it before resuming. |

## Privacy and known limitations

**Keep the full archive private.** The browser reader and published indexes exclude drafts, private posts, and password-protected posts. The vault, cache, and backups can still contain private writing, comments, and attachments. Review the files before sharing them.

The kit processes WordPress eXtended RSS (WXR) exports containing posts and pages. It skips revisions, custom post types, and trash. Themes, plugin behavior, legacy shortcodes, and complex layouts may need manual attention. Keep the original export for reference.

Windows is the tested platform. Obsidian views require the built-in Bases plugin. The reader embeds the public articles in one HTML file, so large sites may take longer to open. An update can replace a supplied article’s comments, and local edits do not flow back to WordPress or rebuild the reader.

## How it works

Python reads WordPress records, processes media and manages updates. The kit uses [Lonekorean's wordpress-export-to-markdown](https://github.com/lonekorean/wordpress-export-to-markdown) 3.0.6 to convert article HTML into Markdown and [Markdown-it](https://github.com/markdown-it/markdown-it) to generate the browser view and plain text.

The `npm ci` step installs both tools locally. You need them to build or update an archive. You can read a finished archive without Python, Node.js or either tool.

## Documentation

| Guide | What you'll find |
| --- | --- |
| [Archive format](FORMAT.md) | Read the manifest, resolve media and import records into another application. |
| [Architecture](ARCHITECTURE.md) | Trace an export through conversion, verification and repeat imports. |
| [Preservation decisions](DECISIONS.md) | Understand converter choices, embed fallbacks, privacy and stable IDs. |
| [Related projects](RELATED.md) | Compare tools for other WordPress workflows. |
| [Contributor guide](CONTRIBUTING.md) | Work on the code and test changes safely. |
| [Security](SECURITY.md) | Report an issue privately and handle sensitive archives. |
| [Roadmap](ROADMAP.md) | Review release preparation and possible improvements. |
| [Changelog](CHANGELOG.md) | Follow development milestones and compatibility changes. |

## Acknowledgments

Thanks to Will Boyd for [wordpress-export-to-markdown](https://github.com/lonekorean/wordpress-export-to-markdown) and to the [Markdown-it contributors](https://github.com/markdown-it/markdown-it). Both projects use the MIT license. The demo text and illustrations come from [the example generator](examples/demo.py).

## License

WP Markdown Archive Kit is available under the [MIT License](LICENSE). The license covers the kit itself. Your writing, comments and media retain their respective rights.
