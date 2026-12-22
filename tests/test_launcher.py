"""Command line behaviour and exit codes of the launcher."""

import subprocess
import sys
from pathlib import Path
from typing import Never

import pytest
from hypothesis import given
from hypothesis import strategies as st

import docstrict
from docstrict import VERSION, launcher
from docstrict.source import Project


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the current folder, an empty project."""
    (tmp_path / "pyproject.toml").touch()
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_problems_are_printed(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = root / "src" / "mod.py"
    path.parent.mkdir()
    path.write_text('"""Return None."""\n', encoding="utf-8")
    assert launcher.launch([]) == launcher.EXIT_ERROR
    expected = f"{path}:1: [constants] None without backticks\n"
    assert capsys.readouterr().out == expected
    path.write_text('"""Return `None`."""\n', encoding="utf-8")
    assert launcher.launch([]) == launcher.EXIT_OK
    assert capsys.readouterr().out == ""


def test_project_is_found_from_a_subfolder(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (root / "src").mkdir()
    (root / "dev").mkdir()
    (root / "src" / "mod.py").write_text('"""A `b`."""\n', encoding="utf-8")
    monkeypatch.chdir(root / "dev")
    assert launcher.launch([]) == launcher.EXIT_ERROR


@pytest.mark.usefixtures("root")
def test_nothing_to_check_is_a_warning(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert launcher.launch([]) == launcher.EXIT_OK
    assert "No Python files" in capsys.readouterr().err
    assert launcher.launch(["."]) == launcher.EXIT_OK
    assert capsys.readouterr().err == ""


@pytest.mark.usefixtures("root")
def test_missing_path_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as err:
        launcher.launch(["missing-dir"])
    assert err.value.code == 2


def test_wrong_setting_is_a_usage_error(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (root / "pyproject.toml").write_text(
        "[tool.docstrict]\nx = 1\n", encoding="utf-8"
    )
    with pytest.raises(SystemExit) as err:
        launcher.launch([])
    assert err.value.code == 2
    assert "unknown key 'x'" in capsys.readouterr().err


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
def test_unexpected_end_returns_error(
    monkeypatch: pytest.MonkeyPatch, error: type[BaseException]
) -> None:
    def fail(_paths: list[Path], _project: Project) -> Never:
        raise error

    monkeypatch.setattr(launcher, "run", fail)
    assert launcher.launch([]) == launcher.EXIT_ERROR


@given(st.lists(st.text(alphabet="abc-", min_size=1), max_size=3))
def test_parser_never_crashes(argv: list[str]) -> None:
    try:
        launcher.create_parser().parse_args(argv)
        code = 0
    except SystemExit as exc:
        code = exc.code
    assert code in (0, 2)


@pytest.mark.parametrize(
    "target", [["-m", "docstrict"], [str(Path(docstrict.__file__).parent)]]
)
def test_smoke_version(target: list[str]) -> None:
    result = subprocess.run(
        [sys.executable, *target, "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert VERSION in result.stdout
