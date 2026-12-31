"""The house look of a table: palette roles applied to a Great Tables object."""

from typing import Any

from pweza.errors import EngineNotInstalledError
from pweza.settings import current_style
from pweza.style import Style, preset

try:
    from great_tables import GT, loc, style as cell_style
except ImportError as error:
    raise EngineNotInstalledError("great-tables", "tables") from error

TABLE_FONT_SIZE = "13px"
TITLE_FONT_SIZE = "16px"
NOTE_FONT_SIZE = "11px"


def resolve_style(style: str | Style | None) -> Style:
    """The style to use: the argument, or the current style when it is ``None``.

    Args:
        style: A style, the name of a preset, or ``None``.

    Returns:
        The style.
    """
    if style is None:
        return current_style()
    return preset(style) if isinstance(style, str) else style


def themed(table: GT, *, width: str = "100%", striped: bool = True, style: str | Style | None = None) -> GT:
    """Give a Great Tables object the house look.

    Call it last, after ``tab_header``, ``cols_label`` and ``tab_source_note``. The header band is the subject
    colour with white text, the stripes are a tint of it, rules are the palette's rule colour, and text is ink.

    Args:
        table: The table to style.
        width: CSS width of the table and its container.
        striped: Whether alternate rows carry a tint.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The styled table.

    Examples:
        >>> import pandas as pd
        >>> type(themed(GT(pd.DataFrame({"k": [2, 3]})))).__name__
        'GT'
    """
    look = resolve_style(style)
    colours = look.palette
    options: dict[str, Any] = {
        "table_width": width,
        "container_width": width,
        "table_font_names": [look.font, *look.fallback],
        "table_font_size": TABLE_FONT_SIZE,
        "table_font_color": colours.ink,
        "table_background_color": colours.background,
        "heading_background_color": colours.background,
        "heading_title_font_size": TITLE_FONT_SIZE,
        "heading_title_font_weight": "bold",
        "heading_subtitle_font_size": TABLE_FONT_SIZE,
        "heading_padding": "10px",
        "column_labels_background_color": colours.subject,
        "column_labels_font_weight": "bold",
        "column_labels_font_size": TABLE_FONT_SIZE,
        "column_labels_padding": "9px",
        "data_row_padding": "7px",
        "table_body_border_bottom_color": colours.rule,
        "table_body_border_bottom_width": "1px",
        "table_border_top_color": colours.subject,
        "table_border_top_width": "2px",
        "table_border_bottom_color": colours.subject,
        "table_border_bottom_width": "1px",
        "row_striping_background_color": colours.role_tint("subject", 0.92),
        "source_notes_font_size": NOTE_FONT_SIZE,
        "source_notes_padding": "6px",
    }
    styled = (
        table.tab_options(**options)
        .tab_style(style=cell_style.text(color=colours.ink, weight="bold"), locations=loc.title())
        .tab_style(style=cell_style.text(color=colours.grey_dark), locations=loc.subtitle())
        .tab_style(style=cell_style.text(color=colours.background), locations=loc.column_labels())
        .tab_style(style=cell_style.text(color=colours.grey_dark, style="italic"), locations=loc.source_notes())
    )
    return styled.opt_row_striping(row_striping=striped)
