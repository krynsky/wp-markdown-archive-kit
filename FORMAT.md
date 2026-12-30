# WP Markdown Archive Kit archive format 1

Version 1 retains the original `wordpress-archive-kit` format identifier so existing vaults remain compatible.

No migration is required for kit 0.3.0. The download policy may leave a cross-host redirect unresolved on a fresh build. Existing cached assets remain usable.

Start at `Metadata/manifest.json`. Treat the archive as a snapshot. Import items from the manifest only. A recursive file import will duplicate the indexes, source documents, media, and text.

## Identity and visibility

- Use the pair (site, wordpress_id) as identity. The id field combines the two. When migrating an existing collection, match its site and WordPress post ID. Keep the original item identities and user edits when reconciling. Titles, slugs, paths and content hashes can collide or change.
- source is the original permalink. source_platform is wordpress. content_type is blog_post or web_page. Preserve status, author, original_tags, categories and slug. Use public as the publication filter. Treat nonpublic items as private, even if status says publish.
- created uses the site calendar. post_date and modified are WordPress wall times without timezone offsets. The matching _gmt fields represent UTC when supplied. published is absent or null for unpublished posts. Never infer publication time from file timestamps.

## Reading, indexing and links

- All file paths in the manifest are relative to the vault root. Resolve paths within that root. Markdown links are relative to the note and may use percent encoding.
- path points at the Markdown note. Read its YAML metadata and retain the Markdown body for display. Exclude the generated footer beginning with the HTML comment containing archive-navigation. body_sha256 covers the trimmed UTF-8 Markdown body. sha256 covers the entire file.
- text_path and text_sha256 refer to plain text derived from that body, suitable for chunking. Comments are separate. An empty draft can have empty text.
- source_path points to JSON containing the original post HTML and WordPress ID. source_html_sha256 covers the decoded, trimmed HTML string. Never execute it. Use the Markdown for display.
- links contains the unique WP IDs of resolved links. Do not guess a destination for ambiguous permalinks. Resolve article links after importing the IDs.
- image is the vault-relative cover path. cover holds the equivalent Obsidian reference. A first available image may substitute for a missing featured image. featured_url identifies the original featured attachment where available.
- media holds inline occurrences, including alt text, caption, original URL, normalized media key and optional path. Use the note for exact placement. media_path points to the shared URL map with file paths, dimensions when known, attachment records, origin or failure information and SHA-256 hashes. Some URLs share a file. Do not treat every file as a separate post.
- embeds holds YouTube and X IDs, original links, archived X text when available and other embed links. Render only known providers with appropriate user settings and offline fallbacks. A recorded ID is no guarantee of live availability.
- comments_path exists only when a post has responses. Each entry retains id, parent, type, approved, author, author_url, date, date_gmt and content. Respect moderation and parent links. Separate pingbacks and trackbacks from ordinary replies. Dedicated email and IP fields are omitted. Treat comment content as untrusted HTML.
- Preserve the original XML separately. input_sha256 fingerprints the last WXR that supplied a changed record set. After partial updates it does not represent a complete export. Before retiring a previous import, verify counts by site and status, save a database backup and test reconciliation on a copy.

## Import state

Metadata/import-state.json is private converter state. Other applications should ignore it. Version 1 stores the site, filtered XML records keyed by numeric ID (including attachment records), and expected checksums of converter-managed outputs. Protected posts use a placeholder instead of the original password. Dedicated comment email and IP fields are excluded. The manifest remains the authoritative list for consumers.

An update rebuilds the derived views from the merged records. Use item-level hashes to detect changes. Managed filenames can change when a title, year, or visibility changes. Records omitted from a later WXR are retained. Do not infer deletion from omission.
