"""Names that a docstring can refer to."""

from pathlib import Path

import pytest

from docstrict.lookup import look_up
from tests.factory import make_project, problems


@pytest.mark.parametrize(("name", "count"), [("a", 0), ("b", 1)])
def test_class_uses_parameters_of_init(
    tmp_path: Path, name: str, count: int
) -> None:
    source = (
        f'class A:\n    """``{name}``."""\n    def __init__(self, a): ...\n'
    )
    assert len(problems(tmp_path, source)) == count


def test_dataclass_fields_are_parameters(tmp_path: Path) -> None:
    source = 'class A(NamedTuple):\n    """``a`` and ``b``."""\n    a: int\n'
    assert problems(tmp_path, source) == [
        "``b`` is no parameter; "
        "use a role for other names, :code: for other text"
    ]


def test_class_variables_are_no_parameters(tmp_path: Path) -> None:
    source = 'class A:\n    """S.\n\n    :param a: A.\n    """\n'
    source += "    a: int\n    B: ClassVar[int] = 1\n"
    assert problems(tmp_path, source) == []


def test_fields_outside_of_init_are_no_parameters(tmp_path: Path) -> None:
    source = 'class A:\n    """S.\n\n    :param a: A.\n    """\n'
    source += "    a: int\n    _: KW_ONLY\n    b: int = field(init=False)\n"
    assert problems(tmp_path, source) == []


def test_parameters_of_new_are_known(tmp_path: Path) -> None:
    source = 'class A:\n    """``a`` and ``b``."""\n'
    source += "    def __new__(cls, a): ...\n"
    assert problems(tmp_path, source) == [
        "``b`` is no parameter; "
        "use a role for other names, :code: for other text"
    ]


def test_attributes_of_nested_classes_are_separate(tmp_path: Path) -> None:
    source = (
        'class A:\n    """:attr:`a`, :attr:`b` and :attr:`c`."""\n'
        "    def f(self):\n        self.a = 1\n"
        "        class C:\n            def f(self):\n"
        "                self.c = 1\n"
        "    class B:\n        def f(self):\n            self.b = 1\n"
    )
    assert problems(tmp_path, source) == [
        ":attr:`b` does not exist",
        ":attr:`c` does not exist",
    ]


def test_inherited_parameters_are_known(tmp_path: Path) -> None:
    source = "class A:\n    def __init__(self, a): ...\n\n\n"
    source += 'class B(A):\n    """``a`` and ``b``."""\n'
    assert problems(tmp_path, source) == [
        "``b`` is no parameter; "
        "use a role for other names, :code: for other text"
    ]


def test_parameters_of_outer_function_are_known(tmp_path: Path) -> None:
    source = 'def f(a):\n    def g():\n        """``a`` and ``b``."""\n'
    assert problems(tmp_path, source) == [
        "``b`` is no parameter; "
        "use a role for other names, :code: for other text"
    ]


def test_class_named_like_its_imported_base(tmp_path: Path) -> None:
    source = "from sample.core.units import Node\n\n\nclass Node(Node):\n"
    source += '    """:meth:`get_dt` and :meth:`gone`."""\n'
    assert problems(tmp_path, source) == [":meth:`gone` does not exist"]


def test_relative_import_is_followed(tmp_path: Path) -> None:
    module = make_project(tmp_path).own_module("sample.core.units")
    assert module is not None
    found = look_up("conf.JOKER", module)
    assert found is not None
    assert found.module is not None
    assert found.module.name == "sample.conf"


@pytest.mark.parametrize(
    "source",
    [
        # An attribute named like a module
        "from sample.core import units\n\n\nclass A:\n"
        '    """Use :class:`units.Node`."""\n    units = 1\n',
        # A fallback for an optional import
        '"""Use :class:`Path`."""\ntry:\n    from pathlib import Path\n'
        "except ImportError:\n    Path = None\n",
        '"""Use :func:`join`."""\nfrom os.path import *\n',
        '"""Use :class:`typing.Iterator` or :data:`typing.Iterator`."""\n',
        '"""Use :exc:`E` or :data:`E`."""\nE = KeyError\n',
        'def f():\n    """Use :class:`C`."""\n    class C: ...\n',
        "class A:\n    class B:\n        x = 1\n    class C(B):\n"
        '        """Use :attr:`x`."""\n',
        'class A:\n    """Use :attr:`n`."""\n    @classmethod\n'
        "    def f(cls):\n        cls.n = 1\n",
        "class M(type):\n    def __new__(mcs, a):\n"
        '        """S.\n\n        :param a: A.\n        """\n',
        'class A:\n    """``a`` and ``b``."""\n'
        "    @overload\n    def __init__(self, a): ...\n"
        "    def __init__(self, a, b=0): ...\n",
    ],
)
def test_names_that_are_found(tmp_path: Path, source: str) -> None:
    assert problems(tmp_path, source) == []


@pytest.mark.parametrize(
    "source",
    [
        '"""Use :data:`x`."""\ny = [x for x in ()]\n',
        '"""Use :data:`_x`."""\nfrom os.path import *\n',
        'def f():\n    """Use :data:`x`."""\n    x = 1\n',
    ],
)
def test_names_that_are_not_found(tmp_path: Path, source: str) -> None:
    found = problems(tmp_path, source)
    assert ["does not exist" in text for text in found] == [True]


def test_circular_inheritance_is_no_crash(tmp_path: Path) -> None:
    source = '"""Use :class:`A` and :meth:`A.x`."""\n'
    source += "class A(B): ...\nclass B(A): ...\n"
    assert problems(tmp_path, source) == [":meth:`A.x` does not exist"]


def test_circular_import_does_not_exist(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    init = tmp_path / "pkg" / "__init__.py"
    init.write_text("from . import gone\n", encoding="utf-8")
    found = problems(tmp_path, '"""Use :mod:`pkg.gone`."""\n')
    assert found == [":mod:`pkg.gone` does not exist"]
