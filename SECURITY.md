# Reporting a security issue

Use **Security → Report a vulnerability** on GitHub if private reporting is enabled. Otherwise, open an issue asking the maintainer to arrange a private channel. Keep the details private until a fix is ready.

Include the kit version, operating system, Python and Node.js versions, the expected behavior and the observed result. Use fictional data. Never attach an actual export, archive, cache, backup, import state, recovery map or unredacted logs.

## Working with archives

- Convert exports you trust and use a separate destination and cache for each site. Use `--offline` to prevent download requests during conversion. An export supplies its own site address. Inspect that address before allowing downloads.
- Only enable `--external` when you accept requests to third parties, including redirects. Cached files may come from earlier runs with different settings. Opening an article can load remote thumbnails or embeds independently of conversion.
- Keep generated files private. Comments, original HTML, unpublished posts, URLs and attachments may contain personal data. Filtering articles cannot remove sensitive information quoted in a public post or stored in an image.
- Treat source HTML and comment content as data. Keep plugins disabled when inspecting a new vault. Use a trusted local recovery map and audio folder.
- Verify a freshly built vault and keep an independent backup before applying updates. Checksums can reveal accidental changes. They cannot authenticate a vault supplied by someone else.
