"""Settings in the table 'tool.docstrict' of 'pyproject.toml'."""

import dataclasses
import tomllib
import typing as t
from pathlib import Path, PurePath

PYPROJECT = "pyproject.toml"
TABLE = "docstrict"
ROLES = ("attr", "class", "data", "exc", "func", "meth", "mod")
RULES = {
    "syntax": "invalid reStructuredText; hides the other problems",
    "literals": "a name in double backticks that is no parameter",
    "roles": "a role whose target is missing or needs another role",
    "builtins": "single backticks for no builtin constant or type",
    "constants": "a constant like `None` without backticks",
    "sections": "sections like 'Args:' instead of prose or fields",
    "fields": "unknown, repeated, incomplete or misplaced fields",
    "parameters": "':param:' fields that don't match the signature",
    "raises": "a raised exception that is not named",
    "returns": "a documented return value where nothing is returned",
    "yields": "documented yielded values where nothing is yielded",
    "comments": "a comment between signature and docstring",
}

# ============================================================================ #
# Settings


@dataclasses.dataclass(frozen=True)
class Config:
    """The settings of a project; paths and patterns are relative to its root.

    Raise :exc:`ValueError` for unknown rules and for extra roles that are
    checked anyway.
    """

    include: tuple[str, ...] = ("src", "dev", "tests")
    exclude: tuple[str, ...] = ()
    source_roots: tuple[str, ...] = ("src", ".", "dev")
    ignore: tuple[str, ...] = ()
    per_file_ignores: t.Mapping[str, tuple[str, ...]] = dataclasses.field(
        default_factory=lambda: {"tests/**": ("raises",)}
    )
    extra_roles: tuple[str, ...] = ()
    extra_directives: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for rules in (self.ignore, *self.per_file_ignores.values()):
            for rule in rules:
                if rule not in RULES:
                    known = ", ".join(RULES)
                    raise ValueError(f"unknown rule {rule!r}; use {known}")
        for role in self.extra_roles:
            if role.lower() in ROLES:
                raise ValueError(f"role {role!r} is checked, so it is no extra")

    # ========== #

    def excludes(self, path: PurePath) -> bool:
        """Check whether the relative ``path`` is excluded."""
        return any(matches(path, pattern) for pattern in self.exclude)

    def ignored_rules(self, path: PurePath) -> set[str]:
        """Return the names of the rules that are off for the relative path."""
        return set(self.ignore).union(
            *(
                rules
                for pattern, rules in self.per_file_ignores.items()
                if matches(path, pattern)
            )
        )


def matches(path: PurePath, pattern: str) -> bool:
    """Check whether ``pattern`` fits ``path`` or a folder around it."""
    folders = path.parents[:-1]  # without the root itself
    return any(item.full_match(pattern) for item in (path, *folders))


# ============================================================================ #
# Reading


def find_root(start: Path) -> Path:
    """Return the nearest folder upwards with a 'pyproject.toml'.

    Without such a file it is ``start``.
    """
    start = start.resolve()
    folders = (start, *start.parents)
    return next((x for x in folders if (x / PYPROJECT).is_file()), start)


def read_config(root: Path) -> Config:
    """Return the settings of the project in ``root``, or the defaults.

    Raise :exc:`ValueError` if the file or a setting is invalid.
    """
    path = root / PYPROJECT
    if not path.is_file():
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return parse_config(data.get("tool", {}).get(TABLE, {}))
    except ValueError as err:
        raise ValueError(f"{path}: {err}") from err


def parse_config(table: object) -> Config:
    """Return the settings in the parsed TOML ``table``.

    Raise :exc:`ValueError` for unknown keys and wrong values.
    """
    if not isinstance(table, dict):
        raise ValueError(f"'tool.{TABLE}' must be a table")
    known = {
        field.name.replace("_", "-"): field.name
        for field in dataclasses.fields(Config)
    }
    values: dict[str, t.Any] = {}
    for key, value in table.items():
        if key not in known:
            raise ValueError(f"unknown key {key!r}; use {', '.join(known)}")
        if key != "per-file-ignores":
            values[known[key]] = parse_strings(key, value)
        elif isinstance(value, dict):
            values[known[key]] = {
                pattern: parse_strings(f"{key}.{pattern}", rules)
                for pattern, rules in value.items()
            }
        else:
            raise ValueError(f"{key!r} must be a table")
    return Config(**values)


def parse_strings(key: str, value: object) -> tuple[str, ...]:
    """Return the list ``value`` of the setting ``key``.

    Raise :exc:`ValueError` if it isn't a list of filled strings.
    """
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise ValueError(f"{key!r} must be a list of non-empty strings")
    return tuple(value)
