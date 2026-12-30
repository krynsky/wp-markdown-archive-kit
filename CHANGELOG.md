# Changelog

The versions below describe local development milestones. They do not indicate published releases. Archive format versions are tracked separately in [FORMAT.md](FORMAT.md).

## Unreleased

### 0.3.0 (planned first public release)

- Adopted the name WP Markdown Archive Kit and the MIT license. Archive format 1 remains compatible with existing vaults.
- Updated Markdown-it to 14.4.1 and raised the Node.js minimum to 24 to support the locked dependencies.
- Expanded Windows setup and clarified network access during conversion and reading.
- Restricted downloads and redirects to the site hostname unless `--external` is enabled. Existing cached files remain available.
- Checked archive paths before reading metadata and reported malformed exports at the command line.
- Added a fictional demo, screenshots, security guidance and offline regression tests on Windows with Node.js 24 and 26.
- Added a contributor guide, architecture walkthrough, preservation decisions, release checklist and project history.
- Linked the project documentation from the README and expanded the converter comparison.

## 0.2.0 · 2026-12-29

- Added repeat imports, staged verification, dry-run previews, conflict detection and backups. Partial exports retain omitted records.
- Renamed the project to WordPress Markdown Archive Kit and documented standalone use. Existing format 1 archives retain their original identifier.

## 0.1.0 · 2026-12-29

- Converted WordPress posts and pages to Markdown with local media, captions, embed references and internal links.
- Generated Obsidian navigation, a dashboard and a browser reader.
- Added a manifest, source HTML records, comment files, plain text and archive verification.
