"""Day metrics from the event log: the numbers the day close and weekly review use."""

from typing import Optional


def _ratio(num: float, den: float) -> Optional[float]:
    return num / den if den else None


def day_metrics(events: list, done_ids: set) -> dict:
    proposed, chosen = set(), set()
    est_total = act_total = 0
    energy, rating = [], None
    for e in events:
        kind, aid = e.get("kind"), e.get("action_id")
        if kind == "proposed" and aid is not None:
            proposed.add(aid)
        elif kind == "chosen" and aid is not None:
            chosen.add(aid)
        elif kind == "dropped" and aid is not None:
            chosen.discard(aid)
        elif kind == "finished" and e.get("estimate_min") and e.get("actual_min") is not None:
            est_total += e["estimate_min"]
            act_total += e["actual_min"]
        elif kind == "energy" and e.get("level") is not None:
            energy.append(e["level"])
        elif kind == "day_rating" and e.get("level") is not None:
            rating = e["level"]
    planned_done = len(chosen & done_ids)
    return {
        "proposed": len(proposed),
        "chosen": len(chosen),
        "planned_done": planned_done,
        "unplanned_done": len(done_ids - chosen),
        "hit_rate": _ratio(planned_done, len(chosen)),
        "triage_agreement": _ratio(len(proposed & chosen), len(proposed)),
        "estimate_ratio": _ratio(act_total, est_total),
        "energy": energy,
        "day_rating": rating,
    }
