"""Ranking the day: turn open METIS actions into today and not-today lists.

Pure functions, no I/O. The order is the default in learned/how-i-choose.md; the
morning skill reads that file and may adjust the proposal in conversation.
"""

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import List, Optional, Union

CHASE_MINUTES = 10

# 0 commitment overdue/due today · 1 other overdue/due today · 2 commitment
# 3 chase due (waiting, due <= today) · 4 focus quest · 5 the rest
TIERS = {
    0: "commitment due",
    1: "due",
    2: "commitment",
    3: "chase",
    4: "focus quest",
    5: "other",
}


@dataclass
class Item:
    action_id: Union[int, str]
    name: str
    url: Optional[str]
    quest_id: Optional[int]
    quest_name: Optional[str]
    due: Optional[date]
    step_slug: str
    commitment: bool
    waiting_on: List[str] = field(default_factory=list)
    focus: bool = False
    estimate_min: int = 45
    outreach_status: Optional[str] = None
    scheduled_for: Optional[str] = None

    def not_ready(self, today: date) -> Optional[str]:
        if self.outreach_status:
            if self.outreach_status != "pending":
                return f"Outreach status: {self.outreach_status.replace('_', ' ')}"
            if self.due and self.due > today:
                return "scheduled for a later day"
        return None

    def to_dict(self, today: Optional[date] = None) -> dict:
        d = asdict(self)
        d["due"] = self.due.isoformat() if self.due else None
        if today is not None:
            d["tier"] = tier(self, today)
            d["reason"] = self.not_ready(today) or TIERS[d["tier"]]
        return d


@dataclass
class DayPlan:
    today: List[Item]
    not_today: List[Item]
    minutes_planned: int
    over_capacity: bool


def from_action(a: dict, focus_quest_ids: set, default_estimate: int = 45,
                chase_estimate: int = CHASE_MINUTES, commitment_ids=frozenset(),
                estimates=None) -> Item:
    """One open action as a plan item. Focus quests and commitments are the user's own markers,
    read from the local week and commitments files and passed in as ids. `estimates` maps
    action ids to the user's own minutes (the local estimates file); it beats the defaults."""
    due = a.get("follow_up_after")
    step = a.get("step_slug") or ""
    return Item(
        action_id=a["id"],
        name=a.get("name") or "",
        url=a.get("url"),
        quest_id=a.get("quest_id"),
        quest_name=a.get("quest_name"),
        due=date.fromisoformat(due[:10]) if due else None,
        step_slug=step,
        commitment=a["id"] in commitment_ids,
        waiting_on=[p.get("name") for p in a.get("people") or [] if p.get("step_slug") == "waiting-on-them"],
        focus=a.get("quest_id") in focus_quest_ids,
        estimate_min=(estimates or {}).get(a["id"]) or (chase_estimate if step == "waiting" else default_estimate),
        outreach_status=a.get("outreach_status"),
        scheduled_for=a.get("scheduled_for"),
    )


def tier(item: Item, today: date) -> int:
    due_now = item.due is not None and item.due <= today
    if item.step_slug == "waiting":
        return 3 if due_now else 5
    if item.commitment and due_now:
        return 0
    if due_now:
        return 1
    if item.commitment:
        return 2
    if item.focus:
        return 4
    return 5


def overdue(items: List[Item], today: date) -> List[dict]:
    """Every action whose date has passed, oldest first. Capacity, stage and queue status
    never filter this list: it is what the user has to decide about."""
    late = sorted((i for i in items if i.due and i.due < today), key=lambda i: (i.due, i.name.lower()))
    return [{**i.to_dict(today), "days_overdue": (today - i.due).days} for i in late]


def plan_day(items: List[Item], today: date, available_min: int) -> DayPlan:
    ranked = sorted(items, key=lambda i: (tier(i, today), i.due or date.max, i.name.lower()))
    chosen, rest, used = [], [], 0
    must = sum(i.estimate_min for i in ranked if tier(i, today) == 0)
    for it in ranked:
        t = tier(it, today)
        waiting_later = it.step_slug == "waiting" and t != 3
        if t == 0:
            chosen.append(it)
            used += it.estimate_min
        elif not waiting_later and not it.not_ready(today) and used + it.estimate_min <= available_min:
            chosen.append(it)
            used += it.estimate_min
        else:
            rest.append(it)
    return DayPlan(today=chosen, not_today=rest, minutes_planned=used, over_capacity=must > available_min)
