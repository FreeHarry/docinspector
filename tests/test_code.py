"""Exceptions, results, constructors and comments compared with the code."""

from pathlib import Path

import pytest

from tests.factory import check, in_function, problems

# ============================================================================ #
# Exceptions and results


@pytest.mark.parametrize(
    "body",
    [
        "def f():\n    raise KeyError",
        "def f():\n    raise KeyError('x') from None",
        "def f():\n    try:\n        pass\n    except KeyError:\n"
        "        raise KeyError",
        "def f():\n    try:\n        raise KeyError\n"
        "    except ValueError:\n        pass",
        "def f():\n    try:\n        raise KeyError\n"
        "    except KeyError:\n        raise",
        "def f():\n    try:\n        raise KeyError\n"
        "    except KeyError as err:\n        raise err\n"
        "    except LookupError:\n        pass",
        "def f(a):\n    raise KeyError if a else a",
        "def f(a):\n    raise a if a else KeyError('x')",
        "def f(a):\n    raise KeyError('x').with_traceback(a)",
        "def f(a):\n    raise a or KeyError",
        "def f(a):\n    raise KeyError.create(a)",
        "def f(a):\n    raise builtins.KeyError",
        "def f(a):\n    with a, a.open(KeyError):\n        raise KeyError",
        "def f():\n    try:\n        raise KeyError\n"
        "    except Gone:\n        pass",
        "def f():\n    try:\n        raise OSError\n"
        "    except OSError:\n        raise KeyError",
    ],
)
def test_raised_exception_must_be_named(tmp_path: Path, body: str) -> None:
    assert in_function(tmp_path, "Do it.", body) == [
        "raises KeyError, but :exc:`KeyError` is missing"
    ]
    assert in_function(tmp_path, "Raise :exc:`KeyError`.", body) == []


@pytest.mark.parametrize(
    "body",
    [
        "def f():\n    raise NotImplementedError",
        "def f(err):\n    raise err",
        "def f(a):\n    try:\n        raise KeyError\n"
        "    except KeyError as err:\n        raise a from err",
        "def f():\n    try:\n        raise KeyError\n"
        "    except (OSError, LookupError):\n        pass",
        "def f():\n    try:\n        raise KeyError\n    except:\n        pass",
        "def f():\n    with contextlib.suppress(KeyError):\n"
        "        raise KeyError",
        "def f():\n    def g():\n        raise KeyError",
        "def f():\n    try:\n        raise FileNotFoundError\n"
        "    except IOError:\n        pass",
        "def f():\n    try:\n        raise KeyError\n    except KeyError:\n"
        "        try:\n            pass\n"
        "        except OSError:\n            raise",
        "def f():\n    try:\n        raise KeyError\n    except KeyError:\n"
        "        try:\n            raise\n"
        "        except LookupError:\n            pass",
    ],
)
def test_exceptions_that_need_no_name(tmp_path: Path, body: str) -> None:
    assert in_function(tmp_path, "Do it.", body) == []


def test_own_exception_caught_by_its_base(tmp_path: Path) -> None:
    source = (
        "class E(ValueError): ...\n\n\ndef f():\n"
        '    """S."""\n    try:\n        raise E\n    except ValueError:\n'
        "        raise E\n"
    )
    assert problems(tmp_path, source) == ["raises E, but :exc:`E` is missing"]
    source = source.replace("        raise E\n", "        pass\n", 2)
    assert problems(tmp_path, source) == []


@pytest.mark.parametrize(
    ("head", "caught", "count"),
    [
        ("from builtins import LookupError as L", "L", 0),
        ("E = (OSError, LookupError)", "E", 0),
        ("E: tuple = (OSError, LookupError)", "E", 0),
        ("E = (OSError, ValueError)", "E", 1),
        ("E = (E, OSError)", "E", 1),
        ("E = (LookupError,)", "(*E, OSError)", 0),
        ("E = (LookupError,)", "E + (OSError,)", 0),
        ("E = (OSError,)", "(*E, ValueError)", 1),
    ],
)
def test_renamed_exceptions_are_caught(
    tmp_path: Path, head: str, caught: str, count: int
) -> None:
    source = (
        f'{head}\n\n\ndef f():\n    """S."""\n    try:\n'
        f"        raise KeyError\n    except {caught}:\n        pass\n"
    )
    assert len(problems(tmp_path, source)) == count


def test_starred_exceptions_are_suppressed(tmp_path: Path) -> None:
    source = (
        'E = (KeyError,)\n\n\ndef f():\n    """S."""\n'
        "    with suppress(*E):\n        raise KeyError\n"
    )
    assert problems(tmp_path, source) == []


