"""Pages that moved: a stub at each old address sends the reader to the new one."""

from pathlib import Path

MOVED = {
    "examples/index.html": "charts/index.html",
    "examples/lines.html": "charts/lines.html",
    "examples/bars.html": "charts/bars.html",
    "examples/distributions.html": "charts/densities.html",
    "examples/matrices-and-scatters.html": "charts/matrices-and-scatters.html",
    "examples/reliability.html": "charts/reliability.html",
    "examples/sizes-and-presets.html": "guide/sizes-and-presets.html",
}
STUB = (
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
    '<meta http-equiv="refresh" content="0; url={relative}">'
    '<link rel="canonical" href="{relative}"></head>'
    '<body><p>This page moved to <a href="{relative}">{relative}</a>.</p>'
    "<script>location.replace('{relative}' + location.hash);</script></body></html>\n"
)


def write_redirects(output: Path) -> list[str]:
    """Write a stub page at every old address of a moved page.

    Args:
        output: The folder of the built site.

    Returns:
        The old addresses written, relative to ``output``.
    """
    written = []
    for old, new in MOVED.items():
        stub = output / old
        stub.parent.mkdir(parents=True, exist_ok=True)
        stub.write_text(STUB.format(relative="../" + new), encoding="utf-8")
        written.append(old)
    return written
