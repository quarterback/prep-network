"""Reference application grouping; bracket geometry lives in the SDK."""
from __future__ import annotations
from varsityapex.brackets import CARD_W, CARD_H, GUTTER, LEAF_GAP, PAD_Y, Card, Column, Link, Canvas, layout, _centres
from varsityapex.shapes import Tournament

# ------------------------------------------------------------------ grouping


def live_label(t: Tournament) -> str | None:
    """What to say about a tournament that is happening right now.

    Named for the round in play rather than a generic "in progress", because
    "Semifinals" is the thing a reader is actually looking for.
    """
    from app.shapes import TournamentFormat, TournamentStatus

    status = t.status
    if status is TournamentStatus.COMPLETE:
        return None
    if t.format is not TournamentFormat.BRACKET:
        return "Final results" if t.meet_key else "Upcoming"
    rnd = t.current_round()
    if rnd is None:
        return None
    return rnd.name if rnd.started or t.status is TournamentStatus.IN_PROGRESS else None


def group_by_sport(tournaments: list[Tournament]) -> dict[str, list[Tournament]]:
    """Championships keyed by sport, each list in championship-division order."""
    out: dict[str, list[Tournament]] = {}
    for t in tournaments:
        out.setdefault(t.sport, []).append(t)
    for lst in out.values():
        lst.sort(key=lambda t: _group_order(t.group))
    return out


#: Championship divisions sort biggest-first (6A → 1A), with consolidated spans
#: ("3A-1A") landing on their first class and open divisions last.
def _group_order(group: str) -> tuple[int, str]:
    from app.sports import CLASSES

    head = (group or "").split("-")[0].strip()
    if head in CLASSES:
        return (CLASSES.index(head), group)
    return (len(CLASSES), group)