@pytest.mark.parametrize(
    ("text", "body", "count"),
    [
        ("Raise :exc:`OSError`.", "raise IOError", 0),
        ("Raise :exc:`E`.", "raise E", 0),
        ("Raise :exc:`KeyError`.", "raise E", 0),
        ("Do it.", "raise E", 1),
    ],
)
def test_renamed_exceptions_are_raised(
    tmp_path: Path, text: str, body: str, count: int
) -> None:
    source = f'E = KeyError\n\n\ndef f():\n    """{text}"""\n    {body}\n'
    assert len(problems(tmp_path, source)) == count


@pytest.mark.parametrize("name", ["E", "F"])
def test_own_exception_with_alias(tmp_path: Path, name: str) -> None:
    source = (
        "x = 1\ny: int = 1\n\n\nclass E(Exception): ...\n\n\nF = E\n\n\n"
        f'def f():\n    """Raise :exc:`{name}`."""\n    raise F\n'
    )
    assert problems(tmp_path, source) == []


def test_own_exception_is_caught_by_its_alias(tmp_path: Path) -> None:
    source = (
        "class E(Exception): ...\n\n\nF = E\n\n\ndef f():\n"
        '    """S."""\n    try:\n        raise E\n    except F:\n        pass\n'
    )
    assert problems(tmp_path, source) == []


def test_only_the_role_exc_names_an_exception(tmp_path: Path) -> None:
    body = "def f():\n    raise KeyError"
    found = in_function(tmp_path, "Raise :class:`KeyError`.", body)
    assert "raises KeyError, but :exc:`KeyError` is missing" in found


def test_aliases_of_aliases_are_followed(tmp_path: Path) -> None:
    source = 'A = KeyError\nB = A\n\n\ndef f():\n    """S."""\n    raise B\n'
    assert problems(tmp_path, source) == ["raises B, but :exc:`B` is missing"]
    source = source.replace("KeyError", "B")
    assert problems(tmp_path, source) == []


def test_local_exception_must_be_named(tmp_path: Path) -> None:
    body = "def f():\n    class E(Exception): ...\n    raise E"
    assert len(in_function(tmp_path, "Do it.", body)) == 1


def test_unknown_base_does_not_hide_the_others(tmp_path: Path) -> None:
    source = (
        "class A(KeyError): ...\n\n\nclass E(Gone, A): ...\n\n\ndef f():\n"
        '    """S."""\n    try:\n        raise E\n    except A:\n        pass\n'
    )
    assert problems(tmp_path, source) == []


@pytest.mark.parametrize(
    ("text", "body", "count"),
    [
        ("Return it.", "def f() -> None:\n    pass", 1),
        ("Do it. Returns it.", "def f() -> None:\n    pass", 1),
        ("Do it; return it.", "def f() -> None:\n    pass", 1),
        ("Return it.", "def f() -> int:\n    return 1", 0),
        ("Return it.", "def f():\n    return 1", 0),
        ("Handle the return key.", "def f() -> None:\n    pass", 0),
        ("Do it. Return early if done.", "def f() -> None:\n    pass", 0),
        ("Yield it.", "def f() -> t.Iterator[int]: # x\n    ...", 0),
        ("Yield it.", "def f() -> list[Iterator]: # x\n    ...", 1),
        ("Yield it.", "def f() -> 'Iterator[int]':\n    ...", 0),
        ("Return it.", "def f() -> 'None':\n    pass", 1),
        ("Yield it.", "def f():\n    return 1", 1),
        ("Yield it.", "def f():\n    yield 1", 0),
        ("Yield it.", "def f():\n    def g():\n        yield 1", 1),
    ],
)
def test_results(tmp_path: Path, text: str, body: str, count: int) -> None:
    assert len(in_function(tmp_path, text, body)) == count


# ============================================================================ #
# Constructors


BASE = (
    'class A:\n    """S."""\n    def __init__(self, a):\n        """S."""\n\n\n'
)


@pytest.mark.parametrize("name", ["__init__", "__new__"])
@pytest.mark.parametrize(
    "source",
    [
        'class A:\n    def NAME(self):\n        """S."""\n',
        "def f():\n    class A:\n        def NAME(self):\n"
        '            """S."""\n',
        "class A:\n    if True:\n        def NAME(self):\n"
        '            """S."""\n',
    ],
)
def test_documented_constructor_needs_class_docstring(
    tmp_path: Path, source: str, name: str
) -> None:
    text = f"{name} has a docstring, but class A has none"
    assert problems(tmp_path, source.replace("NAME", name)) == [text]


@pytest.mark.parametrize(
    "source",
    [
        BASE,
        'def __init__():\n    """S."""\n',
        "class A:\n    def f(self):\n        def __init__():\n"
        '            """S."""\n',
        'class A:\n    def __post_init__(self):\n        """S."""\n',
        'class A:\n    def f(self):\n        """S."""\n',
        'class A:\n    """S."""\n    def __init__(self): ...\n',
    ],
)
def test_classes_with_all_needed_docstrings(
    tmp_path: Path, source: str
) -> None:
    assert problems(tmp_path, source) == []


