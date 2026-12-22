************
docinspector
************

``docinspector`` checks that Python docstrings match the code and strict markup
rules. It is made for prose docstrings in reStructuredText with the roles and
fields of Sphinx.

.. code-block:: text

   src/app/core.py:12: [raises] raises KeyError, but :exc:`KeyError` is missing

- Finds outdated names, parameters, exceptions and return values.
- Checks the markup with docutils, and that each role fits its target.
- Adaptable per project in ``pyproject.toml``.
- Runs on Windows, Linux and macOS.

.. important::

   ``docinspector`` supports only the Sphinx style. Support for other styles,
   such as Google or NumPy, is currently not planned; their sections are
   reported as problems.

``docinspector`` is most useful together with AI coding agents: it reports at
once when their docstrings don't fit the code, while a few lines in their
instructions cover what no tool can check. See `style-rules`.

Start with the `pages/installation`, then read `pages/style`.

.. toctree::
   :caption: Contents
   :maxdepth: 1

   pages/installation
   pages/usage
   pages/settings
   pages/style
   pages/rules
   pages/api
   pages/md-includes/CHANGELOG

Indices: :ref:`genindex`, :ref:`modindex`
