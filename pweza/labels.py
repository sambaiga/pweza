"""Text of a figure: every label starts with a capital letter, except names whose case is deliberate."""


def capital(value: object) -> object:
    """``value`` with its first character upper-cased, when it is a string.

    Names whose case is deliberate, such as ``"t-SNE"`` or ``"fANOVA"`` (a lower-case letter followed by a
    capital, directly or after a hyphen), are left unchanged.

    Args:
        value: Any value; non-strings are returned unchanged.

    Returns:
        The capitalised string, or ``value``.

    Examples:
        >>> capital("hour of day"), capital("k"), capital(3), capital("t-SNE"), capital("fANOVA")
        ('Hour of day', 'K', 3, 't-SNE', 'fANOVA')
    """
    if not isinstance(value, str) or not value:
        return value
    deliberate = len(value) > 1 and value[0].islower() and (value[1].isupper() or hyphenated(value))
    return value if deliberate else value[0].upper() + value[1:]


def hyphenated(text: str) -> bool:
    """Whether ``text`` continues its first letter with a hyphen and a capital, as in ``"t-SNE"``.

    Args:
        text: Any string.

    Returns:
        True for names such as ``"t-SNE"``.

    Examples:
        >>> hyphenated("t-SNE"), hyphenated("t-test")
        (True, False)
    """
    return len(text) > 2 and text[1] == "-" and text[2].isupper()
