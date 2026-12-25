# Spec

Purpose, modules and decisions of this project. Maintained with the `spec`
skill. Max 80 lines, one line per entry.

## Purpose

- Check that docstrings match the code and the style in `docs/`.
- Used as a dev dependency in the quality gate and edit hooks of other repos.

## Modules

Each module imports only from those above it.

| Module | Role |
|---|---|
| `config` | Settings from `[tool.docinspector]`, rule names, project root |
| `source` | `Project`, parsed own `Module`s and their definitions |
| `lookup` | What a name stands for, its role and parameters |
| `raising` | Exceptions that a function raises itself and lets through |
| `markup` | docutils: roles, directives, parsed docstring and fields |
| `rules` | The checks of a docstring, a constructor and a module |
| `runner` | Files to check, `Problem`s |
| `launcher` | Command line and exit codes |

## Data flow

- `pyproject.toml` → `Config` → `Project` → `Module`s (`ast`).
- Docstring → `Markup` (docutils) → rules + `lookup` → `Problem`s → stdout.

## Decisions

- Own code is parsed, never imported; other packages are imported for lookups.
- So it runs in the environment of the checked project, not with `uvx`.
- docutils instead of regexes: exact reStructuredText errors.
- Wrong settings are usage errors, so that typos can't weaken a gate.
- `exclude` applies to given paths, too, so hooks can pass any file.
- `docs/` holds the docstring rules in full, `STYLE.md` only unchecked ones.
- Double backticks are for parameters, `:code:` is the way out for other words.
- Class and constructor docstrings are separate, as Sphinx can show both.
- Generated files are recognised by markers in their header, not by paths.
- The website is published per release, so that it matches PyPI.
