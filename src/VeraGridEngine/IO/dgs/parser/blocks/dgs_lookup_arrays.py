"""Symbolic forms of native PowerFactory lookup arrays."""
import math

from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, heaviside


def linear_lookup_expression(argument: Expr, points: list[list[float]]) -> Expr:
    """Build PF lapprox with constant endpoints and native repeated knots.

    PF24 measurements show that the first endpoint retains its first value,
    while later repeated knots select the last value at equality. Between
    distinct knots interpolation joins the outgoing and incoming values.
    """
    if len(points) < 2 or any(len(point) != 2 for point in points):
        raise ValueError('Linear lookup requires at least two x/y points')
    if not all(math.isfinite(value) for point in points for value in point):
        raise ValueError('Linear lookup points must be finite')
    if any(right[0] < left[0] for left, right in zip(points, points[1:])):
        raise ValueError('Linear lookup requires ascending knots')
    groups = []
    for x, y in points:
        if groups and groups[-1][0] == x:
            groups[-1][2] = y
        else:
            groups.append([x, y, y])
    if len(groups) < 2:
        raise ValueError('Linear lookup requires two distinct knots')
    result: Expr = Const(groups[0][1])
    previous_slope = 0.0
    for index, (x, incoming, outgoing) in enumerate(groups):
        slope = ((groups[index + 1][1] - outgoing) / (groups[index + 1][0] - x)
                 if index + 1 < len(groups) else 0.0)
        offset = argument - Const(x)
        result = result + Const(slope - previous_slope) * offset * heaviside(offset)
        if outgoing != incoming:
            step = heaviside(offset) if index == 0 else Const(1.) - heaviside(-offset)
            result = result + Const(outgoing - incoming) * step
        previous_slope = slope
    return result