@pytest.mark.parametrize(
    "source",
    [
        "class B(A):\n    def __init__(self): ...\n",
        "class B(A):\n    def __init__(self, a, b): ...\n",
        "class B(A):\n    def __init__(self, *args, b=0): ...\n",
        "class C(A):\n    def __init__(self, *args): ...\n\n\n"
        "class B(C):\n    def __init__(self, b): ...\n",
    ],
)
def test_other_parameters_than_documented_base(
    tmp_path: Path, source: str
) -> None:
    assert problems(tmp_path, BASE + source) == [
        "__init__ needs a docstring, as its parameters differ "
        "from the documented ones of A"
    ]


@pytest.mark.parametrize(
    "source",
    [
        "class B(A): ...\n",
        "class B(A):\n    def __init__(self, a=1): ...\n",
        "class B(A):\n    def __init__(this, a): ...\n",
        "class B(A):\n    def __init__(self, *args, **kwargs): ...\n",
        'class B(A):\n    """S."""\n    def __init__(self, b):\n'
        '        """S."""\n',
        "class B(A):\n    @overload\n    def __init__(self, b): ...\n"
        "    def __init__(self, a): ...\n",
        "class C:\n    def __init__(self, a): ...\n\n\n"
        "class B(C):\n    def __init__(self, b): ...\n",
        "import logging\n\n\nclass B(logging.FileHandler):\n"
        "    def __init__(self, b): ...\n",
    ],
)
def test_constructors_that_need_no_docstring(
    tmp_path: Path, source: str
) -> None:
    assert problems(tmp_path, BASE + source) == []


@pytest.mark.parametrize("name", ["__init__", "__new__", "__post_init__"])
def test_class_names_exceptions_of_constructor(
    tmp_path: Path, name: str
) -> None:
    source = (
        f'class A:\n    """TEXT"""\n    def {name}(self):\n'
        "        raise KeyError\n"
    )
    assert problems(tmp_path, source.replace("TEXT", "S.")) == [
        "raises KeyError, but :exc:`KeyError` is missing"
    ]
    named = source.replace("TEXT", "Raise :exc:`KeyError`.")
    assert problems(tmp_path, named) == []


def test_class_names_exceptions_of_conditional_constructor(
    tmp_path: Path,
) -> None:
    source = (
        'class A:\n    """S."""\n    if True:\n'
        "        def __init__(self):\n            raise KeyError\n"
    )
    assert problems(tmp_path, source) == [
        "raises KeyError, but :exc:`KeyError` is missing"
    ]


def test_class_need_not_name_exceptions_of_inner_class(tmp_path: Path) -> None:
    source = (
        'class A:\n    """S."""\n    class B:\n'
        "        def __init__(self):\n            raise KeyError\n"
    )
    assert problems(tmp_path, source) == []


def test_exception_of_two_constructors_is_reported_once(
    tmp_path: Path,
) -> None:
    source = (
        'class A:\n    """S."""\n'
        "    def __new__(cls):\n        raise KeyError\n"
        "    def __init__(self):\n        raise KeyError\n"
    )
    assert len(problems(tmp_path, source)) == 1


def test_documented_constructor_is_checked_on_its_own(tmp_path: Path) -> None:
    source = (
        'class A:\n    """S."""\n    def __init__(self):\n'
        '        """S."""\n        raise KeyError\n'
    )
    found = [(item.line, item.rule) for item in check(tmp_path, source)]
    assert found == [(4, "raises")]


@pytest.mark.parametrize(
    "source",
    [
        'class A:\n    """S."""\n    def __init__(self):\n        try:\n'
        "            raise KeyError\n        except KeyError:\n"
        "            pass\n",
        "class A:\n    def __init__(self):\n        raise KeyError\n\n\n"
        'class B(A):\n    """S."""\n',
        'class A:\n    """S."""\n    def f(self):\n        raise KeyError\n',
    ],
)
def test_exceptions_that_a_class_need_not_name(
    tmp_path: Path, source: str
) -> None:
    assert problems(tmp_path, source) == []


# ============================================================================ #
# Comments


@pytest.mark.parametrize("head", ["class A:", "def f():", "async def f():"])
@pytest.mark.parametrize("comment", ["# C.", "# C.\n", "# C.\n\n    # D."])
def test_comment_before_docstring(
    tmp_path: Path, head: str, comment: str
) -> None:
    source = f'{head}\n    {comment}\n    """S."""\n'
    assert problems(tmp_path, source) == ["comment before the docstring"]


@pytest.mark.parametrize(
    "source",
    [
        '#!/usr/bin/env python\n"""S."""\n',
        'def f():  # noqa: X\n    """S."""\n',
        'def f():\n    """S."""\n    # C.\n',
        '# C.\ndef f(): """S."""\n',
        'def f(\n    # C.\n    a,\n):\n    """S."""\n',
        "def f(a):\n    # C.\n    raise KeyError\n",
    ],
)
def test_sources_without_problems(tmp_path: Path, source: str) -> None:
    assert problems(tmp_path, source) == []
