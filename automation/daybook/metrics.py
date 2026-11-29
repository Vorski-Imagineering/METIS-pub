"""Day metrics from the event log: the numbers the day close and weekly review use."""

from typing import Optional


def _ratio(num: float, den: float) -> Optional[float]:
    return num / den if den else None


def day_metrics(events: list, done_ids: set) -> dict:
    proposed, chosen = set(), set()
    est_total = act_total = timed = 0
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
            timed += 1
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
        "agreed": len(proposed & chosen),
        "hit_rate": _ratio(planned_done, len(chosen)),
        "triage_agreement": _ratio(len(proposed & chosen), len(proposed)),
        "timed": timed,
        "estimated_min": est_total,
        "actual_min": act_total,
        "estimate_ratio": _ratio(act_total, est_total),
        "energy": energy,
        "day_rating": rating,
    }


def _mean(values: list) -> Optional[float]:
    return round(sum(values) / len(values), 2) if values else None


def week_metrics(days: list) -> dict:
    """The week's totals from a list of day_metrics results: the ratios are recomputed from
    the summed counts, not averaged, so a busy day weighs more than a quiet one."""
    total = {k: sum(d[k] for d in days) for k in
             ("proposed", "chosen", "planned_done", "unplanned_done", "agreed", "timed", "estimated_min",
              "actual_min")}
    energy = [level for d in days for level in d["energy"]]
    ratings = [d["day_rating"] for d in days if d["day_rating"] is not None]
    return {
        **total,
        "done": total["planned_done"] + total["unplanned_done"],
        "hit_rate": _ratio(total["planned_done"], total["chosen"]),
        "triage_agreement": _ratio(total["agreed"], total["proposed"]),
        "estimate_ratio": _ratio(total["actual_min"], total["estimated_min"]),
        "energy_mean": _mean(energy),
        "day_rating_mean": _mean(ratings),
        "days_rated": len(ratings),
    }
