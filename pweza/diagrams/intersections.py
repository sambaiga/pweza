"""Layout of overlapping sets: two or three translucent circles with the count of every region written in it.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Mapping, Sequence
from math import cos, radians, sin

from pweza.diagrams.components import Label, Layout, Shape
from pweza.diagrams.layout import check_words_fit
from pweza.diagrams.procedures import TITLE_POINTS

ROLES = ("subject", "highlight", "support")  # the colour role of each set, in order
TONES = ("subject", "highlight", "muted")  # the tone of the set's name, which follows its role
OPACITY = 0.38
MARGIN = 0.08
HEADER_ROW = 0.55
NAME_ROW = 0.42  # room above and below the circles for the names of the sets
SEPARATION = {2: 1.1, 3: 1.0}  # distance between the centres, as a multiple of the radius
EXTENT = {2: 3.1, 3: 3.0}  # the width of the circles together, as a multiple of the radius
TRIPLE_ANGLES = (150.0, 30.0, 270.0)  # directions of the centres from the middle, degrees anticlockwise from the right
PAIR_REACH = 0.79  # how far from the middle the count of a region shared by two of three sets is written, in radii
SINGLE_REACH = 1.2  # the same for a region of one set of three


def region_name(sets: Sequence[str], members: Sequence[str]) -> str:
    """The name of a region: the sets it belongs to, in the order of ``sets``, joined by an ampersand.

    Args:
        sets: All the set names in order.
        members: The sets the region belongs to.

    Returns:
        The joined names.

    Examples:
        >>> region_name(["a", "b", "c"], ["c", "a"])
        'a & c'
    """
    return " & ".join(name for name in sets if name in members)


def normalised_counts(sets: Sequence[str], counts: Mapping[tuple[str, ...], int]) -> dict[frozenset[str], int]:
    """The counts keyed by the set of members, checked; a region that is not given has a count of zero.

    Args:
        sets: The set names.
        counts: The count of each region, keyed by the names of the sets it belongs to, in any order.

    Returns:
        Every region of the sets, each with its count.

    Raises:
        ValueError: If a key is empty, names a set that is not drawn, repeats a name, or repeats a region, or a
            count is negative.

    Examples:
        >>> normalised_counts(["a", "b"], {("a",): 3, ("b", "a"): 1})[frozenset({"a", "b"})]
        1
    """
    regions: dict[frozenset[str], int] = {}
    for key, count in counts.items():
        members = frozenset(key)
        if not members or len(members) != len(key):
            raise ValueError(f"a region needs one or more different sets, got {key!r}")
        unknown = members - set(sets)
        if unknown:
            raise ValueError(f"the region {key!r} names {sorted(unknown)}, which are not among the sets {list(sets)}")
        if members in regions:
            raise ValueError(f"the region {sorted(members)} is given twice")
        if count < 0:
            raise ValueError(f"the count of {sorted(members)} is negative: {count}")
        regions[members] = count
    every = [frozenset(choice) for size in range(1, len(sets) + 1) for choice in combinations(sets, size)]
    return {members: regions.get(members, 0) for members in every}


def combinations(items: Sequence[str], size: int) -> list[tuple[str, ...]]:
    """Every choice of ``size`` items, in order.

    Args:
        items: The items.
        size: How many to choose.

    Returns:
        The choices.

    Examples:
        >>> combinations(["a", "b", "c"], 2)
        [('a', 'b'), ('a', 'c'), ('b', 'c')]
    """
    if size == 0:
        return [()]
    return [(item, *rest) for index, item in enumerate(items) for rest in combinations(items[index + 1 :], size - 1)]


def circle_centres(count: int, radius: float) -> list[tuple[float, float]]:
    """The centres of the circles about the middle of the figure, which is at the origin.

    Args:
        count: Two or three sets.
        radius: Radius of a circle.

    Returns:
        One centre for each set.
    """
    reach = SEPARATION[count] * radius
    if count == 2:
        return [(-reach / 2, 0.0), (reach / 2, 0.0)]
    inner = reach / 3**0.5  # distance from the middle to a centre of an equilateral triangle
    return [(inner * cos(radians(angle)), inner * sin(radians(angle))) for angle in TRIPLE_ANGLES]


def count_positions(centres: list[tuple[float, float]], radius: float) -> dict[frozenset[int], tuple[float, float]]:
    """Where the count of each region is written, by the indices of the sets the region belongs to.

    Args:
        centres: The centres of the circles.
        radius: Radius of a circle.

    Returns:
        Region to position, inches from the middle.
    """
    if len(centres) == 2:
        (left, _), (right, _) = centres
        return {
            frozenset({0}): (left - radius + (right - left) / 2, 0.0),
            frozenset({1}): (right + radius - (right - left) / 2, 0.0),
            frozenset({0, 1}): (0.0, 0.0),
        }
    places: dict[frozenset[int], tuple[float, float]] = {frozenset({0, 1, 2}): (0.0, 0.0)}
    for index, (x, y) in enumerate(centres):
        length = (x * x + y * y) ** 0.5
        places[frozenset({index})] = (x / length * SINGLE_REACH * radius, y / length * SINGLE_REACH * radius)
        other = [i for i in range(3) if i != index]  # the region shared by the other two lies opposite this centre
        pair_x, pair_y = -x / length * PAIR_REACH * radius, -y / length * PAIR_REACH * radius
        places[frozenset(other)] = (pair_x, pair_y)
    return places


def overlap_layout(
    sets: Sequence[str],
    counts: Mapping[tuple[str, ...], int],
    *,
    width: float,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay two or three sets out as overlapping circles, with the count of each region written in it.

    The circles are the same size whatever the counts, so the areas are not proportional to them; the counts say
    how large each region is. The name of each set is written beside its circle with the size of the whole set.

    Args:
        sets: The names of two or three sets.
        counts: The count of each region, keyed by the names of the sets it belongs to, such as ``("a",)`` for the
            members of ``a`` alone and ``("a", "b")`` for those in both; a region that is left out counts zero.
        width: Width of the diagram, inches.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If there are not two or three different sets, a key of ``counts`` is not a region of them, or a
            count is negative, or a name does not fit beside its circle.

    Examples:
        >>> layout = overlap_layout(["a", "b"], {("a",): 5, ("b",): 3, ("a", "b"): 2}, width=3.0)
        >>> len(layout.shapes), len(layout.labels)
        (2, 5)
    """
    names = list(sets)
    if len(names) not in (2, 3) or len(set(names)) != len(names):
        raise ValueError(f"overlapping sets need two or three different names, got {names}")
    regions = normalised_counts(names, counts)
    size = len(names)
    radius = (width - 2 * MARGIN) / EXTENT[size]
    centres = circle_centres(size, radius)
    tops = max(y for _, y in centres) + radius
    bottoms = min(y for _, y in centres) - radius
    header = HEADER_ROW if title else 0.0
    below = (
        NAME_ROW if size == 3 else 0.0
    )  # a name goes under a circle only when three sets leave a circle at the bottom
    height = (tops - bottoms) + NAME_ROW + below + header
    middle_x = width / 2
    middle_y = below - bottoms
    shapes = tuple(
        Shape(
            "ellipse",
            (middle_x + x - radius, middle_y + y - radius, 2 * radius, 2 * radius),
            ROLES[index],
            0.0,
            True,
            opacity=OPACITY,
        )
        for index, (x, y) in enumerate(centres)
    )
    labels: list[Label] = []
    places = count_positions(centres, radius)
    for members, position in places.items():
        named = frozenset(names[index] for index in members)
        labels.append(
            Label(
                (middle_x + position[0], middle_y + position[1]),
                str(regions[named]),
                "ink",
                0.0,
                True,
                "center",
                "center",
            )
        )
    for index, (x, y) in enumerate(centres):
        total = sum(count for members, count in regions.items() if names[index] in members)
        text = f"{names[index]}\n{total}"
        check_words_fit([names[index]], SEPARATION[size] * radius * 0.95, TITLE_POINTS, "circle")
        above = y >= 0 if size == 3 else True
        anchor_y = y + radius + 0.18 if above else y - radius - 0.22
        labels.append(Label((middle_x + x, middle_y + anchor_y), text, TONES[index], -2.0, True, "center", "center"))
    return Layout((), (), width, round(height, 6), title, subtitle, labels=tuple(labels), shapes=shapes)
