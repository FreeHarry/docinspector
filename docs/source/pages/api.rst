*************
API reference
*************

``docinspector`` can be used as a library, too:

.. code-block:: python

   from pathlib import Path

   from docinspector.config import read_config
   from docinspector.runner import check_paths
   from docinspector.source import Project

   root = Path("path/to/project")
   problems = check_paths([root / "src"], Project(root, read_config(root)))

.. default-role:: py:obj

docinspector.config
===================

.. automodule:: docinspector.config
   :members:

.. py:data:: RULES

   Name and short description of each rule.

docinspector.source
===================

.. automodule:: docinspector.source
   :members:

docinspector.runner
===================

.. automodule:: docinspector.runner
   :members:

.. py:data:: UNREADABLE

   Stands for the rule of files that are no valid Python.
