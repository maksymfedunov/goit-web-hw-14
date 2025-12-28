import os
import sys

sys.path.insert(0, os.path.abspath('../..'))




# -- Project information -----------------------------------------------------
project = 'contacts project'
copyright = '2025, fedunov'
author = 'fedunov'

# -- General configuration ---------------------------------------------------
# Документация: https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration
extensions = [
    'sphinx.ext.autodoc',    # для автоматического подтягивания docstring
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output
html_theme = 'nature'
html_static_path = ['_static']


