"""Command line: parse arguments, run, map results to exit codes."""

import argparse
import io
import logging
import sys
from pathlib import Path

from docinspector import PKGNAME, VERSION
from docinspector.config import find_root, read_config
from docinspector.runner import check_files, find_files
from docinspector.source import Project

logger = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_ERROR = 1

# ============================================================================ #
# Entry point


def launch(argv: list[str] | None = None) -> int:
    """Run the application and return its exit code.

    Unexpected errors are logged with traceback and end with
    :data:`EXIT_ERROR`. ``argv`` defaults to the command line arguments.
    """
    parser = create_parser()
    args = parser.parse_args(argv)
    init_logging(args.verbose)
    try:
        project = read_project(args.paths)
    except ValueError as err:
        parser.error(str(err))
    try:
        return run(args.paths, project)
    except KeyboardInterrupt:
        logger.warning("Interrupted by user.")
        return EXIT_ERROR
    except Exception:
        logger.exception("Unexpected error.")
        return EXIT_ERROR


def create_parser() -> argparse.ArgumentParser:
    """Return the parser of the command line arguments."""
    parser = argparse.ArgumentParser(
        prog=PKGNAME,
        description="Check that docstrings match the code and markup rules.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        metavar="PATH",
        help="file or folder; default: 'include' in pyproject.toml",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {VERSION}"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="log debug messages"
    )
    return parser


def init_logging(verbose: bool = False) -> None:
    """Log to stderr."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
        force=True,
    )


def read_project(paths: list[Path]) -> Project:
    """Return the project around the current folder.

    Raise :exc:`ValueError` if its settings are invalid or one of ``paths``
    is missing.
    """
    for path in paths:
        if not path.exists():
            raise ValueError(f"no such file or directory: {path}")
    root = find_root(Path.cwd())
    return Project(root, read_config(root))


def run(paths: list[Path], project: Project) -> int:
    """Print the problems in ``paths`` and return the exit code.

    Without ``paths`` the included folders of ``project`` are checked.
    """
    logger.debug("Project: %s, settings: %s", project.root, project.config)
    if isinstance(sys.stdout, io.TextIOWrapper):  # maybe not UTF-8
        sys.stdout.reconfigure(errors="backslashreplace")
    root = project.root.relative_to(Path.cwd().resolve(), walk_up=True)
    included = [root / name for name in project.config.include]
    files = find_files(
        paths or [path for path in included if path.exists()], project
    )
    logger.debug("Files: %d", len(files))
    if not files and not paths:
        logger.warning("No Python files to check; see the setting 'include'.")
    problems = check_files(files, project)
    for problem in problems:
        print(problem)
    return EXIT_ERROR if problems else EXIT_OK
