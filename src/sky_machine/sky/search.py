"""Finding the moments at which moving longitudes reach a value, turn, or stay within limits."""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterable

Period = tuple[float, float]

#: Days between samples. Two turning points closer together than this are missed, but then the longitude
#: has changed by a few seconds of arc at most between them, as little as the positions can tell.
STEPS = {"Moon": 1.0, "Mercury": 1.0, "Venus": 2.0, "Mars": 3.0, "Sun": 3.0, "Jupiter": 8.0, "Saturn": 8.0}
SLOW_STEP = 12.0  # Uranus, Neptune, Pluto
_SAME_MOMENT = 1e-6


def _root(g: Callable[[float], float], a: float, b: float, ga: float, gb: float, near: float) -> float:
    """Where ``g`` crosses zero, to within ``near``, between ``a`` and ``b`` (regula falsi, Illinois)."""
    for _ in range(80):
        if b - a < _SAME_MOMENT or ga == gb:
            break
        c = min(max(b - gb * (b - a) / (gb - ga), a), b)
        gc = g(c)
        if abs(gc) < near:
            return c
        if (gc > 0) == (gb > 0):
            b, gb = c, gc
            ga /= 2
        else:
            a, ga = c, gc
            gb /= 2
    return (a + b) / 2


class Track:
    """A longitude, or a difference of two, followed without jumps at 360° over ``[start, end]``."""

    def __init__(self, longitude: Callable[[float], float], start: float, end: float, step: float) -> None:
        self._longitude = longitude
        self.start, self.end = start, end
        # one sample beyond either end, so that a turn right after the start is seen
        times = [start + i * step for i in range(-1, math.ceil((end - start) / step) + 2)]
        values: list[float] = []
        for t in times:
            value = longitude(t)
            if values:
                value += 360 * round((values[-1] - value) / 360)
            values.append(value)
        self._times, self._values = times, values
        #: ``(time, longitude, is_maximum)`` of each turning point
        self.turns: list[tuple[float, float, bool]] = []
        for i in range(1, len(times) - 1):
            before, here, after = values[i - 1 : i + 2]
            if (here > before) == (here > after):
                a, b = times[i - 1], times[i + 1]
                ga, gb = self.speed(a), self.speed(b)
                if (ga > 0) != (gb > 0):
                    t = _root(self.speed, a, b, ga, gb, 1e-7)
                    if start <= t <= end:
                        self.turns.append((t, self.at(t), here > before))
        nodes = [(t, v) for t, v in zip(times, values, strict=True) if start < t < end]
        nodes += [(t, v) for t, v, _ in self.turns]
        nodes += [(start, self.at(start)), (end, self.at(end))]
        self._nodes = sorted(nodes)

    def at(self, t: float) -> float:
        i = min(max(bisect_right(self._times, t), 1), len(self._times) - 1)
        t0, t1, v0, v1 = *self._times[i - 1 : i + 1], *self._values[i - 1 : i + 1]
        near = v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        value = self._longitude(t)
        return value + 360 * round((near - value) / 360)

    def speed(self, t: float) -> float:
        """Degrees a day; negative when retrograde."""
        return (self.at(t + 0.05) - self.at(t - 0.05)) / 0.1

    def _reach(self, target: float, a: float, b: float, va: float, vb: float) -> float:
        return _root(lambda t: self.at(t) - target, a, b, va - target, vb - target, 1e-8)

    def crossings(self, level: float, every: float = 360, between: Period | None = None) -> list[float]:
        """When the value passes ``level`` plus any multiple of ``every``; ``between`` limits the search."""
        found = []
        nodes = self._nodes
        if between:  # a period that starts and ends on a turning point
            nodes = nodes[bisect_left(nodes, (between[0],)) : bisect_right(nodes, (between[1], math.inf))]
        for (a, va), (b, vb) in zip(nodes, nodes[1:], strict=False):
            low, high = min(va, vb), max(va, vb)
            for k in range(math.ceil((low - level) / every), math.floor((high - level) / every) + 1):
                target = level + k * every
                if vb != target:  # the next interval reports a hit on its first node
                    found.append(self._reach(target, a, b, va, vb))
        return sorted(found)

    def within(self, arcs: Iterable[tuple[float, float]]) -> list[Period]:
        """The periods during which the value lies in one of ``arcs`` (degrees, from low to high)."""
        arcs = list(arcs)
        cuts = {self.start, self.end}
        for low, high in arcs:
            cuts.update(self.crossings(low))
            cuts.update(self.crossings(high))
        times = sorted(cuts)
        periods: list[Period] = []
        for a, b in zip(times, times[1:], strict=False):
            if b - a < _SAME_MOMENT:
                continue
            middle = self.at((a + b) / 2)
            if any((middle - low) % 360 <= high - low for low, high in arcs):
                if periods and a - periods[-1][1] < 2 * _SAME_MOMENT:
                    periods[-1] = (periods[-1][0], b)
                else:
                    periods.append((a, b))
        return periods


def overlap(first: list[Period], second: list[Period]) -> list[Period]:
    """The time common to both lists."""
    out = [(max(a, c), min(b, d)) for a, b in first for c, d in second]
    return sorted((a, b) for a, b in out if b - a > _SAME_MOMENT)


def lowest(f: Callable[[float], float], start: float, end: float, step: float) -> float:
    """The time in ``[start, end]`` at which ``f`` is smallest."""
    n = max(4, math.ceil((end - start) / step))
    times = [start + (end - start) * i / n for i in range(n + 1)]
    best = min(range(n + 1), key=lambda i: f(times[i]))
    a, b = times[max(best - 1, 0)], times[min(best + 1, n)]
    while b - a > 1e-4:
        c, d = a + (b - a) / 3, b - (b - a) / 3
        if f(c) <= f(d):
            b = d
        else:
            a = c
    return min((a + b) / 2, times[best], key=f)
