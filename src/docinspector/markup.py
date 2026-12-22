"""Parse the reStructuredText of a docstring with docutils."""

import contextlib
import functools
import re
import typing as t

from docutils import nodes, utils
from docutils.core import publish_doctree
from docutils.parsers.rst import Directive, directives, roles
from docutils.statemachine import StringList

from docinspector.config import ROLES, Config

TITLED = re.compile(r".+<([^<>]+)>", re.DOTALL)  # 'title <target>'
REPORT_LEVEL = 2  # warnings and errors
DOCUTILS = {
    "_disable_config": True,
    "docinfo_xform": False,
    "doctitle_xform": False,
    "file_insertion_enabled": False,
    "halt_level": 5,
    "raw_enabled": False,
    "report_level": REPORT_LEVEL,
    "warning_stream": False,
}


# ============================================================================ #
# Roles and directives


class Unchecked(nodes.inline):
    """The text of an extra role."""


CODE = (
    nodes.literal,
    nodes.title_reference,
    nodes.FixedTextElement,
    Unchecked,
)


def make_role(
    name: str, rawtext: str, text: str, *_: object, **__: object
) -> tuple[list[nodes.Node], list[nodes.Node]]:
    """Return the node for a role, as docutils expects it."""
    text = utils.unescape(text)
    if titled := TITLED.fullmatch(text):
        text = titled[1]
    target = "".join(text.split()).removeprefix("~")
    return [nodes.inline(rawtext, target, role=name)], []


def make_extra_role(
    _name: str, rawtext: str, text: str, *_: object, **__: object
) -> tuple[list[nodes.Node], list[nodes.Node]]:
    """Return the node for an extra role, as docutils expects it."""
    return [Unchecked(rawtext, utils.unescape(text))], []


for _role in ROLES:
    roles.register_local_role(_role, make_role)


class AnyOptions(dict[str, t.Callable[[str], str]]):
    """Option converters that accept every option."""

    def __missing__(self, key: str) -> t.Callable[[str], str]:
        return directives.unchanged


class ExtraDirective(Directive):
    """A directive that only docutils doesn't know; its content is kept."""

    optional_arguments = 1
    final_argument_whitespace = True
    has_content = True
    # docutils skips the options if this is empty
    option_spec = AnyOptions({"class": directives.unchanged})

    # ========== #

    def run(self) -> list[nodes.Node]:
        """Return the parsed content without the argument.

        Lines right below the argument belong to the content, as in
        'versionadded'.
        """
        node = nodes.container()
        below = "".join(self.arguments).split("\n")[1:]
        lines = StringList(below, self.state.document.current_source)
        self.state.nested_parse(lines, self.lineno, node)
        self.state.nested_parse(self.content, self.content_offset, node)
        return [node]


@contextlib.contextmanager
def extras(config: Config) -> t.Generator[None]:
    """Make docutils accept the extra roles and directives for a while."""
    # docutils offers no way to unregister them, or roles that a text defines.
    registries = roles._roles, directives._directives
    saved = [registry.copy() for registry in registries]
    for name in config.extra_roles:
        roles.register_local_role(name.lower(), make_extra_role)
    for name in config.extra_directives:
        directives.register_directive(name.lower(), ExtraDirective)
    try:
        yield
    finally:
        for registry, before in zip(registries, saved, strict=True):
            registry.clear()
            registry.update(before)


# ============================================================================ #
# Docstrings


class Markup:
    """The parsed docstring ``text``."""

    def __init__(self, text: str, config: Config) -> None:
        self.text = text
        with extras(config):
            self.tree: nodes.document = publish_doctree(
                text, settings_overrides=DOCUTILS
            )

    # ========== #

    @functools.cached_property
    def errors(self) -> list[str]:
        """The errors in the reStructuredText."""
        found = (
            *self.tree.findall(nodes.system_message),
            *self.tree.transform_messages,
        )
        return [
            f"{' '.join(item[0].astext().split())}"
            f" (docstring line {item.get('line', 1)})"
            for item in found
            if item["level"] >= REPORT_LEVEL
        ]

    @functools.cached_property
    def fields(self) -> list[tuple[str, str, str]]:
        """The name, argument and source text of each field."""
        found = []
        for field in self.tree.findall(nodes.field):
            name, _, arg = field[0].astext().partition(" ")
            found.append((name, arg.strip(), field[1].rawsource.strip()))
        return found

    @functools.cached_property
    def roles(self) -> list[tuple[str, str]]:
        """The name and target of each role."""
        return [
            (node["role"], node.astext())
            for node in self.tree.findall(nodes.inline)
            if "role" in node
        ]
