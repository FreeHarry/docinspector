"""The rules: what docstrings must look like and where one is missing."""

import ast
import builtins
import dataclasses
import re
import typing as t

from docutils import nodes

from docinspector.lookup import (
    CONSTRUCTORS,
    Found,
    class_name,
    is_exception,
    kind,
    lineage,
    look_up,
    member,
    parameters,
    unalias,
)
from docinspector.markup import CODE, Markup
from docinspector.raising import body_nodes, raised_exceptions
from docinspector.source import (
    FUNCTION,
    OWNERS,
    Documented,
    Function,
    Module,
    definitions,
)

CONSTANTS = {"True", "False", "None", "Ellipsis", "NotImplemented"}
FIELDS = ("param", "return", "raises")
NAME = re.compile(r"\*{0,2}([^\W\d]\w*)(?:\.\w+)*(?:\(\))?")
FILE = re.compile(
    r"[\w.]+\.(?:bat|cfg|cmd|conf|css|csv|db|dll|exe|html?|ico|ini|ipynb|iss|js"
    r"|json|lock|log|md|pdf|png|pot?|pyi?|rst|sh|sql|svg|toml|txt|xlsx?"
    r"|xml|ya?ml|zip)"
)
PLAIN = re.compile(r"(?<![\w.'\"])(?:True|False|None)(?![\w'\"])")
RETURN = re.compile(
    r"(?:^|[.;]\s+|\n\s*:)returns?\b"
    r"(?!\s+(?:early|immediately|to|when|without)\b)",
    re.IGNORECASE,
)
YIELD = re.compile(r"(?:^|[.;]\s+)yields?\b", re.IGNORECASE)
ITERATOR = re.compile(r"(?:\w+\.)*(?:Async)?(?:Iterator|Iterable|Generator)\b")
SECTION = re.compile(
    r"((?:Keyword )?Arg(?:ument)?s|(?:Other )?Parameters|Attributes|Methods"
    r"|Returns?|Yields?|Receives|Raises|Warns|Warnings?|Examples?|Notes?"
    r"|References|See Also|Todo)(?::\s*(?:\n|$)|\s*$)"
)

# ============================================================================ #
# Docstrings


