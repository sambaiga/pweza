"""Sphinx configuration for pweza: PyData theme in the twiga, pundamilia and popo style."""

from pathlib import Path
import sys
import tomllib

# ── Metadata from pyproject.toml ──────────────────────────────────────────────

root_dir = Path(__file__).resolve().parent.parent
with (root_dir / "pyproject.toml").open("rb") as handle:
    project_meta = tomllib.load(handle)["project"]

project = "pweza"
version = project_meta["version"]
release = version
author = ", ".join(entry.get("name", "") for entry in project_meta.get("authors", [])) or "sambaiga"
copyright = f"2026, {author}"

sys.path.insert(0, str(root_dir))
sys.path.insert(0, str(Path(__file__).parent))  # makes _pygments importable

# ── Pygments styles in pweza's palette ────────────────────────────────────────
# pydata-sphinx-theme only accepts a style that pygments lists, and pygments lists its own mapping plus installed
# plugins. A local style is registered in both tables pygments reads, the second of which is private.
import pygments.styles  # noqa: E402

for style_name, class_name in (("pweza", "PwezaStyle"), ("pweza-dark", "PwezaDarkStyle")):
    pygments.styles.STYLES[class_name] = ("_pygments.pweza_style", style_name, ())
    pygments.styles._STYLE_NAME_TO_MODULE_MAP[style_name] = ("_pygments.pweza_style", class_name)

# ── Extensions ────────────────────────────────────────────────────────────────

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",  # the table of functions at the top of an API page
    "sphinx.ext.napoleon",  # Google docstrings
    "sphinx.ext.intersphinx",
    "sphinx_autodoc_typehints",
    "sphinx_copybutton",
    "sphinx_design",  # cards, grids, badges
    "sphinx_togglebutton",
    "myst_nb",  # Markdown pages
]

copybutton_prompt_text = r">>> |\.\.\. |\$ |In \[\d+\]: |Out\[\d+\]: "
copybutton_prompt_is_regexp = True
togglebutton_hint = "Show"
togglebutton_hint_hide = "Hide"

nb_execution_mode = "off"
source_suffix = {".rst": "restructuredtext", ".md": "myst-nb"}
myst_enable_extensions = ["colon_fence", "deflist", "fieldlist", "dollarmath", "amsmath"]
myst_heading_anchors = 3

# ── Autodoc ───────────────────────────────────────────────────────────────────

autosummary_generate = False
autodoc_default_options = {"members": True, "undoc-members": False, "show-inheritance": True}
autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_typehints_description_target = "documented"
napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_ivar = True
napoleon_use_rtype = False

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable", None),
    "pandas": ("https://pandas.pydata.org/docs", None),
    "matplotlib": ("https://matplotlib.org/stable", None),
}
suppress_warnings = [
    "sphinx_autodoc_typehints.forward_reference",
    "ref.python",  # names intersphinx cannot resolve
]

# ── Theme ─────────────────────────────────────────────────────────────────────

html_theme = "pydata_sphinx_theme"
html_title = "pweza"
html_favicon = "../assets/logo/favicon.svg"
html_static_path = ["_static", "../assets/logo", "../assets/fonts"]
templates_path = ["_templates"]
html_css_files = [
    "css/pweza.css",
    "css/figures.css",
    ("https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css", {"crossorigin": "anonymous"}),
]
html_show_sourcelink = False

html_theme_options = {
    "logo": {"text": "pweza"},
    "navbar_start": ["navbar-logo"],
    "navbar_center": ["navbar-nav"],
    "navbar_end": ["navbar-version", "theme-switcher", "navbar-icon-links"],
    "navbar_persistent": ["search-button"],
    "navbar_align": "left",
    "header_links_before_dropdown": 6,
    "secondary_sidebar_items": ["page-toc", "edit-this-page"],
    "show_prev_next": True,
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/sambaiga/pweza",
            "icon": "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/icons/github.svg",
            "type": "url",
        },
        {
            "name": "PyPI",
            "url": "https://pypi.org/project/pweza/",
            "icon": "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/icons/box-seam-fill.svg",
            "type": "url",
        },
    ],
    "footer_start": ["copyright"],
    "footer_end": ["sphinx-version"],
    "navigation_depth": 2,
    "collapse_navigation": True,
    "pygments_light_style": "pweza",
    "pygments_dark_style": "pweza-dark",
}
html_sidebars = {"index": [], "gallery": [], "changelog": [], "**": ["sidebar-nav-bs"]}
html_context = {
    "github_user": "sambaiga",
    "github_repo": "pweza",
    "github_version": "main",
    "doc_path": "docs",
    "default_mode": "light",
}
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "_gallery_tabs.inc"]


# ── Reference pages: one entry per field ──────────────────────────────────────
def skip_dataclass_fields(app, what, name, obj, skip, options):
    """Skip the bare annotated fields of a dataclass: its docstring's Attributes section describes them."""
    if what == "class" and not callable(obj) and not isinstance(obj, property | classmethod | staticmethod):
        return True
    return None


def build_gallery(app):
    """Draw the gallery figures into the static folder before the pages are built."""
    from _gallery import write_gallery, write_gallery_tabs
    from _guide_figures import write_guide_figures

    write_gallery(Path(app.srcdir) / "_static" / "gallery")
    write_gallery_tabs(Path(app.srcdir))
    write_guide_figures(Path(app.srcdir) / "_static" / "guide")


def write_moved_pages(app, exception):
    """Leave a redirect at the old address of every page that moved."""
    if exception is None and app.builder.format == "html":
        from _redirects import write_redirects

        write_redirects(Path(app.outdir))


def setup(app):
    """Register the field filter and the gallery builder."""
    app.connect("autodoc-skip-member", skip_dataclass_fields)
    app.connect("builder-inited", build_gallery)
    app.connect("build-finished", write_moved_pages)
