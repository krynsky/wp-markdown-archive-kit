# Roadmap

## Before a first public release

Use this checklist to prepare a release review. Publication is a separate owner decision.

- [ ] Review the tracked tree and all history intended for publication for personal data, local paths, private integrations, credentials and real exports. Check any proposed release archive separately.
- [ ] Choose a license, add its text and verify attribution and redistribution requirements for dependencies and example media.
- [ ] Test the [setup instructions](README.md) from a clean checkout with the supported Python and Node versions. Run the tests and verify a freshly generated vault.
- [ ] Use a synthetic site to demonstrate a post, page, figure, embed, discussion and protected post. Check the dashboard in Obsidian and open the browser reader directly from disk. Confirm the protected content is absent from the reader data.
- [ ] Apply a partial update with one added and one edited post. Verify omitted records survive, repeating the import produces no writes and a conflicting local edit is protected.
- [ ] Review known limitations, choose a release version and reconcile the [changelog](CHANGELOG.md) with the actual package and archive format versions.

## Ideas to evaluate

| Idea | How to judge it |
| --- | --- |
| Media recovery report | A reader can identify missing assets and retry them without downloading successful files again. |
| More block and shortcode fixtures | Representative exports preserve caption placement, nested lists and readable fallbacks for unsupported blocks. |
| Cross-platform checks | The same synthetic site builds and verifies on Windows, macOS and Linux, including paths with spaces and non-ASCII characters. |
| Reader compatibility examples | A small independent reader can follow the [manifest](FORMAT.md), resolve links and detect edited articles without scanning the vault. |

These ideas have no scheduled release. Live synchronization and publishing edits to WordPress are outside the current scope.
