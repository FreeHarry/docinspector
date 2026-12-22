"""Metadata has a single source: 'pyproject.toml'."""

import importlib.metadata
import tomllib
from pathlib import Path
from typing import Never

import pytest

from docinspector import PKGNAME, VERSION, read_version

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def test_version_comes_from_pyproject() -> None:
    with PYPROJECT.open("rb") as f:
        project = tomllib.load(f)["project"]
    assert project["version"] == VERSION
    assert project["name"] == PKGNAME


def test_read_version_prefers_pyproject(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nversion = "9.8.7"\n', encoding="utf-8"
    )
    assert read_version(tmp_path) == "9.8.7"


def test_read_version_falls_back_to_metadata(tmp_path: Path) -> None:
    assert read_version(tmp_path) == VERSION
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    assert read_version(tmp_path) == VERSION


def test_read_version_without_any_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(_name: str) -> Never:
        raise importlib.metadata.PackageNotFoundError

    monkeypatch.setattr(importlib.metadata, "version", missing)
    with pytest.raises(LookupError):
        read_version(tmp_path)
