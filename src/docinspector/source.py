"""Own Python files: the project, its modules and what they define."""

import ast
import functools
import importlib.util
import typing as t
from pathlib import Path, PurePath

from docinspector.config import Config

type Function = ast.FunctionDef | ast.AsyncFunctionDef
type Documented = ast.Module | ast.ClassDef | Function

FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
OWNERS = {"self", "cls", "mcs", "mcls", "metacls"}

# ============================================================================ #
# Definitions


def definitions(scope: Documented) -> dict[str, ast.AST]:
    """Return what ``scope`` defines, attributes set in methods included."""
    found: dict[str, ast.AST] = {}
    todo: list[ast.AST] = list(scope.body)
    while todo:
        node = todo.pop()
        if isinstance(node, (ast.ClassDef, *FUNCTION)):
            if "overload" in map(last_name, node.decorator_list):
                found.setdefault(node.name, node)
            else:
                found[node.name] = node
            if isinstance(scope, ast.ClassDef) and isinstance(node, FUNCTION):
                for item in self_attributes(node):
                    found.setdefault(item.attr, item)
            continue
        if isinstance(node, ast.comprehension):  # its target stays inside
            todo += [node.iter, *node.ifs]
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.setdefault(node.id, node)
        todo.extend(ast.iter_child_nodes(node))
    return found


def self_attributes(node: ast.AST) -> t.Iterator[ast.Attribute]:
    """Yield the attributes set on 'self' or 'cls', but not in classes."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.ClassDef):
            continue
        if (
            isinstance(child, ast.Attribute)
            and isinstance(child.ctx, ast.Store)
            and isinstance(child.value, ast.Name)
            and child.value.id in OWNERS
        ):
            yield child
        yield from self_attributes(child)


def last_name(node: ast.expr) -> str:
    """Return the name in ``node`` without the modules before it."""
    return ast.unparse(node).split(".")[-1]


# ============================================================================ #
# Project and modules


class Module:
    """An own module with the names it defines.

    A folder at ``path`` is a namespace package, which defines nothing. Raise
    :exc:`SyntaxError` if the file is no valid Python in UTF-8.
    """

    def __init__(self, path: Path, name: str, project: "Project") -> None:
        self.project = project
        self.name = name
        self.package = (
            name if path.stem == "__init__" else name.rpartition(".")[0]
        )
        self.pending: set[object] = set()  # names and classes in progress
        try:
            source = "" if path.is_dir() else path.read_text(encoding="utf-8")
        except UnicodeDecodeError as err:
            line = err.object.count(b"\n", 0, err.start) + 1
            place = (str(path), line, None, None)
            raise SyntaxError("file is not UTF-8", place) from err
        self.source = source.removeprefix("\ufeff")  # byte order mark
        try:
            self.tree = ast.parse(self.source, str(path))
        except SyntaxError as err:  # without a place for null bytes
            err.filename = err.filename or str(path)
            err.lineno = err.lineno or 1
            raise

    # ========== #

    @functools.cached_property
    def imports(self) -> dict[str, ast.AST]:
        """The imported names, lazy imports in functions included."""
        return {
            alias.asname or alias.name.split(".")[0]: node
            for node in ast.walk(self.tree)
            if isinstance(node, ast.Import | ast.ImportFrom)
            for alias in node.names
            if alias.name != "*"
        }

    @functools.cached_property
    def star_imports(self) -> list[ast.ImportFrom]:
        """The imports of all names from another module."""
        return [
            node
            for node in ast.walk(self.tree)
            if isinstance(node, ast.ImportFrom) and node.names[0].name == "*"
        ]

    @functools.cached_property
    def names(self) -> dict[str, ast.AST]:
        """The imports and definitions.

        Imports hide variables, which are often a fallback for them.
        """
        found = definitions(self.tree)
        solid = {
            name: node
            for name, node in found.items()
            if isinstance(node, (ast.ClassDef, *FUNCTION))
        }
        return found | self.imports | solid

    @functools.cached_property
    def scopes(self) -> dict[ast.AST, list[ast.AST]]:
        """The classes and functions around each one, itself included."""
        found: dict[ast.AST, list[ast.AST]] = {}
        todo: list[tuple[ast.AST, list[ast.AST]]] = [(self.tree, [])]
        while todo:
            node, scopes = todo.pop()
            if isinstance(node, (ast.ClassDef, *FUNCTION)):
                scopes = found[node] = [*scopes, node]
            todo.extend((item, scopes) for item in ast.iter_child_nodes(node))
        return found


class Project:
    """The project in the folder ``root`` with its own modules.

    Own modules are parsed once and never imported.
    """

    def __init__(self, root: Path, config: Config | None = None) -> None:
        self.root = root.resolve()
        self.config = config or Config()
        self.__modules: dict[str, Module | None] = {}

    # ========== #

    def __find_module(self, name: str) -> Module | None:
        parts = name.split(".")
        if not all(map(str.isidentifier, parts)):
            return None
        for base in self.source_roots:
            path = base.joinpath(*parts)
            for file in (path / "__init__.py", path.with_suffix(".py")):
                if file.is_file():
                    return Module(file, name, self)
        for base in self.source_roots:
            path = base.joinpath(*parts)
            if any(path.rglob("*.py")) and self.__is_namespace(name):
                return Module(path, name, self)
        return None

    def __is_namespace(self, name: str) -> bool:
        """Check whether no regular package hides the own folder ``name``."""
        parent = name.rpartition(".")[0]
        if parent:
            return self.own_module(parent) is not None
        spec = importlib.util.find_spec(name)
        return spec is None or spec.origin is None

    # ========== #

    @property
    def source_roots(self) -> list[Path]:
        """The folders in which own modules are looked up."""
        return [self.root / name for name in self.config.source_roots]

    def own_module(self, name: str) -> Module | None:
        """Return the own module ``name``, or `None` for foreign ones."""
        if name not in self.__modules:
            self.__modules[name] = self.__find_module(name)
        return self.__modules[name]

    def module_name(self, path: Path) -> str:
        """Return the dotted name of the module at ``path``."""
        path = path.resolve().with_suffix("")
        for base in self.source_roots:
            if path.is_relative_to(base.resolve()):
                parts = path.relative_to(base.resolve()).parts
                return ".".join(parts).removesuffix(".__init__")
        return path.name

    def relative_path(self, path: Path) -> PurePath | None:
        """Return ``path`` relative to the root, or `None` if outside."""
        path = path.resolve()
        if not path.is_relative_to(self.root):
            return None
        return path.relative_to(self.root)

    def is_excluded(self, path: Path) -> bool:
        """Check whether the settings exclude the file ``path``."""
        relative = self.relative_path(path)
        return relative is not None and self.config.excludes(relative)

    def ignored_rules(self, path: Path) -> set[str]:
        """Return the names of the rules that are off for ``path``."""
        relative = self.relative_path(path)
        if relative is None:
            return set(self.config.ignore)
        return self.config.ignored_rules(relative)
