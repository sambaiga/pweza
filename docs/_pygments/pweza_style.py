"""Pygments styles of the pweza documentation, built from the pweza palette so code matches the figures.

Keywords are ink and bold, functions and numbers use the subject colour, strings and decorators the highlight,
comments the muted slate. The dark style moves to the bright subject colour on the ink surface.
"""

from pygments.style import Style
from pygments.token import Comment, Error, Generic, Keyword, Name, Number, Operator, Punctuation, String, Text, Token

from pweza.colour import shade
from pweza.palette import PWEZA

INK = PWEZA.ink
SUBJECT = PWEZA.subject
DEEP = shade(PWEZA.subject, 0.25)
HIGHLIGHT = PWEZA.highlight
STRING = PWEZA.highlight_dark
MUTED = PWEZA.grey_dark
SLATE = "#475569"
BRIGHT = "#4ABCBC"
WARM = "#F0B38A"
SOFT = "#94A3B8"
LIGHT = "#E2E8F0"


def build(
    keyword: str,
    builtin: str,
    function: str,
    string: str,
    decorator: str,
    comment: str,
    operator: str,
    text: str,
    number: str,
) -> dict:
    """The token styles of one theme.

    Args:
        keyword: Colour of keywords.
        builtin: Colour of built-in names and classes.
        function: Colour of function names.
        string: Colour of strings.
        decorator: Colour of decorators and string escapes.
        comment: Colour of comments and docstrings.
        operator: Colour of operators and punctuation.
        text: Colour of plain text.
        number: Colour of numbers.

    Returns:
        A mapping from Pygments tokens to style strings.
    """
    return {
        Token: text,
        Text: text,
        Error: "#C62828",
        Comment: f"italic {comment}",
        Keyword: f"bold {keyword}",
        Keyword.Constant: f"bold {builtin}",
        Keyword.Type: builtin,
        Operator: operator,
        Operator.Word: f"bold {keyword}",
        Punctuation: operator,
        Name: text,
        Name.Builtin: builtin,
        Name.Class: f"bold {builtin}",
        Name.Function: function,
        Name.Function.Magic: function,
        Name.Decorator: decorator,
        Name.Exception: f"bold {decorator}",
        Name.Namespace: builtin,
        Name.Constant: builtin,
        String: string,
        String.Escape: f"bold {decorator}",
        String.Doc: f"italic {comment}",
        String.Interpol: decorator,
        Number: number,
        Generic.Heading: f"bold {keyword}",
        Generic.Subheading: f"bold {builtin}",
        Generic.Deleted: "#C62828",
        Generic.Inserted: operator,
        Generic.Emph: "italic",
        Generic.Strong: "bold",
        Generic.Prompt: f"bold {comment}",
        Generic.Output: comment,
        Generic.Traceback: "#C62828",
    }


class PwezaStyle(Style):
    """Light style for code in the pweza documentation."""

    name = "pweza"
    background_color = "#F8FAFC"
    default_style = ""
    styles = build(INK, DEEP, SUBJECT, STRING, HIGHLIGHT, MUTED, SLATE, INK, SUBJECT)


class PwezaDarkStyle(Style):
    """Dark style for code in the pweza documentation."""

    name = "pweza-dark"
    background_color = "#0F172A"
    default_style = ""
    styles = build(BRIGHT, "#8AD3D3", "#7CC4DD", WARM, HIGHLIGHT, SOFT, SOFT, LIGHT, BRIGHT)
