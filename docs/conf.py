# Sphinx configuration for the fw-hdl docs: the abstraction-level language
# reference (lrm/), the design notes (design/) and the construct-gap register.
# Everything is Markdown, read by myst-parser.
#
# Build (from packages/fw-hdl):  direnv exec . make -C docs html
project = "fw-hdl"
author = "Matthew Ballance"
copyright = "2026, Matthew Ballance"

extensions = ["myst_parser"]

source_suffix = {".md": "markdown"}
root_doc = "index"

exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
    # Probe and experiment sources, not pages.
    "design/probes/**",
    "design/research/sv-class-synth/**",
]

# GFM pipe tables are on by default; these add ::: fences, definition lists,
# and ~~strike~~ / task lists that the notes use.
myst_enable_extensions = ["colon_fence", "deflist", "strikethrough", "tasklist"]
# Lets `[x](file.md#some-heading)` resolve, as it does on GitHub.
myst_heading_anchors = 4

# Some notes fence code in languages Pygments has no lexer for (spade).
# Strikethrough renders in HTML; the warning is about other builders.
suppress_warnings = ["misc.highlighting_failure", "myst.strikethrough"]

html_theme = "furo"
html_title = "fw-hdl"
