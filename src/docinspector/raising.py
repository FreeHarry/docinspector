"""Find the exceptions that a function raises itself and lets through."""

import ast
import typing as t

from docinspector.lookup import (
    ancestors,
    assigned_value,
    class_name,
    is_exception,
    look_up,
)
from docinspector.source import FUNCTION, Function, Module, last_name

type Handler = tuple[ast.expr | None, ast.ExceptHandler | None]
type Guards = tuple[list[Handler], ...]

# ============================================================================ #
# Handlers


def body_nodes(
    node: ast.AST, guards: Guards = ()
) -> t.Iterator[tuple[ast.AST, Guards]]:
    """Yield the own nodes of a function and the handlers around each."""
    for name, value in ast.iter_fields(node):
        here = (*guards, handlers(node)) if name == "body" else guards
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, ast.AST):
                yield child, here
                if not isinstance(child, (*FUNCTION, ast.ClassDef, ast.Lambda)):
                    yield from body_nodes(child, here)


def handlers(node: ast.AST) -> list[Handler]:
    """Return what ``node`` catches in its body, and the handler if any."""
    if isinstance(node, ast.Try | ast.TryStar):
        return [(item.type, item) for item in node.handlers]
    if isinstance(node, ast.With):
        return [
            (ast.Tuple(item.context_expr.args), None)
            for item in node.items
            if isinstance(item.context_expr, ast.Call)
            and last_name(item.context_expr.func) == "suppress"
        ]
    return []


def exception_names(
    node: ast.expr | None,
    module: Module,
    scopes: t.Sequence[ast.AST] = (),
    *,
    constants: bool = True,
) -> set[str]:
    """Return the class names in the 'except' expression ``node``.

    Aliases are replaced by the real names; ``constants`` tells whether to
    look into constants, too.
    """
    if node is None:
        return {"BaseException"}
    if isinstance(node, ast.Tuple):
        return {
            name
            for item in node.elts
            for name in exception_names(
                item, module, scopes, constants=constants
            )
        }
    if isinstance(node, ast.Starred):
        return exception_names(node.value, module, scopes, constants=constants)
    if isinstance(node, ast.BinOp):  # joined tuples
        both = ast.Tuple([node.left, node.right])
        return exception_names(both, module, scopes, constants=constants)
    found = look_up(ast.unparse(node), module, scopes)
    if name := class_name(found):
        return {name}
    if constants and found and found.module:
        value = assigned_value(found.value, found.module)
        if value:  # one level only, as constants may refer to themselves
            return exception_names(value, found.module, constants=False)
    return {last_name(node)}


def escapes(
    names: set[str],
    guards: Guards,
    module: Module,
    scopes: t.Sequence[ast.AST],
) -> bool:
    """Check whether an exception passes all ``guards``.

    ``names`` are those of its class and all base classes.
    """
    for guard in guards:
        for caught, handler in guard:
            if names & exception_names(caught, module, scopes):
                # Only the first handler that fits gets the exception.
                if handler and reraises(handler, names, module, scopes):
                    break
                return False
    return True


def reraises(
    handler: ast.ExceptHandler,
    names: set[str],
    module: Module,
    scopes: t.Sequence[ast.AST],
) -> bool:
    """Check whether ``handler`` lets the caught exception out again."""
    items = list(body_nodes(handler))
    nested = {  # a bare 'raise' in there means another exception
        inner
        for item, _ in items
        if isinstance(item, ast.ExceptHandler)
        for inner in ast.walk(item)
    }
    for item, guards in items:
        if not isinstance(item, ast.Raise):
            continue
        if item.exc is None:
            again = item not in nested
        else:
            again = any(
                isinstance(exc, ast.Name) and exc.id == handler.name
                for exc in raised_classes(item.exc)
            )
        if again and escapes(names, guards, module, scopes):
            return True
    return False


# ============================================================================ #
# Raised exceptions


def raised_classes(node: ast.expr) -> t.Iterator[ast.expr]:
    """Yield what the operand ``node`` of a 'raise' can raise, uncalled."""
    if isinstance(node, ast.IfExp):
        yield from raised_classes(node.body)
        yield from raised_classes(node.orelse)
    elif isinstance(node, ast.BoolOp):
        for value in node.values:
            yield from raised_classes(value)
    elif isinstance(node, ast.Call):
        yield from raised_classes(node.func)
    elif isinstance(node, ast.Attribute) and node.attr == "with_traceback":
        yield from raised_classes(node.value)
    else:
        yield node


def raised_exceptions(
    node: Function, module: Module, scopes: t.Sequence[ast.AST]
) -> dict[str, str | None]:
    """Return the exceptions that ``node`` raises itself and lets through.

    The keys are the names in the code, the values the real class names.
    """
    raised = {}
    for item, guards in body_nodes(node):
        if not isinstance(item, ast.Raise) or item.exc is None:
            continue
        for exc in raised_classes(item.exc):
            found = look_up(ast.unparse(exc), module, scopes)
            if not is_exception(found) and isinstance(exc, ast.Attribute):
                exc = exc.value  # a class method that creates the exception
                found = look_up(ast.unparse(exc), module, scopes)
            if (
                found
                and is_exception(found)
                and escapes(ancestors(found), guards, module, scopes)
            ):
                raised[last_name(exc)] = class_name(found)
    raised.pop("NotImplementedError", None)
    return raised
