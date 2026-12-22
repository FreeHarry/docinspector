"""Look up what a name in a docstring or in the code stands for."""

import ast
import builtins
import importlib.util
import inspect
import pkgutil
import re
import types
import typing as t

from docstrict.source import (
    FUNCTION,
    Module,
    Project,
    definitions,
    last_name,
)

# ============================================================================ #
# Looking up names


class Found(t.NamedTuple):
    """What a name stands for.

    ``value`` is a :class:`Module` or a syntax node in ``module`` for own code,
    else the object itself.
    """

    value: object
    module: Module | None = None
    in_class: bool = False


def find(name: str, project: Project) -> Found | None:
    """Return the module or object with the absolute ``name``, if any."""
    if module := project.own_module(name):
        return Found(module)
    parent, _, last = name.rpartition(".")
    if not parent:
        return find_foreign(name)
    owner = find(parent, project)
    return owner and member(owner, last)


def find_foreign(name: str) -> Found | None:
    """Import ``name`` from another package, if possible."""
    try:
        return Found(pkgutil.resolve_name(name))
    except (ImportError, AttributeError, ValueError):
        return None


def member(owner: Found, name: str) -> Found | None:
    """Return the attribute ``name`` of ``owner``, if any."""
    value = owner.value
    if isinstance(value, Module):
        return module_member(value, name)
    if isinstance(value, ast.ClassDef):
        for cls in lineage(owner):
            if not isinstance(cls.value, ast.ClassDef):
                found = member(cls, name)
            elif node := definitions(cls.value).get(name):
                found = Found(node, cls.module, in_class=True)
            else:
                continue
            if found:
                return found
        return None
    if isinstance(value, FUNCTION):
        node = definitions(value).get(name)
        local = isinstance(node, (ast.ClassDef, *FUNCTION))
        return Found(node, owner.module) if local else None
    if isinstance(value, types.ModuleType):
        return find_foreign(f"{value.__name__}.{name}")
    if isinstance(value, ast.AST) or not hasattr(value, name):
        return None
    return Found(getattr(value, name), in_class=isinstance(value, type))


def module_member(module: Module, name: str) -> Found | None:
    """Return what ``name`` means in ``module``, submodules included."""
    if name in module.pending:  # circular import
        return None
    module.pending.add(name)
    try:
        if node := module.names.get(name):
            return follow(node, module, name)
        if submodule := module.project.own_module(f"{module.name}.{name}"):
            return Found(submodule)
        if name.startswith("_"):
            return None
        found = (follow(node, module, name) for node in module.star_imports)
        return next(filter(None, found), None)
    finally:
        module.pending.remove(name)


def follow(node: ast.AST, module: Module, name: str) -> Found | None:
    """Return what ``name`` stands for, if ``node`` is its import."""
    if not isinstance(node, ast.Import | ast.ImportFrom):
        return Found(node, module)
    source = ""
    if isinstance(node, ast.ImportFrom):
        source = "." * node.level + (node.module or "")
        try:
            source = importlib.util.resolve_name(source, module.package) + "."
        except ImportError:  # relative import outside of a package
            return None
    originals = {alias.asname: alias.name for alias in node.names}
    return find(source + originals.get(name, name), module.project)


def bases(cls: Found) -> list[Found]:
    """Return the base classes of ``cls`` that can be looked up."""
    node, module = cls.value, cls.module
    if not isinstance(node, ast.ClassDef) or not module:
        return []
    if node in module.pending:  # circular inheritance
        return []
    module.pending.add(node)
    try:
        found = []
        for expr in node.bases:
            name = ast.unparse(
                expr.value if isinstance(expr, ast.Subscript) else expr
            )
            around = module.scopes.get(node, [node])[:-1]
            for item in map(unalias, meanings(name, module, around)):
                if item.value is not node:  # hides a base of the same name
                    found.append(item)
                    break
        return found
    finally:
        module.pending.remove(node)


def lineage(cls: Found) -> t.Iterator[Found]:
    """Yield ``cls`` and all its base classes, each one once."""
    seen = []
    todo = [cls]
    while todo:
        found = todo.pop(0)
        if not any(found.value is value for value in seen):
            seen.append(found.value)
            yield found
            todo = bases(found) + todo


