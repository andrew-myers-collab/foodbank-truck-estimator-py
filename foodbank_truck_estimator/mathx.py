"""Small number helpers that match JavaScript rounding and floor behavior."""
import math

EPS = 1e-9


def fl(x):
    """Floor with a small tolerance for float error."""
    return math.floor(x + EPS)


def js_round(x):
    """Round half up, like Math.round (Python round() rounds half to even)."""
    return math.floor(x + 0.5)


def round3(x):
    return js_round(x * 1000) / 1000


def round1(x):
    return js_round(x * 10) / 10