@dataclasses.dataclass
class Docstring:
    """The docstring ``markup`` of ``node``.

    ``scopes`` are the classes and functions around it, itself included. The
    rules in ``ignored`` are not checked.
    """

    markup: Markup
    node: Documented
    module: Module
    scopes: list[ast.AST]
    ignored: t.Collection[str] = ()

    # ========== #

    @property
    def text(self) -> str:
        """The source text."""
        return self.markup.text

    def look_up(self, target: str) -> Found | None:
        """Return what ``target`` means here, if anything."""
        return look_up(target, self.module, self.scopes)

    def is_file(self, name: str) -> bool:
        """Check whether ``name`` is a file name, not a name in the code."""
        if not FILE.fullmatch(name):
            return False
        first, *rest = name.split(".")
        # Never import a file like 'setup.py' only because it is mentioned.
        if not (
            first in self.module.names or self.module.project.own_module(first)
        ):
            return True
        found = self.look_up(first)
        for part in rest:
            found = found and member(found, part)
        return not found

    def check(self) -> t.Iterator[tuple[str, str]]:
        """Yield the rule and text of each problem.

        Invalid markup hides the other problems.
        """
        if self.markup.errors and "syntax" not in self.ignored:
            yield from (("syntax", text) for text in self.markup.errors)
            return
        for rule, text in self.check_content():
            if rule not in self.ignored:
                yield rule, text

    def check_content(self) -> t.Iterator[tuple[str, str]]:
        """Yield all problems besides invalid markup."""
        yield from self.check_names()
        yield from self.check_text()
        yield from self.check_fields()
        if isinstance(self.node, FUNCTION):
            yield from self.check_raises(self.node)
            yield from self.check_function(self.node)
        elif isinstance(self.node, ast.ClassDef):
            # Constructors with an own docstring are checked on their own.
            yield from self.check_raises(
                *(
                    item
                    for item, scopes in self.module.scopes.items()
                    if isinstance(item, FUNCTION)
                    and item.name in (*CONSTRUCTORS, "__post_init__")
                    and scopes[:-1] == self.scopes
                    and not ast.get_docstring(item)
                )
            )

    def check_names(self) -> t.Iterator[tuple[str, str]]:
        """Yield the names that are outdated or wrongly marked."""
        known = {
            name
            for scope in (self.node, *self.scopes)
            if scope is self.node or isinstance(scope, FUNCTION)
            for name in parameters(Found(scope, self.module))
        }
        for node in self.markup.tree.findall(nodes.literal):
            name = NAME.fullmatch(node.astext())
            if (
                name
                and name[1] not in known
                and "code" not in node["classes"]  # the role 'code'
                and not self.is_file(name[0])
            ):
                yield (
                    "literals",
                    f"``{name[0]}`` is no parameter; "
                    "use a role for other names, :code: for other text",
                )
        for role, target in self.markup.roles:
            found = self.look_up(target)
            if not found:
                yield "roles", f":{role}:`{target}` does not exist"
            elif role not in {kind(found), kind(unalias(found))}:
                yield (
                    "roles",
                    f":{role}:`{target}` needs the role :{kind(found)}:",
                )
        for node in self.markup.tree.findall(nodes.title_reference):
            name = node.astext()
            value = getattr(builtins, name, None)
            if isinstance(value, type) and issubclass(value, BaseException):
                yield "builtins", f"`{name}` needs the role :exc:"
            elif not isinstance(value, type) and name not in CONSTANTS:
                yield "builtins", f"`{name}` is no builtin constant or type"

    def check_text(self) -> t.Iterator[tuple[str, str]]:
        """Yield the sections and the constants without markup."""
        for node in self.markup.tree.findall(nodes.TextElement):
            if isinstance(
                node, nodes.title | nodes.term | nodes.paragraph
            ) and (section := SECTION.match(node.rawsource or node.astext())):
                yield "sections", f"section '{section[1]}'; use prose or fields"
            if isinstance(node, CODE) or "role" in node:
                continue
            for text in node.children:
                if isinstance(text, nodes.Text):
                    for name in PLAIN.findall(text.astext()):
                        yield "constants", f"{name} without backticks"

    def check_fields(self) -> t.Iterator[tuple[str, str]]:
        """Yield the fields that are forbidden, incomplete or outdated.

        Fields are optional, but then they must cover all parameters in order.
        """
        names = [name for name, _, _ in self.markup.fields]
        for name, arg, text in self.markup.fields:
            label = f"':{name} {arg}:'" if arg else f"':{name}:'"
            if name in {"type", "rtype", "ytype"}:
                yield (
                    "fields",
                    f"field {label}; types belong in the annotations",
                )
            elif name not in FIELDS:
                yield (
                    "fields",
                    f"unknown field {label}; use {', '.join(FIELDS)}",
                )
            elif name == "param" and not arg:
                yield "fields", f"field {label} names no parameter"
            elif "param" not in names:
                yield "fields", f"field {label} without ':param:'; use prose"
            elif name == "raises" and not is_exception(self.look_up(arg)):
                yield "fields", f"{label} is no exception"
            elif arg and name == "return":
                yield "fields", f"field {label} takes no argument"
            if name in FIELDS and (
                text[:1].islower() or not text.endswith(".")
            ):
                yield "fields", f"text of {label} needs a capital and a period"
        order = [FIELDS.index(name) for name in names if name in FIELDS]
        if order != sorted(order):
            yield "fields", f"fields are not in the order {', '.join(FIELDS)}"
        if names.count("return") > 1:
            yield "fields", "field ':return:' is repeated"
        raises = [
            arg for name, arg, _ in self.markup.fields if name == "raises"
        ]
        yield from (
            ("fields", f"field ':raises {arg}:' is repeated")
            for arg in dict.fromkeys(raises)
            if raises.count(arg) > 1
        )
        yield from self.check_parameters()

    def check_parameters(self) -> t.Iterator[tuple[str, str]]:
        """Yield the differences between the fields and the signature."""
        documented = [
            arg
            for name, arg, _ in self.markup.fields
            if name == "param" and arg
        ]
        names = parameters(Found(self.node, self.module))
        in_class = any(isinstance(item, ast.ClassDef) for item in self.scopes)
        if in_class and names and names[0] in OWNERS:
            del names[0]
        if not documented or documented == names:
            return
        missing = [name for name in names if name not in documented]
        unknown = [name for name in documented if name not in names]
        if missing:
            yield "parameters", f"missing ':param:' for {', '.join(missing)}"
        if unknown:
            yield "parameters", f"':param:' for unknown {', '.join(unknown)}"
        if not missing and not unknown:
            yield (
                "parameters",
                "':param:' fields are repeated or not in signature order",
            )

    def check_raises(self, *functions: Function) -> t.Iterator[tuple[str, str]]:
        """Yield the exceptions of ``functions`` that are not named."""
        if "raises" in self.ignored:
            return
        targets = [
            target for role, target in self.markup.roles if role == "exc"
        ]
        targets += [
            arg for name, arg, _ in self.markup.fields if name == "raises"
        ]
        named = {target.split(".")[-1] for target in targets}
        named |= {class_name(self.look_up(item)) for item in targets}
        raised: dict[str, str | None] = {}
        for node in functions:
            scopes = self.module.scopes[node]
            raised |= raised_exceptions(node, self.module, scopes)
        for name, real_name in sorted(raised.items()):
            if not named & {name, real_name}:
                yield "raises", f"raises {name}, but :exc:`{name}` is missing"

    def check_function(self, node: Function) -> t.Iterator[tuple[str, str]]:
        """Yield the documented results of ``node`` that don't fit."""
        result = annotation(node.returns)
        yields = any(
            isinstance(item, ast.Yield | ast.YieldFrom)
            for item, _ in body_nodes(node)
        ) or ITERATOR.match(result)
        if RETURN.search(self.text) and result == "None":
            yield "returns", "documents a return value, but returns nothing"
        if YIELD.search(self.text) and not yields:
            yield "yields", "documents yielded values, but yields nothing"


