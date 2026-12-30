# Contributing

Start with the [Windows setup](README.md#quick-start-on-windows), then run the [fictional demo](README.md#try-the-demo). See [Architecture](ARCHITECTURE.md) for code ownership and [Preservation decisions](DECISIONS.md) for design constraints.

For bug reports, include the kit version, operating system, runtime versions and a minimal fictional example with expected and actual results. Review [security reporting](SECURITY.md) before posting anything sensitive.

## Before submitting a change

1. Reproduce the issue in a temporary folder outside the checkout. Add a regression test that runs without a network connection.
2. Run the full test suite and `git diff --check`. Keep the dependency pins and lockfile synchronized.
3. For conversion changes, rebuild the demo and run `verify.py`. Check private records against the actual reader data. For update changes, preview, apply, repeat and test an edited note.
4. Record user-visible changes under Unreleased in [the changelog](CHANGELOG.md). Document changes to archive files and migration requirements in [the format guide](FORMAT.md).
5. Describe what you tested. Check every staged file for private content before submitting. Keep generated vaults and local configuration outside the repository.

[AGENTS.md](AGENTS.md) lists additional project conventions and manual checks.
