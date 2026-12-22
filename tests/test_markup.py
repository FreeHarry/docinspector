"""Markup, roles and fields of a docstring."""

from pathlib import Path

import pytest

from tests.factory import in_function, in_method, problems

# ============================================================================ #
# Markup


@pytest.mark.parametrize(
    "text",
    [
        "Use ``a``, ``*args``, ``**kwargs`` and ``a.name``.",
        "Run ``uv run x`` with ``--fix`` in ``bin/``.",
        "Run :code:`git` and :code:`x.y()`.",
        "Read ``pyproject.toml``, ``conf.py``, ``setup.iss``, ``a.tar.zip``.",
        "Return `True`, `None` or a `dict`.",
        "Mention 'None' and 'go' as text.",
        ":class:`Child`, :class:`Base` and :class:`~u.Node`.",
        ":class:`sample.core.units.Node`.",
        ":class:`pathlib.Path` and :class:`collections.OrderedDict`.",
        ":exc:`KeyError` and :exc:`Error`.",
        ":func:`helper`, :func:`os.path.join` and :func:`len`.",
        ":meth:`go`, :meth:`run`, :meth:`Child.run`, :meth:`u.Node.get_dt`.",
        ":attr:`kept`, :attr:`size`, :data:`LIMIT`, :data:`conf.JOKER`.",
        ":mod:`conf`, :mod:`os.path` and :mod:`sample.core`.",
        ":attr:`area` and :meth:`str.join`.",
        ":func:`the helper <helper>` and :meth:`~.join <str.join>`.",
        ":data:`None` and :meth:`__repr__`.",
        ":func:`wsgiref.validate.validator`.",
        "S.\n\n    Use :class:`collections.\n    OrderedDict`.\n    ",
        "S.\n\n    Example::\n\n        x = None\n    ",
        "S.\n\n    Note: It is an example.\n    ",
    ],
)
def test_valid_markup(tmp_path: Path, text: str) -> None:
    assert in_method(tmp_path, text) == []


@pytest.mark.parametrize("code", ["", "def boom(): ...\n"])
def test_mentioned_files_are_not_imported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str
) -> None:
    folder = tmp_path / "foreign"
    folder.mkdir()
    (folder / "boom.py").write_text("raise SystemExit\n", encoding="utf-8")
    monkeypatch.syspath_prepend(folder)
    source = f'"""Run ``boom.py``."""\n{code}'
    assert problems(tmp_path / "project", source) == []


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("Use ``b``.", "``b`` is no parameter"),
        ("Use ``kept``.", "``kept`` is no parameter"),
        ("Use ``helper()``.", "``helper()`` is no parameter"),
        ("Use ``conf.JOKER``.", "``conf.JOKER`` is no parameter"),
        ("Use ``conf.log``.", "``conf.log`` is no parameter"),
        ("Use ``sample.conf``.", "``sample.conf`` is no parameter"),
        ("Use ``toml``.", "``toml`` is no parameter"),
        ("Return None.", "None without backticks"),
        ("Return `a`.", "`a` is no builtin"),
        ("Raise `KeyError`.", "needs the role :exc:"),
        (":class:`Gone`.", ":class:`Gone` does not exist"),
        (":class:`u.Gone`.", "does not exist"),
        (":meth:`gone`.", "does not exist"),
        (":func:`os.path.gone`.", "does not exist"),
        (":mod:`sample.gone`.", "does not exist"),
        (":mod:`sample.conf.`.", "does not exist"),
        (":mod:`sample/conf`.", "does not exist"),
        (":class:`helper`.", "needs the role :func:"),
        (":func:`Base`.", "needs the role :class:"),
        (":exc:`Base`.", "needs the role :class:"),
        (":mod:`LIMIT`.", "needs the role :data:"),
        (":class:`Error`.", "needs the role :exc:"),
        (":class:`KeyError`.", "needs the role :exc:"),
        (":func:`go`.", "needs the role :meth:"),
        (":func:`str.join`.", "needs the role :meth:"),
        (":meth:`helper`.", "needs the role :func:"),
        (":attr:`helper`.", "needs the role :func:"),
        (":attr:`LIMIT`.", "needs the role :data:"),
        (":data:`size`.", "needs the role :attr:"),
        (":meth:`area`.", "needs the role :attr:"),
        (":func:`os.path:join`.", "does not exist"),
        (":func:`helper <gone>`.", ":func:`gone` does not exist"),
        (":klass:`Base`.", 'Unknown interpreted text role "klass"'),
        ("Use `len`.", "`len` is no builtin"),
        ("Use `exit`.", "`exit` is no builtin"),
        ("Use ``a`.", "Inline literal start-string without end-string"),
        ("See gone_ here.", 'Unknown target name: "gone"'),
        ("S.\n\n    - It\n        is.\n    x\n    ", "without a blank line"),
        ("S.\n\n    :return: A.\n    ", "':return:' without ':param:'"),
        ("S.\n\n    :raises KeyError: A.\n    ", "without ':param:'"),
    ],
)
def test_invalid_markup(tmp_path: Path, text: str, problem: str) -> None:
    assert [problem in found for found in in_method(tmp_path, text)] == [True]


