"""Pure scheduling logic. One lecture is 100 units, one unit is one percentage point."""
from datetime import timedelta


def allocate(notes, days, capacity, minutes=None):
    """Return a deterministic plan, remaining work, and never exceed daily budgets.

    Exam day is excluded from preparation for that exam. Once a deadline passes,
    an unfinished note can return to normal study or serve a later exam.
    Optional estimated minutes are charged proportionally, rounded up.
    """
    remaining = {n['id']: n['remaining'] for n in notes}
    tasks = []
    for day in days:
        budget = max(0, round(capacity(day) * 100))
        time_budget = minutes(day) if minutes else None
        if time_budget == 0: continue
        eligible = [n for n in notes if remaining[n['id']] > 0]
        def next_deadline(n):
            deadlines = n.get('deadlines', [n['deadline']] if n.get('deadline') else [])
            return min((d for d in deadlines if d > day), default=None)
        urgent = sorted((n for n in eligible if next_deadline(n)), key=lambda n: (n.get('priority',1), next_deadline(n), n.get('course_id',0), n['id']))
        normal = sorted((n for n in eligible if not next_deadline(n) and day not in n.get('deadlines', [])), key=lambda n: (n.get('priority',1), n.get('course_id',0), n['id']))
        def take(n, limit):
            nonlocal budget, time_budget
            amount = min(budget, limit, remaining[n['id']])
            estimate = n.get('estimated_minutes')
            if time_budget is not None and estimate:
                amount = min(amount, max(0, time_budget * 100 // estimate))
            # A page-based task must end at an achievable progress value.
            pages = n.get('page_count')
            if pages and amount:
                previous = 100 - remaining[n['id']]
                target = previous + amount
                actual = ((target * pages + 99) // 100) * 100 // pages
                if actual > target:
                    actual = (target * pages // 100) * 100 // pages
                amount = max(0, actual - previous)
            if amount:
                remaining[n['id']] -= amount
                budget -= amount
                if time_budget is not None and estimate:
                    time_budget -= (estimate * amount + 99) // 100
                tasks.append(dict(lecture_id=n['id'], date=day, units=amount, target_progress=100-remaining[n['id']]))
        # Reserve up to one quarter of a day for ordinary work when there is room.
        if urgent and normal and budget >= 200:
            take(normal[0], min(100, budget // 4))
        ordered = sorted(urgent + normal, key=lambda n: n.get("priority",1))
        for n in ordered:
            if budget <= 0: break
            take(n, budget)
    combined = {}
    for task in tasks:
        key=(task["date"],task["lecture_id"])
        if key in combined:
            combined[key]["units"] += task["units"]
            combined[key]["target_progress"] = task["target_progress"]
        else: combined[key] = task
    return list(combined.values()), remaining


def risk_factors(note_count, remaining, assigned, free_units):
    """Units are integer percentage points. Implements the design report formula."""
    if not note_count:
        return {'score':None,'incomplete':0,'pressure':0,'competition':0,'remaining':0,'unplanned':0}
    assigned = max(0, min(remaining, assigned))
    gap = max(0, remaining-assigned)
    p = remaining/note_count
    t = 100*gap/remaining if remaining else 0
    c = 100*max(0,min(remaining,free_units)-assigned)/remaining if remaining else 0
    return {'score':round(.50*p+.35*t+.15*c),'incomplete':round(p),'pressure':round(t),'competition':round(c),'remaining':remaining,'unplanned':gap}
