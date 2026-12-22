************
Installation
************

``docinspector`` needs Python 3.13.4 or newer and
`uv <https://docs.astral.sh/uv/>`_. Add it to the dev dependencies of
the project to check:

.. code-block:: bash

   uv add --group lint docinspector

``uv sync`` and ``uv run`` install only the group ``dev`` by default, so
include ``lint`` in it:

.. code-block:: toml

   [dependency-groups]
   dev = [{include-group = "lint"}]

.. note::

   Don't use ``uv tool`` or ``uvx``. To verify roles like
   ``:class:`wx.Frame```, ``docinspector`` needs the installed dependencies of
   your project, so it must run in the same environment. Of your own code it
   only reads the source, without running it.

.. warning::

   Installed packages that docstrings or imports mention are imported, which
   runs their code. Only check projects that you trust.