def meanings(
    target: str, module: Module, scopes: t.Sequence[ast.AST] = ()
) -> t.Iterator[Found]:
    """Yield all that ``target`` can mean in ``module``, best match first.

    The innermost of the ``scopes`` comes first, then the ``module``, the
    builtins and absolute names.
    """
    first, *rest = target.split(".")

    def starts() -> t.Iterator[Found | None]:
        for scope in reversed(scopes):
            yield member(Found(scope, module), first)
        yield member(Found(module), first)
        if node := module.imports.get(first):
            yield follow(node, module, first)
        if hasattr(builtins, first):
            yield Found(getattr(builtins, first))

    for found in starts():
        for name in rest:
            found = found and member(found, name)
        if found:
            yield found
    if found := find(target, module.project):
        yield found


def look_up(
    target: str, module: Module, scopes: t.Sequence[ast.AST] = ()
) -> Found | None:
    """Return the best match for ``target`` in ``module``, if any."""
    return next(meanings(target, module, scopes), None)


def unalias(found: Found) -> Found:
    """Return what an alias like ``E = KeyError`` stands for, else ``found``."""
    if not isinstance(found.value, ast.AST) or not found.module:
        origin = t.get_origin(found.value)  # as of 'typing.Iterator'
        return Found(origin) if isinstance(origin, type) else found
    value = assigned_value(found.value, found.module)
    if not isinstance(value, ast.Name | ast.Attribute):
        return found
    return look_up(ast.unparse(value), found.module) or found


def assigned_value(target: object, module: Module) -> ast.expr | None:
    """Return the expression that ``module`` assigns to the node ``target``."""
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Assign) and target in node.targets:
            return node.value
        if isinstance(node, ast.AnnAssign) and node.target is target:
            return node.value
    return None


# ============================================================================ #
# Kinds


def class_name(found: Found | None) -> str | None:
    """Return the real name if ``found`` is a class or an alias of one."""
    value = unalias(found).value if found else None
    if isinstance(value, ast.ClassDef):
        return value.name
    return value.__name__ if isinstance(value, type) else None


def ancestors(found: Found) -> set[str]:
    """Return the names of the class ``found`` and all its base classes."""
    names = set()
    for cls in lineage(unalias(found)):
        if isinstance(cls.value, type):
            names |= {item.__name__ for item in cls.value.__mro__}
        elif isinstance(cls.value, ast.ClassDef):
            names |= {cls.value.name, *map(last_name, cls.value.bases)}
    return names


def is_exception(found: Found | None) -> bool:
    """Check whether ``found`` is an exception class."""
    return found is not None and "BaseException" in ancestors(found)


def kind(found: Found) -> str:
    """Return the role that fits ``found``."""
    value = found.value
    if isinstance(value, Module | types.ModuleType):
        return "mod"
    if isinstance(value, ast.ClassDef | type):
        return "exc" if is_exception(found) else "class"
    if isinstance(value, FUNCTION):
        routine = not any(
            "property" in last_name(item) for item in value.decorator_list
        )
    else:
        routine = inspect.isroutine(value)
    if found.in_class:
        return "meth" if routine else "attr"
    return "func" if routine else "data"


def parameters(found: Found) -> list[str]:
    """Return the ordered parameter names; for a class, those to create it."""
    node = found.value
    if isinstance(node, FUNCTION):
        args = node.args
        every = [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs]
        return [arg.arg for arg in (*every, args.kwarg) if arg]
    if not isinstance(node, ast.ClassDef):
        return []
    for name in ("__init__", "__new__"):
        creator = member(found, name)
        if creator and isinstance(creator.value, FUNCTION):
            return parameters(creator)
    fields = [  # of a dataclass or named tuple
        item.target.id
        for cls in reversed(list(lineage(found)))
        if isinstance(cls.value, ast.ClassDef)
        for item in cls.value.body
        if isinstance(item, ast.AnnAssign)
        and isinstance(item.target, ast.Name)
        and not re.search(r"ClassVar|KW_ONLY", ast.unparse(item.annotation))
        and not (
            isinstance(item.value, ast.Call)
            and "init=False" in map(ast.unparse, item.value.keywords)
        )
    ]
    return list(dict.fromkeys(fields))
