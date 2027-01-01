"""Provenance of a saved figure: which pweza and engine drew it, and what the author says it was made from."""

from html import escape, unescape
import json
from pathlib import Path
import re
import struct
from typing import Any
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_KEY = b"pweza"
SVG_PATTERN = re.compile(r'<metadata id="pweza-provenance">(.*?)</metadata>', re.DOTALL)


def record(figure: Any, extra: dict[str, str] | None = None) -> dict[str, str]:
    """What is written into a figure file: the pweza version and the engine, then the author's own entries.

    No time is written, so the same figure saved twice gives the same file.

    Args:
        figure: What a chart returned.
        extra: Entries of the author, such as the data file, its version or the commit that made the figure.

    Returns:
        The entries, in order.
    """
    from importlib.metadata import PackageNotFoundError, version

    try:
        installed = version("pweza")
    except PackageNotFoundError:
        installed = "unknown"
    engine = type(figure).__module__.split(".")[0]
    return {"pweza": installed, "engine": engine, **(extra or {})}


def embed(path: Path, entries: dict[str, str]) -> None:
    """Write the entries into a PNG file as a text chunk, or into an SVG file as a metadata element.

    Args:
        path: The figure file.
        entries: The entries to write.

    Raises:
        ValueError: If the file is not a PNG or SVG file, or is damaged.
    """
    text = json.dumps(entries, ensure_ascii=True)
    suffix = path.suffix.lower()
    if suffix == ".svg":
        content = path.read_text(encoding="utf-8")
        opening = re.search(r"<svg\b[^>]*>", content)
        if opening is None:
            raise ValueError(f"{path} is not an SVG file")
        element = f'<metadata id="pweza-provenance">{escape(text)}</metadata>'
        path.write_text(content[: opening.end()] + element + content[opening.end() :], encoding="utf-8")
    elif suffix == ".png":
        data = path.read_bytes()
        if not data.startswith(PNG_SIGNATURE) or data[-12:-8] != b"\x00\x00\x00\x00" or data[-8:-4] != b"IEND":
            raise ValueError(f"{path} is not a complete PNG file")
        body = PNG_KEY + b"\x00" + text.encode("latin-1")
        chunk = struct.pack(">I", len(body)) + b"tEXt" + body + struct.pack(">I", zlib.crc32(b"tEXt" + body))
        path.write_bytes(data[:-12] + chunk + data[-12:])
    else:
        raise ValueError(f"provenance can be written into .png and .svg files, not {suffix or 'this file'}")


def read(path: str | Path) -> dict[str, str]:
    """The entries written into a figure file by :func:`embed`.

    Args:
        path: A PNG or SVG file.

    Returns:
        The entries; empty when the file carries none.

    Raises:
        ValueError: If the file is not a PNG or SVG file.
    """
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".svg":
        found = SVG_PATTERN.search(source.read_text(encoding="utf-8"))
        return json.loads(unescape(found.group(1))) if found else {}
    if suffix != ".png":
        raise ValueError(f"provenance is read from .png and .svg files, not {suffix or 'this file'}")
    data = source.read_bytes()
    position = len(PNG_SIGNATURE)
    while position + 8 <= len(data):
        length = struct.unpack(">I", data[position : position + 4])[0]
        kind = data[position + 4 : position + 8]
        body = data[position + 8 : position + 8 + length]
        if kind == b"tEXt" and body.startswith(PNG_KEY + b"\x00"):
            return json.loads(body[len(PNG_KEY) + 1 :].decode("latin-1"))
        position += 12 + length
    return {}
