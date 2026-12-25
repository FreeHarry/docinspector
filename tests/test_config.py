"""Settings: reading, validation and effect."""

import re
import textwrap
import tomllib
from pathlib import Path, PurePath

import pytest
from hypothesis import given
from hypothesis import strategies as st

from docinspector.config import (
    RULES,
    Config,
    find_root,
    matches,
    parse_config,
    read_config,
)
from tests.factory import check, problems

NAMES = st.text(alphabet="abc_", min_size=1, max_size=5)
PAGES = Path(__file__).resolve().parent.parent / "docs/source/pages"

# One source per rule that breaks only this rule.
BROKEN = {
    "syntax": '"""A *b."""\n',
    "literals": '"""A ``b``."""\n',
    "roles": '"""A :class:`B`."""\n',
    "builtins": '"""A `b`."""\n',
    "constants": '"""A None."""\n',
    "sections": '"""S.\n\nNotes:\n"""\n',
    "fields": '"""S.\n\n:type a: B\n"""\n',
    "parameters": 'def f(a, b):\n    """S.\n\n    :param a: A.\n    """\n',
    "raises": 'def f():\n    """S."""\n    raise KeyError\n',
    "returns": 'def f() -> None:\n    """Return it."""\n',
    "yields": 'def f() -> None:\n    """Yield it."""\n',
    "comments": 'def f():\n    # C.\n    """S."""\n',
    "constructors": 'class A:\n    def __init__(self):\n        """S."""\n',
}

# ============================================================================ #
# Reading


def test_defaults_without_file_or_table(tmp_path: Path) -> None:
    assert read_config(tmp_path) == Config()
    (tmp_path / "pyproject.toml").write_text("[tool.x]\n", encoding="utf-8")
    assert read_config(tmp_path) == Config()


