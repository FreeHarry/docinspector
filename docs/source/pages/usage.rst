*****
Usage
*****

Command line
============

.. code-block:: text

   docinspector [-h] [--version] [-v] [PATH ...]

.. program:: docinspector

.. option:: PATH

   File or folder to check. Without it, the paths in `include` are checked.

.. option:: -v, --verbose

   Log debug messages, such as the settings in use.

.. option:: --version

   Show the version.

.. option:: -h, --help

   Show the help.

The project is the nearest folder upwards from the current one that has a
``pyproject.toml``. The `settings <settings>` are read from there.

Output
======

Each problem is one line on stdout with file, line, `rule <rules>` and text.
Log messages go to stderr.

.. code-block:: text

   src/app/core.py:12: [raises] raises KeyError, but :exc:`KeyError` is missing

.. list-table::
   :header-rows: 1

   * - Exit code
     - Meaning
   * - 0
     - No problems
   * - 1
     - Problems found, or an unexpected error
   * - 2
     - Wrong arguments or settings

Quality gate
============

Run it from the project root, next to the other linters:

.. code-block:: bash

   uv run ruff check
   uv run docinspector

Edit hooks can pass any single file: `exclude` applies to given paths, too.

.. code-block:: bash

   uv run docinspector src/app/core.py

.. _ruff-rules:

Recommended ruff rules
======================

``docinspector`` doesn't check the layout and wording of the summary. These
`rules of ruff <https://docs.astral.sh/ruff/rules/#pydocstyle-d>`_ do, and fit
the `docstring style <style>`:

.. code-block:: toml

   [tool.ruff.lint]
   extend-select = [
       "D200",  # one line if it fits
       "D202",  # no blank line after the docstring of a function
       "D205",  # blank line after the summary
       "D209",  # closing quotes of multi-line docstrings on their own line
       "D212",  # summary right after the opening quotes
       "D300",  # triple double quotes
       "D301",  # raw string if there are backslashes
       "D400",  # summary ends with a period
       "D401",  # summary in the imperative mood
       "D402",  # no signature in the summary
       "D403",  # summary starts with a capital
       "D404",  # summary doesn't start with "This"
       "D419",  # no empty docstrings
   ]

- Add ``D1`` to require docstrings; ``docinspector`` checks only existing ones,
  apart from `rule-constructors`. ``D107`` requires one in every ``__init__``, so
  ignore it if you want them only where they explain something.
- Leave out ``DOC``: it expects sections, which `rule-sections` forbids.
- Run ``ruff format``, too: it fixes indentation and surrounding whitespace.

.. _style-rules:

Style rules for authors
=======================

``docinspector`` can't judge whether a text is useful or too long. Put these
rules into the style guide of your project, or into the instructions of an AI
coding agent:

.. literalinclude:: ../../../dev/STYLE.md
   :language: markdown
   :start-at: ## Docstrings
   :end-before: ## Comments
