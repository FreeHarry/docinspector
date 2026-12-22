"""Build a small fictional project and check single modules in it."""

from pathlib import Path

from docinspector.config import Config
from docinspector.runner import Problem, check_file
from docinspector.source import Project

FILES = {
    "src/sample/__init__.py": "",
    "src/sample/conf.py": "JOKER = '*'\nlog = print\n",
    "src/sample/core/__init__.py": "",
    "src/sample/core/units.py": (
        "from .. import conf\n\n\nclass Node:\n    def get_dt(self): ...\n"
    ),
}
SOURCE = '''
import os.path
import pathlib
from sample import conf
from sample.core import units as u

LIMIT = 3


class Error(ValueError):
    pass


class Base:
    size: int = 0

    def __init__(self, a):
        """{init}"""
        self.kept = a

    def run(self): ...

    @property
    def area(self): ...


class Child(Base):
    """{cls}"""

    def go(self, a, *args, **kwargs):
        """{meth}"""


def helper(): ...
'''


def make_project(root: Path, config: Config | None = None) -> Project:
    """Return a project in ``root`` with the package 'sample'."""
    for name, text in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return Project(root, config)


def check(
    root: Path,
    source: str,
    config: Config | None = None,
    name: str = "mod.py",
) -> list[Problem]:
    """Return the problems in the new module ``name`` with ``source``."""
    project = make_project(root, config)
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return check_file(path, project)


def problems(
    root: Path, source: str, config: Config | None = None
) -> list[str]:
    """Return the problem texts found in ``source``."""
    return [problem.text for problem in check(root, source, config)]


def in_method(root: Path, text: str) -> list[str]:
    """Return the problems of a method documented with ``text``."""
    return problems(root, SOURCE.format(init="S.", cls="S.", meth=text))


def in_function(root: Path, text: str, body: str) -> list[str]:
    """Return the problems of a function with docstring and ``body``."""
    head, _, rest = body.partition("\n")
    return problems(root, f'{head}\n    """{text}"""\n{rest}\n')
