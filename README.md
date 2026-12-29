# WordPress Archive Kit

Build a local Obsidian vault, searchable browser reader, and machine-readable archive from a WordPress WXR export. Python handles the records and media. [Lonekorean 3.0.6](https://github.com/lonekorean/wordpress-export-to-markdown) converts the body HTML. Markdown-it generates the HTML reader and plain text.

## First run on Windows

Use Python 3.12, Node.js 20.12.2 or newer, and npm. In PowerShell, from this folder, run

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --ignore-scripts
.\.venv\Scripts\python.exe -m unittest -v
~~~

In WordPress, export **All content** to include attachment records. Keep the original XML. Use a trusted export and choose a fresh directory outside this checkout.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\blog.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog"
~~~

Open the output folder as an Obsidian vault and select **Home**. The gallery lists articles with covers. Switch to **Timeline** in Dashboard for every published article, including text-only entries. The Markdown indexes work without Bases. Open index.html in a browser for full-text search, year filtering, and article links. YouTube thumbnails open the original videos. Obsidian can show the embeds inline. External players require internet access.

## Media and repeat runs

- Default downloads use HTTPS for URLs on the export's site. Redirects can reach other hosts. Requests include assets referenced by drafts. Use --offline to prevent downloads.
- Add --external to try third-party images. Embedded streaming services remain links or native embeds. The downloader skips known trackers and limits each remote file to 80 MB.
- Add --audio "D:\Audio" to match local MP3s by filename, ignoring punctuation. Review matches before relying on them.
- Supply --local-map fixes.json to recover missing pictures from backups. Keys use normalized HTTPS URLs. Values are local paths. Example

~~~json
{
  "https://old.example/photo.jpg": "D:/Backup/photo.jpg"
}
~~~

- Keep a separate --cache for each site. Successful URL downloads are reused. --retry tries missing URLs again. Use a fresh cache to refresh changed files at the same URLs.
- Use --offline with an existing cache to repeat a conversion. The output path must be new. This is a snapshot tool. It does not merge edits into existing vaults.
- Review Metadata/conversion-report.json for unavailable assets, script omissions, duplicate permalinks, and articles without readable text. Unsupported shortcodes or layout tables may need manual review. Original post HTML is retained.
- To check a snapshot later, run the command below. Editing a note intentionally changes its checksum. Keep an untouched snapshot if you need a reproducible baseline.

~~~powershell
.\.venv\Scripts\python.exe verify.py "D:\Vaults\My Blog"
~~~

## Privacy and scope

The reader and published indexes exclude drafts, private posts and password-protected posts. The **vault itself is private**. Drafts, original HTML, attachments, cached social text and comment files can contain personal information. Do not publish the whole folder or cache. Review the viewer and referenced files before sharing. XML and generated archives belong outside the repository.

The converter supports posts and pages from a single WXR file. It skips trash, revisions and custom post types. It keeps original WordPress IDs, even when bodies and paths collide. It does not recreate themes, execute plugins, import into a database or update a live site.

See [FORMAT.md](FORMAT.md) for importer guidance.
