*************
API reference
*************

``docstrict`` can be used as a library, too:

.. code-block:: python

   from pathlib import Path

   from docstrict.config import read_config
   from docstrict.runner import check_paths
   from docstrict.source import Project

   root = Path("path/to/project")
   problems = check_paths([root / "src"], Project(root, read_config(root)))

.. default-role:: py:obj

docstrict.config
================

.. automodule:: docstrict.config
   :members:

.. py:data:: RULES

   Name and short description of each rule.

docstrict.source
================

.. automodule:: docstrict.source
   :members:

docstrict.runner
================

.. automodule:: docstrict.runner
   :members:

.. py:data:: UNREADABLE

   Stands for the rule of files that are no valid Python.
