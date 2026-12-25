# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

## [0.2.0] - 2026-12-25

### Added
- Links to PyPI in the README and in GitHub deployments.
- Rule `constructors` reports missing docstrings of a class or `__init__`.

### Changed
- Rule `raises` checks class docstrings for exceptions of the constructor, too.

## [0.1.2] - 2026-12-23

### Added
- Recommended ruff rules in the documentation.
- GitHub releases with the changelog section of each version.

## [0.1.1] - 2026-12-23

### Added
- Documentation as a website on GitHub Pages.

## [0.1.0] - 2026-12-22

### Added
- Command `docinspector` checks docstrings against the code and markup rules.
- Settings in `[tool.docinspector]`: files, ignored rules, extra Sphinx markup.
- Documentation in `docs/`: usage, settings, docstring style, rules and API.

---
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow the
[Python version specifiers](https://packaging.python.org/en/latest/specifications/version-specifiers/).
