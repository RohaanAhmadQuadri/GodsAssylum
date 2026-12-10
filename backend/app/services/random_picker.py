"""Unbiased, repeat-avoiding random selection for game problem/challenge pools."""
from __future__ import annotations

import secrets
from typing import Callable, Sequence, TypeVar

T = TypeVar("T")
_sysrand = secrets.SystemRandom()


def pick_varied(
    candidates: Sequence[T],
    recent_ids: Sequence[str] = (),
    get_id: Callable[[T], str] = lambda item: item.id,
) -> T:
    """Pick a random item, preferring candidates not in recent_ids and avoiding back-to-back repeats."""
    if len(candidates) == 1:
        return candidates[0]

    recent_set = set(recent_ids)
    fresh = [c for c in candidates if get_id(c) not in recent_set]
    if fresh:
        return _sysrand.choice(fresh)

    if recent_ids:
        last_id = recent_ids[0]
        non_repeat = [c for c in candidates if get_id(c) != last_id]
        if non_repeat:
            return _sysrand.choice(non_repeat)

    return _sysrand.choice(candidates)


def shuffled(items: Sequence[T]) -> list[T]:
    """Return a copy of items shuffled with OS-backed SystemRandom."""
    copy = list(items)
    _sysrand.shuffle(copy)
    return copy
