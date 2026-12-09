# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
from pathlib import Path
import sys

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] ),
)

project = 'smart-greenhouse-project'
copyright = '2026, Matouš Huczala, Pavel Hroch, Jerguš Gecík'
author = 'Matouš Huczala, Pavel Hroch, Jerguš Gecík'
release = '1.'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

autodoc_mock_imports = [
    "machine",
    "framebuf",
    "utime",
    "urequests",
    "micropython",
    "network",
    "dht",
    "onewire",
    "ds18x20",
    "config",
    "gpio_devices"
]

autodoc_member_order = "bysource"
autoclass_content = "both"

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

language = 'cs'

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'alabaster'
html_static_path = ['_static']