def test_roles_of_a_text_are_unknown_in_others(tmp_path: Path) -> None:
    text = "S.\n\n    .. role:: red\n\n    :red:`x`\n    "
    assert in_method(tmp_path, text) == []
    assert len(in_method(tmp_path, "S :red:`x`.")) == 1


# ============================================================================ #
# Fields

FIELDS = ":param a: A.", ":param args: B.", ":param kwargs: C."


@pytest.mark.parametrize(
    "fields",
    [
        FIELDS,
        (":param a: ``a`` it is.", *FIELDS[1:]),
        (
            *FIELDS,
            ":return: It.",
            ":raises KeyError: If.",
            ":raises Error: If.",
        ),
    ],
)
def test_complete_fields(tmp_path: Path, fields: tuple[str, ...]) -> None:
    assert in_method(tmp_path, "\n".join(["S.", "", *fields, ""])) == []


@pytest.mark.parametrize(
    ("fields", "problem"),
    [
        (FIELDS[:1], "missing ':param:' for args, kwargs"),
        ((*FIELDS, ":param b: B."), "':param:' for unknown b"),
        ((*FIELDS, ":param self: B."), "':param:' for unknown self"),
        ((*FIELDS, FIELDS[0]), "repeated or not in signature order"),
        (FIELDS[::-1], "repeated or not in signature order"),
        ((*FIELDS, ":type a: int"), "field ':type a:'; types belong"),
        ((*FIELDS, ":rtype: int"), "field ':rtype:'; types belong"),
        ((*FIELDS, ":raises Gone: If."), "':raises Gone:' is no exception"),
        ((*FIELDS, ":raises Base: If."), "':raises Base:' is no exception"),
        ((*FIELDS, ":returns: It."), "unknown field ':returns:'"),
        ((*FIELDS, ":yield: It."), "unknown field ':yield:'"),
        ((*FIELDS, ":raise KeyError: If."), "unknown field ':raise KeyError:'"),
        ((*FIELDS, ":arg b: It."), "unknown field ':arg b:'"),
        ((*FIELDS, ":return x: It."), "takes no argument"),
        ((*FIELDS, ":return: It.", ":return: It."), "is repeated"),
        (
            (*FIELDS, ":raises KeyError: If.", ":raises KeyError: Or."),
            "field ':raises KeyError:' is repeated",
        ),
        ((":return: It.", *FIELDS), "not in the order"),
        (
            (*FIELDS, ":raises KeyError: If.", ":return: It."),
            "not in the order",
        ),
        ((*FIELDS, ":return: the thing."), "needs a capital and a period"),
        ((*FIELDS, ":return: The thing"), "needs a capital and a period"),
        ((*FIELDS, ":return:"), "needs a capital and a period"),
        ((*FIELDS, ":param: It."), "':param:' names no parameter"),
        (("Args:", "    a: It."), "section 'Args'"),
        (("Args:", "", "    a: It."), "section 'Args'"),
        (("Examples:", "- It."), "section 'Examples'"),
        (("Parameters", "----------", "It."), "section 'Parameters'"),
    ],
)
def test_wrong_fields(
    tmp_path: Path, fields: tuple[str, ...], problem: str
) -> None:
    found = in_method(tmp_path, "\n".join(["S.", "", *fields, ""]))
    assert [problem in text for text in found] == [True]


def test_self_of_a_function_is_a_parameter(tmp_path: Path) -> None:
    source = 'def f(self, a):\n    """S.\n\n    :param a: A.\n    """\n'
    assert problems(tmp_path, source) == ["missing ':param:' for self"]


def test_class_fields_use_init(tmp_path: Path) -> None:
    source = 'class A:\n    """S.\n\n    :param a: A.\n    """\n'
    source += "    def __init__(self, a, b): ...\n"
    assert problems(tmp_path, source) == ["missing ':param:' for b"]


def test_fields_count_for_exceptions_and_results(tmp_path: Path) -> None:
    fields = ":param a: A.", ":return: B.", ":raises KeyError: C."
    text = "\n".join(["S.", "", *fields, ""])
    body = "def f(a) -> int:\n    raise KeyError"
    assert in_function(tmp_path, text, body) == []
    body = body.replace("int", "None")
    assert in_function(tmp_path, text, body) == [
        "documents a return value, but returns nothing"
    ]
