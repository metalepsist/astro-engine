"""The engine's notion of "now".

Several outputs depend on the current date (which dasha / luck pillar is
current, Sade Sati, Tai Sui, ages, default transit dates). They all read the
time through :func:`now`, so callers and tests can pin it with :func:`frozen`.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from contextvars import ContextVar
from datetime import datetime, timezone

_frozen: ContextVar[datetime | None] = ContextVar("astro_engine_frozen_now", default=None)


def now() -> datetime:
    """Current time as a naive UTC datetime (or the pinned time, if any)."""
    pinned = _frozen.get()
    if pinned is not None:
        return pinned
    return datetime.now(timezone.utc).replace(tzinfo=None)


@contextlib.contextmanager
def frozen(at: datetime) -> Iterator[datetime]:
    """Pin :func:`now` to ``at`` (naive UTC) inside the ``with`` block."""
    token = _frozen.set(at)
    try:
        yield at
    finally:
        _frozen.reset(token)


def age_in_years(birth_dt: datetime) -> float:
    """Age in (Julian) years between ``birth_dt`` and :func:`now`."""
    return (now() - birth_dt).days / 365.25
