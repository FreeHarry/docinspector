***********************
How to write docstrings
***********************

These are the rules in full. ``docinspector`` checks what can be derived from
the code; the linked `rules <rules>` name the check. Layout and wording of the
summary are left to `ruff <ruff-rules>`. The rest is up to you.

Content
=======

- Describe what callers need: purpose, effects, constraints and units.
- Leave out implementation steps, types and history.
- Name every exception that the function or constructor raises itself
  (`rule-raises`). Tests are exempt by default.
- Mention return values only if they need explaining, and only if there are
  any (`rule-returns`, `rule-yields`).

Form
====

Write reStructuredText (`rule-syntax`). The summary is one short sentence on
the first line, right after the opening quotes, and is never wrapped (ruff).
No comment stands between signature and docstring (`rule-comments`).

Prefer one line, if name, types and summary say enough:

.. code-block:: python

   def run(args: argparse.Namespace) -> None:
       """Do the actual work."""

Otherwise add a blank line and prose that explains only what isn't clear:

.. code-block:: python

   def read_version(projdir: Path) -> str:
       """Return the version from 'pyproject.toml' or the metadata.

       ``projdir`` may lack the file, as in frozen builds. Raise
       :exc:`LookupError` if neither source provides a version.
       """

.. _class-docstrings:

Classes
=======

Class and constructor have different docstrings (`rule-constructors`):

- The class docstring tells what an instance is and how to use it.
- The docstring of ``__init__`` explains parameters and exceptions. Leave it out
  if the signature says enough, or if a word in the class docstring does.

.. code-block:: python

   class Scheduler:
       """Run tasks one after the other in a thread."""

       def __init__(self, interval: float = 0.1) -> None:
           """Start the thread, which looks for tasks every ``interval`` seconds."""

By default, Sphinx leaves out the docstring of ``__init__``. This setting in
``conf.py`` shows it as an entry of its own:

.. code-block:: python

   autodoc_class_signature = "separated"

Fields
======

Fields are the `field lists of Sphinx
<https://www.sphinx-doc.org/en/master/usage/domains/python.html#info-field-lists>`_,
limited to ``:param x:``, ``:return:`` and ``:raises X:``. Sphinx has no field for
yielded values, so generators use ``:return:``, too.

Use fields only if most parameters need explaining and prose gets hard to read.
Never use sections like ``Args:`` (`rule-sections`).

.. code-block:: python

   def scale(size: float, factor: float, limit: float) -> float:
       """Return the scaled size.

       :param size: Edge length in millimetres.
       :param factor: Ratio of new to old size.
       :param limit: Largest size in millimetres.
       :return: The new size, at most ``limit``.
       :raises ValueError: If ``factor`` is negative.
       """
       if factor < 0:
           raise ValueError("negative factor")
       return min(size * factor, limit)

- Describe every parameter, in the order of the signature (`rule-parameters`).
- Then add ``:return:`` if needed, and ``:raises KeyError:``.
- Give no types; they belong in the annotations.
- Start each description with a capital and end it with a period
  (`rule-fields`).

.. _markup:

Markup
======

.. list-table::
   :header-rows: 1

   * - For
     - Write
     - Checked by
   * - Own parameter
     - ````name````
     - `rule-literals`
   * - Code that is more than a single word, or file name
     - ````uv run````, ````size=3````, ````pyproject.toml````
     - `rule-literals`
   * - Builtin constant or type
     - ```None```, ```dict```
     - `rule-builtins`, `rule-constants`
   * - Other names
     - ``:class:`units.Node```, ``:exc:``, ``:func:``, ``:meth:``, ``:attr:``,
       ``:data:``, ``:mod:``
     - `rule-roles`
   * - Command of a single word
     - ``:code:`git```
     - --
   * - Literal value
     - ``'read'``
     - --

Write names in roles as they are imported in the module, or absolute.
