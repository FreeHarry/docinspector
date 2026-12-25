*****
Rules
*****

Each rule can be switched off in the `settings <settings>`. `style`
shows them in context.

.. _rule-syntax:

syntax
======

Invalid reStructuredText. It hides the other problems of the docstring.

.. code-block:: python
   :caption: Bad

   """Read *all files."""

.. code-block:: python
   :caption: Good

   """Read *all* files."""

.. _rule-literals:

literals
========

A single word in double backticks must be a parameter. If it isn't, it may be the
old name of a renamed parameter, so it is reported.

The docstring of a function or method can refer to its own parameters, that of a
class to the parameters of its constructor. Both can refer to those of enclosing
functions, too.

Write any other single word like this:

.. list-table::
   :header-rows: 1

   * - For
     - Instead of
     - Write
   * - Command or other code
     - ````git````
     - ``:code:`git```, which looks the same in Sphinx
   * - Literal value
     - ````read````
     - ``'read'`` or ``:code:`read```
   * - File name with a common extension
     - --
     - ````pyproject.toml````
   * - Other file name
     - ````data.custom````
     - ``:code:`data.custom```
   * - Function or other name in the code
     - ````load()````
     - ``:func:`load```, see `rule-roles`

Double backticks are fine for code that is more than a single word, such as
``uv run``, ``--fix`` or ``size=3``.

.. attention::

   Use ``:code:`` only for words that are no names in your code. Its text is not
   checked, so an outdated name in it goes unnoticed. The same applies to an
   outdated name that ends like a file, such as ``old.log``.

.. code-block:: python
   :caption: Bad

   def load(path):
       """Load ``file`` with ``git``, except ``data.custom``."""

.. code-block:: python
   :caption: Good

   def load(path):
       """Load ``path`` with :code:`git`, except :code:`data.custom`."""

.. _rule-roles:

roles
=====

A role whose target is missing or needs another role. The roles are ``attr``,
``class``, ``data``, ``exc``, ``func``, ``meth`` and ``mod``. In
``:func:`title <load>```, only the target ``load`` is checked.

.. code-block:: python
   :caption: Bad

   import pathlib

   def load():
       """Return a :func:`pathlib.Path`."""

.. code-block:: python
   :caption: Good

   import pathlib

   def load():
       """Return a :class:`pathlib.Path`."""

.. _rule-builtins:

builtins
========

Single backticks around something that is no builtin constant or type.
Exceptions need the role ``exc``.

.. code-block:: python
   :caption: Bad

   """Convert a `Path` to a `str`."""

.. code-block:: python
   :caption: Good

   """Convert a path to a `str`."""

.. _rule-constants:

constants
=========

``None``, ``True`` or ``False`` without backticks.

.. code-block:: python
   :caption: Bad

   """Return None without a match."""

.. code-block:: python
   :caption: Good

   """Return `None` without a match."""

.. _rule-sections:

sections
========

Sections like ``Args:`` or ``Returns:`` instead of prose or fields.

.. code-block:: python
   :caption: Bad

   def load(path):
       """Load a file.

       Args:
           path: Relative to the project.
       """

.. code-block:: python
   :caption: Good

   def load(path):
       """Load the file ``path``, relative to the project."""

.. _rule-fields:

fields
======

Fields that are unknown, repeated, incomplete or misplaced. Allowed are
the Sphinx fields ``:param x:``, ``:return:`` and ``:raises X:``, in this order.

- Without any ``:param:``, use prose instead of the other fields.
- Generators describe the yielded values with ``:return:``.
- Types belong in the annotations, so there is no ``:type:`` or ``:rtype:``.
- The text starts with a capital and ends with a period.

.. code-block:: python
   :caption: Bad

   def load(path):
       """Load a file.

       :param path: relative to the project
       """

.. code-block:: python
   :caption: Good

   def load(path):
       """Load a file.

       :param path: Relative to the project.
       """

.. _rule-parameters:

parameters
==========

``:param:`` fields that don't match the signature: all parameters or none, in
the same order.

.. code-block:: python
   :caption: Bad

   def scale(size, factor):
       """Scale a part.

       :param size: Length in millimetres.
       """

.. code-block:: python
   :caption: Good

   def scale(size, factor):
       """Scale a part.

       :param size: Length in millimetres.
       :param factor: Ratio of new to old size.
       """

.. _rule-raises:

raises
======

An exception that the function raises itself and lets through, but doesn't
name. ``NotImplementedError`` is exempt. Exceptions in variables and attributes,
as in ``raise self.error``, are not recognised.

The docstring of a class must name what its own ``__init__``, ``__new__`` and
``__post_init__`` raise, unless they have a docstring themselves.

.. code-block:: python
   :caption: Bad

   def load(path):
       """Load a file."""
       raise ValueError(path)

.. code-block:: python
   :caption: Good

   def load(path):
       """Load a file or raise :exc:`ValueError`."""
       raise ValueError(path)

.. _rule-returns:

returns
=======

A documented return value, although the annotation is ``None``.

.. code-block:: python
   :caption: Bad

   def save() -> None:
       """Return the saved file."""

.. code-block:: python
   :caption: Good

   def save() -> None:
       """Save the file."""

.. _rule-yields:

yields
======

Documented yielded values, although the function yields nothing.

.. code-block:: python
   :caption: Bad

   def lines() -> list[str]:
       """Yield the lines."""

.. code-block:: python
   :caption: Good

   def lines() -> list[str]:
       """Return the lines."""

.. _rule-comments:

comments
========

A comment between signature and docstring.

.. code-block:: python
   :caption: Bad

   def load():
       # Slow for large files.
       """Load a file."""

.. code-block:: python
   :caption: Good

   def load():
       """Load a file."""
       # Slow for large files.

.. _rule-constructors:

constructors
============

A class or constructor that lacks a docstring, although Sphinx needs it:

- ``__init__`` or ``__new__`` has a docstring, but the class has none. By
  default, Sphinx then shows only the signature.
- ``__init__`` has no docstring and other parameters than the documented
  ``__init__`` of a base class, whose text Sphinx can show instead. Only classes
  in your own code count, and an ``__init__`` that takes just ``*args`` or
  ``**kwargs`` is exempt.

See `class-docstrings` for what belongs where.

.. code-block:: python
   :caption: Bad

   class File:
       def __init__(self, path):
           """Open ``path``, relative to the project."""

.. code-block:: python
   :caption: Good

   class File:
       """A file that is open for reading."""

       def __init__(self, path):
           """Open ``path``, relative to the project."""

Unreadable files
================

Files that are no valid Python in UTF-8 are reported as ``file``. This is no
rule and can't be switched off.

Limits
======

The rule `rule-roles` reports some names as missing, although they exist:

- attributes that other packages set only at runtime
- names in packages that can't be imported on your system, for example because
  they run only on Windows

There are three ways around it:

- **Keep the link in Sphinx**: allow a role with the prefix ``py:`` and use it for
  these names only. It isn't checked, but Sphinx treats it like the short role.

  .. code-block:: toml

     [tool.docinspector]
     extra-roles = ["py:class"]

  .. code-block:: python

     """Wrap a :py:class:`winreg.HKEYType`."""

- **Do without the link**: write the name in single quotes, as in
  ``'winreg.HKEYType'``.
- **Many such names in one file**: switch the rule off there. This also hides
  names that are really outdated.

  .. code-block:: toml

     [tool.docinspector.per-file-ignores]
     "tests/**" = ["raises"]
     "src/app/registry.py" = ["roles"]
