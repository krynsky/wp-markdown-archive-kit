# Working on WordPress Markdown Archive Kit

This is a standalone preservation tool. A person with a WordPress export should be able to read the result in a text editor, in Obsidian, or in a browser without a running WordPress site.

## Start here

- Check `git status -sb` and respect existing work. Read [README.md](README.md) for user workflows and [ARCHITECTURE.md](ARCHITECTURE.md) for code ownership.
- If `CODEX_CONTEXT.md` exists locally, read it for owner-specific context. Keep its contents private. Never force-add it, quote it in public materials, or copy its examples into tests. A fresh clone works without it.
- Consult [DECISIONS.md](DECISIONS.md) before changing behavior and [FORMAT.md](FORMAT.md) before changing output. [ROADMAP.md](ROADMAP.md) lists proposals, not standing instructions to implement or publish them.

## Protect the archive

1. Treat exports, HTML, comments, metadata, URLs and filenames as untrusted input. Never execute embedded scripts. Keep path resolution confined to the intended archive and respect network opt-ins.
2. Preserve the site and numeric WordPress ID as identity. Body text, title, slug and filenames can collide. Keep the version 1 format identifier stable.
3. Maintain the separation between private records and published views. Check the actual data embedded in `index.html`, including drafts and password-protected records. Hidden UI alone is insufficient.
4. Keep incremental updates one-way. Stage and verify before writes, avoid clobbering local edits, retain omitted records and test recovery from interrupted writes. Preserve personal files and Obsidian settings.
5. Use synthetic exports and temporary destinations. Keep real XML, caches, archives, databases and backups outside the checkout. Never use a personal vault as a scratch destination.

## Development loop

Follow the Windows setup in the README. Python 3.12 runs the CLI. Node.js 20.12.2 or newer runs the pinned converter and renderers. No application server is required.

~~~powershell
git status -sb
.\.venv\Scripts\python.exe -m unittest -v
git diff --check
~~~

- Run the full test suite after code changes. The current tests use temporary files and local fixtures. Add a regression test for each fixed failure.
- For output changes, build a disposable vault and run `verify.py` against it. For update changes, exercise a dry run, an applied update, a repeat with zero writes, and a conflicting local edit.
- For viewer changes, open the generated file directly. Check search, year selection, internal navigation, back behavior, local media and nonpublic exclusion. For Bases changes, inspect Home and the dashboard in Obsidian. Say which checks you actually performed.
- Keep dependency pins and lockfiles in sync. Document output changes and migration requirements in FORMAT.md. Record user-visible changes under Unreleased in [CHANGELOG.md](CHANGELOG.md).

## Sharing work

Inspect `git diff --cached` and `git status --short --ignored`. Use explicit paths when staging. Keep public documentation independent of local consumers. A release requires its own request. Local Git ignore rules do not protect a ZIP made from the entire working directory.
