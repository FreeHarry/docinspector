"""Find the files of a project and check them."""

import itertools
import typing as t
from pathlib import Path

from docinspector.rules import check_module
from docinspector.source import Module, Project

UNREADABLE = "file"

# ============================================================================ #
# Files


def find_files(paths: t.Iterable[Path], project: Project) -> list[Path]:
    """Return the Python files in ``paths`` that are to be checked.

    Excluded, generated and hidden files are left out; hidden ones only if
    they are not in ``paths`` themselves.
    """
    files: set[Path] = set()
    for path in paths:
        if not path.is_dir():
            files.add(path)
            continue
        files.update(
            file
            for file in path.rglob("*.py")
            if file.is_file()
            and not any(
                part.startswith(".") for part in file.relative_to(path).parts
            )
        )
    return sorted(
        file
        for file in files
        if not project.is_excluded(file) and not is_generated(file, project)
    )


def is_generated(path: Path, project: Project) -> bool:
    """Check whether the first comments in ``path`` contain a marker.

    The markers are a setting of ``project``; their case doesn't matter.
    """
    # A byte order mark would hide the first comment.
    text = path.read_text(encoding="utf-8-sig", errors="replace").casefold()
    comments = itertools.takewhile(
        lambda line: line.startswith("#") or not line.strip(),
        text.splitlines(),
    )
    markers = [item.casefold() for item in project.config.generated_markers]
    return any(marker in line for line in comments for marker in markers)


# ============================================================================ #
# Checks


class Problem(t.NamedTuple):
    """A problem in the file ``path``.

    ``rule`` is a key of :data:`docinspector.config.RULES`, or
    :data:`UNREADABLE` for files that are no valid Python.
    """

    path: Path
    line: int
    rule: str
    text: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: [{self.rule}] {self.text}"


def check_file(path: Path, project: Project) -> list[Problem]:
    """Return the problems in the file ``path``, sorted by line."""
    try:
        module = Module(path, project.module_name(path), project)
        ignored = project.ignored_rules(path)
        found = [Problem(path, *item) for item in check_module(module, ignored)]
    except SyntaxError as err:  # maybe in an imported own module
        file = Path(err.filename or path)
        return [Problem(file, err.lineno or 1, UNREADABLE, err.msg)]
    return sorted(found, key=lambda item: (item.line, item.text))


def check_paths(paths: t.Iterable[Path], project: Project) -> list[Problem]:
    """Return the problems in all files and folders in ``paths``."""
    return check_files(find_files(paths, project), project)


def check_files(files: t.Sequence[Path], project: Project) -> list[Problem]:
    """Return the problems in exactly these ``files``, each one once."""
    given = {file.resolve(): file for file in files}
    problems = (
        problem._replace(path=given.get(problem.path.resolve(), problem.path))
        for file in files
        for problem in check_file(file, project)
    )
    return list(dict.fromkeys(problems))  # several can import a broken one
