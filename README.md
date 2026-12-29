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

## Update an existing vault

Use a new full or partial WXR export of the same site. The preview checks the staged archive and reports WordPress IDs. Review the output before running the second command.

~~~powershell
.\.venv\Scripts\python.exe build.py "D:\Exports\new.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog" --update --dry-run
.\.venv\Scripts\python.exe build.py "D:\Exports\new.xml" "D:\Vaults\My Blog" --cache "D:\Caches\My Blog" --update
~~~

- Preview writes only to temporary storage and the download cache. Add --offline to avoid network access. Use the same cache and media options as the first run.
- Records match by exact site URL and numeric WordPress ID. Incoming records replace the corresponding exported records, including their comments and metadata. Exports should include complete data for each supplied post. Older records are skipped when both have comparable modification times. Equal times permit changed comments. Absent and trashed posts stay archived. An explicit draft status moves a post out of the published views.
- Every update regenerates a staged snapshot to catch cross-post links, title changes and moved notes. Only changed files are installed. The generated Home note, indexes, viewer and search data follow WordPress. Personal notes, Dashboard.base and .obsidian preferences stay under your control. Links in personal notes may need attention after title changes.
- The local_changes_kept field lists files with local edits but no incoming changes. Local edits stay in the vault. They are not pushed to WordPress or incorporated in the generated viewer. If a file changed on both sides, the entire update stops with exit code 2. Save your local version separately, restore the generated version, then rerun and merge your edits manually. Back up the vault and pause editing or syncing during import.
- Changed files are backed up beside the vault under a timestamped directory in "My Blog backups". Its changes.json lists touched paths and newly created files. The previous folder holds the overwritten or retired originals. The installer attempts a rollback on write errors. Keep backups private.
- For a vault built before update support, initialize with --update and the exact original XML and cache. The first pass verifies generated files and adds Metadata/import-state.json. Keep that private file with the vault. Use a new output folder for incompatible older snapshots.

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
- Use --offline with an existing cache to repeat a conversion. Without --update the output must be a new folder.
- Review Metadata/conversion-report.json for unavailable assets, script omissions, duplicate permalinks, and articles without readable text. Unsupported shortcodes or layout tables may need manual review. Original post HTML is retained.
- To check a snapshot later, run the command below. Editing a note intentionally changes its checksum. Keep an untouched snapshot if you need a reproducible baseline.

~~~powershell
.\.venv\Scripts\python.exe verify.py "D:\Vaults\My Blog"
~~~

## Privacy and scope

The reader and published indexes exclude drafts, private posts and password-protected posts. The **vault itself is private**. Drafts, original HTML, attachments, cached social text and comment files can contain personal information. Do not publish the whole folder or cache. Review the viewer and referenced files before sharing. XML and generated archives belong outside the repository.

The converter supports posts and pages from one WXR file per run. It skips trash, revisions and custom post types. It keeps original WordPress IDs, even when bodies and paths collide. It does not recreate themes, execute plugins, import into a database or update a live site.

See [FORMAT.md](FORMAT.md) for importer guidance.

See [Related projects](RELATED.md) for other WordPress and Obsidian workflows.