def test_all_settings_are_read(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[tool.docinspector]
include = ["app"]
exclude = ["app/x"]
generated-markers = ["made by"]
source-roots = ["app"]
ignore = ["roles"]
per-file-ignores = {"a.py" = ["raises", "fields"]}
extra-roles = ["ref"]
extra-directives = ["versionadded"]
""",
        encoding="utf-8",
    )
    assert read_config(tmp_path) == Config(
        include=("app",),
        exclude=("app/x",),
        generated_markers=("made by",),
        source_roots=("app",),
        ignore=("roles",),
        per_file_ignores={"a.py": ("raises", "fields")},
        extra_roles=("ref",),
        extra_directives=("versionadded",),
    )


@pytest.mark.parametrize(
    ("table", "problem"),
    [
        ([], "'tool.docinspector' must be a table"),
        ({"excludes": []}, "unknown key 'excludes'"),
        ({"source_roots": []}, "unknown key 'source_roots'"),
        ({"exclude": "a"}, "'exclude' must be a list"),
        ({"exclude": [1]}, "'exclude' must be a list"),
        ({"exclude": [""]}, "'exclude' must be a list"),
        ({"ignore": ["raise"]}, "unknown rule 'raise'"),
        ({"ignore": ["file"]}, "unknown rule 'file'"),
        ({"per-file-ignores": ["raises"]}, "must be a table"),
        ({"per-file-ignores": {"a": "raises"}}, "'per-file-ignores.a' must"),
        ({"per-file-ignores": {"a": ["x"]}}, "unknown rule 'x'"),
        ({"extra-roles": ["Class"]}, "role 'Class' is checked"),
    ],
)
def test_wrong_settings_are_refused(table: object, problem: str) -> None:
    with pytest.raises(ValueError, match=re.escape(problem)):
        parse_config(table)


def test_invalid_toml_names_the_file(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool", encoding="utf-8")
    with pytest.raises(ValueError, match=re.escape(str(path))):
        read_config(tmp_path)


def test_tool_must_be_a_table(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("tool = 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="'tool' must be a table"):
        read_config(tmp_path)


def test_root_is_the_nearest_project(tmp_path: Path) -> None:
    folder = tmp_path / "a" / "b"
    folder.mkdir(parents=True)
    (tmp_path / "pyproject.toml").touch()
    assert find_root(folder) == tmp_path.resolve()
    (tmp_path / "a" / "pyproject.toml").touch()
    assert find_root(folder) == (tmp_path / "a").resolve()


@given(st.lists(NAMES, min_size=1, max_size=5), st.data())
def test_pattern_of_a_folder_matches_all_in_it(
    parts: list[str], data: st.DataObject
) -> None:
    path = PurePath(*parts)
    count = data.draw(st.integers(1, len(parts)))
    folder = "/".join(parts[:count])
    assert matches(path, folder)
    assert matches(path, f"**/{parts[count - 1]}")
    assert not matches(path, f"{folder}x")


# ============================================================================ #
# Effect


def test_there_is_a_source_for_each_rule() -> None:
    assert BROKEN.keys() == RULES.keys()


@pytest.mark.parametrize("rule", RULES)
def test_each_rule_can_be_ignored(tmp_path: Path, rule: str) -> None:
    source = BROKEN[rule]
    assert [item.rule for item in check(tmp_path, source)] == [rule]
    assert check(tmp_path, source, Config(ignore=(rule,))) == []


def test_ignored_syntax_does_not_hide_other_problems(tmp_path: Path) -> None:
    source = '"""A *b and None."""\n'
    found = check(tmp_path, source, Config(ignore=("syntax",)))
    assert [item.rule for item in found] == ["constants"]


@pytest.mark.parametrize(
    ("name", "ignores", "count"),
    [
        ("tests/mod.py", None, 0),
        ("tests/ui/mod.py", None, 0),
        ("src/mod.py", None, 1),
        ("tests/mod.py", {}, 1),
        ("src/mod.py", {"src": ("raises",)}, 0),
    ],
)
def test_rules_can_be_ignored_per_file(
    tmp_path: Path,
    name: str,
    ignores: dict[str, tuple[str, ...]] | None,
    count: int,
) -> None:
    config = Config() if ignores is None else Config(per_file_ignores=ignores)
    assert len(check(tmp_path, BROKEN["raises"], config, name)) == count


def test_source_roots_are_searched(tmp_path: Path) -> None:
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "other.py").touch()
    source = '"""Use :mod:`other`."""\n'
    assert len(problems(tmp_path, source)) == 1
    config = Config(source_roots=("lib",))
    assert problems(tmp_path, source, config) == []


def test_extra_roles_are_not_checked(tmp_path: Path) -> None:
    source = '"""See :ref:`None <x>` and :py:class:`Gone`."""\n'
    config = Config(extra_roles=("ref", "py:class"))
    assert problems(tmp_path, source, config) == []
    found = check(tmp_path, source)
    assert {item.rule for item in found} == {"syntax"}  # forgotten again


@pytest.mark.parametrize(
    ("text", "found"),
    [
        (".. versionadded:: 1.2", []),
        (".. versionadded:: 1.2\n   A None.", ["None without backticks"]),
        (".. versionadded:: 1.2\n\n   A None.", ["None without backticks"]),
        (".. versionadded::\n\n   Use :class:`dict`.", []),
        (".. versionadded:: 1.2\n   :any: x\n\n   Text.", []),
    ],
)
def test_content_of_extra_directives_is_checked(
    tmp_path: Path, text: str, found: list[str]
) -> None:
    source = f'"""S.\n\n{text}\n"""\n'
    config = Config(extra_directives=("versionadded",))
    assert problems(tmp_path, source, config) == found
    assert {item.rule for item in check(tmp_path, source)} == {"syntax"}


# ============================================================================ #
# Documentation


def test_documented_defaults_are_complete() -> None:
    text = (PAGES / "settings.rst").read_text(encoding="utf-8")
    block = text.split(".. code-block:: toml\n")[1].split("\n\n")[0]
    table = tomllib.loads(textwrap.dedent(block))["tool"]["docinspector"]
    names = [name.replace("_", "-") for name in Config.__dataclass_fields__]
    assert list(table) == names
    assert parse_config(table) == Config()
    assert [name for name in names if f"\n``{name}``\n" not in text] == []


@pytest.mark.parametrize("rule", RULES)
def test_documented_examples_fit_the_rule(tmp_path: Path, rule: str) -> None:
    text = (PAGES / "rules.rst").read_text(encoding="utf-8")
    section = text.split(f".. _rule-{rule}:\n")[1].split("\n.. _rule-")[0]
    bad, *good = (
        textwrap.dedent(block)
        for block in re.findall(
            r":caption: (?:Bad|Good).*\n\n((?:   .*\n|\n)+)", section
        )
    )
    assert {item.rule for item in check(tmp_path, bad)} == {rule}
    assert good
    assert [item for text in good for item in check(tmp_path, text)] == []
