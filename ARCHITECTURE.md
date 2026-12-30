# Architecture

The input is a WordPress eXtended RSS (WXR) export. The output is a directory that works without the converter. Each article has a stable identity, a readable Markdown file and supporting records for other applications. See [FORMAT.md](FORMAT.md) for field definitions.

## From export to vault

| Stage | Code | Responsibility |
| --- | --- | --- |
| Start | `build.py` | Parse the CLI, distinguish a fresh build from an update, and create a temporary working directory beside the destination. |
| Merge | `sync_archive.py` | Filter WXR fields, merge records by ID within a site, reject incompatible inputs and write a temporary merged WXR. |
| Gather media | `media.py` | Read WXR with defusedxml, discover media references, normalize URLs and populate the cache from local files or eligible HTTPS requests. |
| Convert | `archive.py` | Plan file paths and internal links, install staged assets, protect structured content, run the Markdown converter and restore protected blocks. |
| Assemble | `archive.py` and `dashboard.py` | Write notes, source and comment records, media inventory, report, manifest, indexes, Home, Bases and initial Obsidian settings. |
| Render | `text.js` then `viewer.js` and `viewer.html` | Produce plain text for each record, update the manifest with hashes, then render published articles into a searchable HTML file. |
| Validate and install | `verify.py` and `sync_archive.py` | Verify the staged archive, record expected file hashes, then install a fresh vault or apply changed files. |

## What the converter owns

`archive.record` takes the title, dates, visibility and categories from WordPress. A title and numeric ID form the filename. `prepare` resolves unambiguous internal links against the full set of public targets. It replaces media, captions and embeds with temporary tokens. The Markdown body retains placement while the manifest records reusable metadata.

`convert` sends a synthetic WXR batch to Lonekorean's CLI using ID-based slugs and disabled image downloading. The CLI converts article markup. Its temporary dates and filenames never become publication metadata. Missing records or lost tokens fail the conversion. The kit restores each protected fragment before writing YAML, the article body and a marked navigation footer.

`text.js` strips frontmatter and the generated footer, parses the body with Markdown-it, and writes plain text. `viewer.js` renders published Markdown with raw HTML disabled. It rewrites note links to article IDs and asset links to vault-relative paths. The reader embeds article content in `index.html` and reads local assets alongside that file. Keep the folder together.

## Output ownership

| Path | Purpose |
| --- | --- |
| `Posts/`, `Pages/`, `Drafts/` | Year folders of article notes. Nonpublic items go under Drafts. |
| `Assets/` | Images, audio, videos and documents. Content hashes help distinguish files sharing a name. |
| `Home.md`, `Indexes/`, `Dashboard.base` | Published navigation, lists and live Obsidian views. |
| `Metadata/manifest.json` | Consumer entry point containing item identities, paths, relationships, checksums and visibility. |
| `Metadata/source/`, `Metadata/text/`, `Metadata/comments/` | Source HTML as data, plain text, and separate discussions keyed by WordPress ID. |
| `Metadata/media.json`, `Metadata/conversion-report.json` | URL inventory and conversion diagnostics. Use these to investigate an absent image. |
| `Metadata/import-state.json` | Private, filtered WXR records and expected managed file hashes for future merges. |
| `index.html` | Standalone browser view of the published records. |

The cache lives separately. It keys file bytes and JSON status by the normalized URL hash. Cache entries can include failures. An update can seed missing successful entries from verified vault files. Offline mode skips the download and local recovery step. Each requested host, including redirect targets, must match the export hostname unless external downloads are enabled. A preview may still write cache files.

## Repeated imports

The kit merges at the record level, regenerates all derived output in staging, and installs at the file level. A title change can affect the source note, its inbound links, the viewer and several indexes.

1. Validate the format, version, site and manifest checksum. A pre-update vault needs its original WXR and reproducible outputs to establish a baseline.
2. Retain absent IDs. Replace supplied records unless comparable modification times show an older revision. A supplied record replaces its comment set. Duplicate IDs in one export and incompatible type changes fail.
3. Compare the previous expected hash, current disk hash and proposed hash for each managed path. Missing files count as absent values. New and retired paths participate in this comparison.

| Condition | Result |
| --- | --- |
| Expected and proposed match | Leave disk untouched. Report any local divergence. |
| Disk already matches proposed | No file write needed. |
| Disk matches expected and proposed differs | Plan creation, replacement or retirement. |
| All three differ | Report a conflict and stop the whole update before installation. |

4. Exclude `.obsidian/` and `Dashboard.base` from managed updates. The verifier checks the staged snapshot, so it cannot guarantee that locally edited files match generated content.
5. A dry run ends with the plan. Otherwise, back up affected originals beside the vault, record new paths in `changes.json`, recheck each target and replace files individually. The manifest and then state are installed last. On a write exception the installer attempts to restore completed writes. A crash can still interrupt the operation. Keep an independent backup.

## Debugging

- **Missing content:** Compare the source sidecar, the note body, and the corresponding plain text. Inspect report notices for script-only content and unsupported markup.
- **Broken media:** Find the occurrence in the item, look up its normalized URL in the inventory, then check its local path, hash or failure reason. A saved link does not guarantee live playback.
- **Unexpected update:** Check the input site's URL, numeric IDs, timestamps, cache and `local_changes_kept` before editing anything. Inspect backup logs for renamed files.
- **Validation:** `verify.py` checks archive paths, hashes, IDs, comment counts, referenced records, local Markdown paths, unresolved tokens and dashboard YAML. Browser rendering, accessibility, remote availability and the appearance of Bases require separate checks.