def annotation(node: ast.expr | None) -> str:
    """Return the annotation ``node`` as text, without quotes around it."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.strip()
    return ast.unparse(node) if node else ""


# ============================================================================ #
# Constructors


def check_constructors(
    cls: ast.ClassDef, module: Module
) -> t.Iterator[tuple[int, str]]:
    """Yield the line and text for each docstring that ``cls`` lacks."""
    own = definitions(cls)
    if not ast.get_docstring(cls):
        for name in CONSTRUCTORS:
            node = own.get(name)
            if isinstance(node, FUNCTION) and ast.get_docstring(node):
                yield (
                    node.lineno,
                    f"{name} has a docstring, but class {cls.name} has none",
                )
    init = own.get("__init__")
    if (
        not isinstance(init, FUNCTION)
        or ast.get_docstring(init)
        or only_forwards(init)
    ):
        return
    for base in lineage(Found(cls, module)):
        if not isinstance(base.value, ast.ClassDef):
            continue
        node = definitions(base.value).get("__init__")
        if isinstance(node, FUNCTION) and ast.get_docstring(node):
            # Sphinx shows the first docstring that it finds in the bases.
            documented, names = map(parameters, (Found(node), Found(init)))
            if documented[1:] != names[1:]:  # without 'self'
                yield (
                    init.lineno,
                    "__init__ needs a docstring, as its parameters differ "
                    f"from the documented ones of {base.value.name}",
                )
            return


def only_forwards(node: Function) -> bool:
    """Check whether a method takes only a variable number of arguments."""
    args = node.args
    named = [*args.posonlyargs, *args.args][1:] + args.kwonlyargs
    return not named and bool(args.vararg or args.kwarg)


# ============================================================================ #
# Modules


def follows_comment(source: str, expr: ast.stmt) -> bool:
    """Check whether the last line before ``expr`` is a comment."""
    *before, line = source.split("\n")[: expr.lineno]
    if not line.lstrip().startswith(tuple("rRuU\"'")):
        return False  # on the same line as the signature
    previous = next(filter(str.strip, reversed(before)), "")
    return previous.lstrip().startswith("#")


def check_module(
    module: Module, ignored: t.Collection[str] = ()
) -> t.Iterator[tuple[int, str, str]]:
    """Yield the line, rule and text of each problem in ``module``.

    The rules in ``ignored`` are not checked.
    """
    documented = {module.tree: [], **module.scopes}
    for node, scopes in documented.items():
        if not isinstance(node, (ast.Module, ast.ClassDef, *FUNCTION)):
            continue
        if isinstance(node, ast.ClassDef) and "constructors" not in ignored:
            for line, problem in check_constructors(node, module):
                yield line, "constructors", problem
        text = ast.get_docstring(node)
        if not text:
            continue
        expr = node.body[0]
        markup = Markup(text, module.project.config)
        docstring = Docstring(markup, node, module, scopes, ignored)
        for rule, problem in docstring.check():
            yield expr.lineno, rule, problem
        if (
            "comments" not in ignored
            and scopes
            and follows_comment(module.source, expr)
        ):
            yield expr.lineno, "comments", "comment before the docstring"
