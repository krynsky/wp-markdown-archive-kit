# Preservation decisions

These choices explain the behavior described in the [archive format](FORMAT.md). Revisit them when a change affects existing vaults or downstream readers.

## Use portable Markdown as the reading copy

People should be able to keep reading after a site goes offline. Each article has a Markdown body, frontmatter and relative links. Obsidian adds navigation and a dashboard. The browser reader and search text are generated views. Keep the original WXR separately because conversion can lose plugin behavior, styling and layout.

## Keep conversion separate from preservation

The initial [Flowershow](https://github.com/flowershow/wordpress-to-markdown) trial exposed cleanup work around captions, shared image paths and embeds. [Lonekorean](https://github.com/lonekorean/wordpress-export-to-markdown) provided a useful Markdown baseline with configurable metadata and image handling. The kit pins version 3.0.6 and owns record selection, media resolution, rich content restoration and output layout. Both trials required post-processing. Compare representative output before upgrading the converter, especially figures, links, shortcodes and embedded media.

## Give embeds a durable fallback

Keep provider IDs and source URLs. A YouTube iframe opened from a local file can lack the referrer YouTube expects and produce error 153. Use an Obsidian-compatible embed with a regular link in notes and a linked preview in the browser. Preserve available text for X posts alongside their links. Remote playback and missing provider content cannot be guaranteed offline.

## Preserve provenance and privacy

- Retain WordPress wall times and supplied GMT values. An export or import date cannot reconstruct the publication date.
- Save original HTML and comment threads separately. This keeps replies out of the author's search text and allows future conversion improvements. Treat all source HTML as untrusted.
- Reuse cached media by normalized URL. Preserve the original URL and record failures so a missing download can be investigated later.
- Use the manifest's `public` flag when selecting articles for published views. A published post can still be password-protected. Treat the entire vault and backups as private.

## Apply the download policy at every redirect

The site hostname in the WXR is the default download boundary. Even a first-party link can redirect to a different host. Require `--external` for that request, check each destination before connecting and allow a later opt-in to retry a blocked URL. The setting controls new requests. It does not purge existing cached files.

## Keep identity stable across conversions

Match records by site and numeric WordPress ID. Renaming an article or moving it between years can change its path. Readers should rediscover paths from the manifest. The package name changed to `wp-markdown-archive-kit` while the version 1 format identifier remains `wordpress-archive-kit` for compatibility.

## Import in one direction

A later WXR may cover just one date range. Keep omitted records, merge supplied changes and rebuild dependent views together. Compare expected, current and proposed files before writing. Stop on conflicting edits and retain backups of replaced files. This prevents a partial export from silently deleting history. Local edits never propagate back to WordPress.
