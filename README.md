# docinspector

Checks that Python docstrings match the code and strict markup rules. Made
for prose docstrings in reStructuredText with the roles and fields of Sphinx.

- Finds outdated names, parameters, exceptions and return values.
- Checks the markup with docutils, and that each role fits its target.
- Adaptable per project in `pyproject.toml`.
- Runs on Windows, Linux and macOS.

## Requirements

- Python >= 3.13.4
- [uv](https://docs.astral.sh/uv/)

## Installation

Add it to the dev dependencies of the project to check:

```toml
[dependency-groups]
lint = ["docinspector"]

[tool.uv.sources]
docinspector = {path = "../docinspector", editable = true}
```

Don't use `uv tool` or `uvx`: to verify roles like ``:class:`wx.Frame` ``,
docinspector needs the installed dependencies of your project, so it must run in
the same environment. Of your own code it only reads the source, without
running it.

## Usage

```bash
uv run docinspector [-h] [--version] [-v] [PATH ...]
```

Without `PATH` it checks the folders in `include`. The project is the nearest
folder upwards with a `pyproject.toml`. `-v` logs debug messages. Exit codes:
0 ok, 1 problems or error, 2 usage or wrong settings.

```text
src/app/core.py:12: [raises] raises KeyError, but :exc:`KeyError` is missing
```

## Documentation

| Page | Content |
|---|---|
| [Installation](docs/source/pages/installation.rst) | Set up as dev dependency |
| [Usage](docs/source/pages/usage.rst) | Command line, exit codes, quality gate |
| [Settings](docs/source/pages/settings.rst) | `[tool.docinspector]` in `pyproject.toml` |
| [How to write docstrings](docs/source/pages/style.rst) | The style in full |
| [Rules](docs/source/pages/rules.rst) | Each check with a bad and a good example |
| [API reference](docs/source/pages/api.rst) | Use as a library |

## Development

```bash
uv sync
git config core.hooksPath dev/githooks   # run the gate before each commit
```

| Task | Command |
|---|---|
| Quality gate (format, lint, docstrings, types, tests) | `uv run dev/check.py` |
| Apply format and lint fixes | `uv run dev/check.py --fix` |
| Single test | `uv run pytest tests/test_x.py::test_y` |
| Build the documentation in `docs/build/html` | `uv run docs/make.py` |
| Bump version | `uv version --bump patch\|minor\|major` |
| Build sdist and wheel | `uv build` |

Project metadata, including the version, lives only in `pyproject.toml`.
Code style: [dev/STYLE.md](dev/STYLE.md); architecture: [dev/SPEC.md](dev/SPEC.md).

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE.txt) © Harald Hanöfner
