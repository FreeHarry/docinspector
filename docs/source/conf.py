"""Configuration of Sphinx."""

import importlib.metadata

from docinspector import PKGNAME, VERSION

# ============================================================================ #
# Project

project = PKGNAME
author = importlib.metadata.metadata(PKGNAME)["Author"]
copyright = f"2026 {author}"
version = release = VERSION

# ============================================================================ #
# General

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
]
default_role = "any"
smartquotes = False
suppress_warnings = ["myst.header"]
pygments_style = "default"
pygments_dark_style = "monokai"

# ============================================================================ #
# HTML

html_theme = "furo"
html_title = f"{PKGNAME} {VERSION}"
html_logo = html_favicon = "static/docinspector-logo.svg"
html_static_path = ["static"]
html_css_files = ["furo-custom.css"]

# ============================================================================ #
# Extensions

autodoc_member_order = "bysource"
autodoc_typehints = "description"
intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}
