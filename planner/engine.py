"""Pure scheduling logic. One lecture is 100 units, one unit is one percentage point."""
from datetime import timedelta


def allocate(notes, days, capacity, minutes=None, rule="1.6"):
    """Return a deterministic plan, remaining work, and never exceed daily budgets.

    Exam day is excluded from preparation for that exam. Once a deadline passes,
    an unfinished note can return to normal study or serve a later exam.
    Optional estimated minutes are charged proportionally, rounded up.
    """
    if rule == "1.6":
        notes, days = list(notes), list(days)
        tasks, remaining = balanced_allocate(notes, days, capacity, minutes, modern=True, strict_slots=True, paced=True)
        # Pacing must never sacrifice feasibility. If the paced run has a
        # deadline or horizon gap, compare against the exact previous 1.5
        # engine. Use that work-conserving run only if it fits more work or
        # protects an individual exam note deadline better.
        gaps = deadline_gaps(notes, tasks)
        if any(remaining.values()) or any(gaps.values()):
            reference, ref_remaining = balanced_allocate(notes, days, capacity, minutes, modern=True, strict_slots=True)
            ref_gaps = deadline_gaps(notes, reference)
            if sum(ref_remaining.values()) < sum(remaining.values()) or any(ref_gaps[k] < gap for k,gap in gaps.items()):
                return reference, ref_remaining
        return tasks, remaining
    if rule in ("1.3", "1.4", "1.5"):
        return balanced_allocate(notes, days, capacity, minutes, modern=rule != "1.3", strict_slots=rule == "1.5")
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
        urgent = sorted((n for n in eligible if next_deadline(n)), key=lambda n: (n.get('priority',1), next_deadline(n), (remaining[n['id']]==100 if rule != '1.0' else False), n.get('course_id',0), n['id']))
        normal = sorted((n for n in eligible if not next_deadline(n) and day not in n.get('deadlines', [])), key=lambda n: (n.get('priority',1), (remaining[n['id']]==100 if rule != '1.0' else False), n.get('course_id',0), n['id']))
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
        # Keep historical simulations reproducible. New plans prefer complete notes
        # and only reserve normal study if urgent work can fit in the spare budget.
        if rule != "1.2" and urgent and normal and budget >= 200:
            if rule == "1.0":
                take(normal[0], min(100, budget // 4))
            elif sum(remaining[n["id"]] for n in urgent) <= budget - min(100,remaining[normal[0]["id"]]):
                take(normal[0], min(100, budget - 100))
        ordered = sorted(urgent + normal, key=lambda n: n.get("priority",1))
        if rule == "1.2":
            # Finish a note before starting another when priorities are equal.
            # A small leftover may be used on another partial note, or urgent work;
            # do not start a fresh normal note just to fill a tiny spare budget.
            # Keep a course together within the same priority and deadline tier.
            def tier(n):
                return (n.get('priority',1), next_deadline(n) or day.max)
            ordered.sort(key=lambda n: (tier(n), remaining[n['id']]==100, n.get('course_id',0), n['id']))
            for n in ordered:
                if budget <= 0: break
                if tasks and tasks[-1]['date']==day and budget<50 and remaining[n['id']]==100 and not next_deadline(n):
                    continue
                take(n,budget)
        else:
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


RISK_RULE = "3.0"


def risk_factors(note_count, remaining, assigned, free_units, rule=RISK_RULE):
    from math import ceil

    if not note_count:
        return {
            'score': None,
            'incomplete': 0,
            'pressure': 0,
            'competition': 0,
            'remaining': 0,
            'unplanned': 0,
            'scope_gap_percent': 0,
            'risk_floor': 0
        }

    remaining = max(0, min(note_count * 100, remaining))
    assigned = max(0, min(remaining, assigned))
    gap = max(0, remaining - assigned)

    p = remaining / note_count
    t = 100 * gap / remaining if remaining else 0
    c = 100 * max(
        0, min(remaining, free_units) - assigned
    ) / remaining if remaining else 0

    if rule == '1.0':
        return {
            'score': round(.50*p + .35*t + .15*c),
            'incomplete': round(p),
            'pressure': round(t),
            'competition': round(c),
            'remaining': remaining,
            'unplanned': gap
        }

    isolated = max(assigned, min(remaining, free_units))
    t = 100 * (remaining - isolated) / remaining if remaining else 0
    c = 100 * (isolated - assigned) / remaining if remaining else 0

    scope_gap = ceil(gap / note_count)
    floor = min(100, 50 + scope_gap) if gap else 0

    if rule == '2.0':
        score = max(floor, round(.50*p + .35*t + .15*c))
    else:
        score = max(
            floor,
            round(.30*p + .60*(gap/note_count) + .10*c)
        )

    return {
        'score': score,
        'incomplete': round(p),
        'pressure': round(t),
        'competition': round(c),
        'remaining': remaining,
        'unplanned': gap,
        'scope_gap_percent': scope_gap,
        'risk_floor': floor
    }


CURRENT_RULE = '1.6'


def deadline_gaps(notes, tasks):
    """Per-note deadline deficits, including shared notes and partial work."""
    from collections import defaultdict
    by_note=defaultdict(list)
    for task in tasks:
        by_note[task['lecture_id']].append(task)
    return {(n['id'], deadline): max(0, n['remaining']-sum(t['units'] for t in by_note[n['id']] if t['date']<deadline))
            for n in notes for deadline in n.get('deadlines', [n['deadline']] if n.get('deadline') else [])}


def task_page_range(note, target, units):
    """Page interval for a planned task. Percent-only notes return None.

    The completion endpoint uses the same ceiling conversion for target pages.
    For the initial segment, use the exact saved completed-page count.
    """
    pages = note.get('page_count')
    if not pages:
        return None
    start = target - units
    previous = (start * pages + 99) // 100
    if start == 100 - note.get('remaining', 100):
        if pages > 100 and 'completed_pages' not in note:
            return None  # Historical snapshots did not store exact starting pages.
        previous = note.get('completed_pages', previous)
    end = min(pages, (target * pages + 99) // 100)
    if end <= previous:
        return None
    return {'first_page': previous + 1, 'last_page': end, 'pages_to_study': end - previous}


def balanced_allocate(notes, days, capacity, minutes=None, modern=False, strict_slots=False, paced=False):
    """Deadline-aware, work-conserving when necessary, balanced otherwise.

    A forward earliest-deadline feasibility forecast protects exam work before
    spending spare capacity on ordinary study. Forecasts share the same daily
    unit/minute budgets and page granularity as the actual schedule. Among
    ordinary courses, rotate by last study day, then finish partial notes.
    No fresh ordinary note is split merely to use a small leftover.
    """
    days = list(days)
    rem = {n['id']: n['remaining'] for n in notes}
    caps = [max(0, int(capacity(d))*100 if strict_slots else round(capacity(d)*100)) for d in days]
    times = [minutes(d) if minutes else None for d in days]
    deadlines = {n['id']: sorted(set(n.get('deadlines', [n['deadline']] if n.get('deadline') else []))) for n in notes}
    tasks = []
    last = {}
    for n in notes:
        # Optional ISO date of most recent actual work, stable in snapshots.
        value = n.get('last_studied') or ''
        c = n.get('course_id', 0)
        last[c] = max(last.get(c, ''), value)

    # Bounded, immutable per-call lookup: forecasts ask the same question.
    from functools import lru_cache
    deadline_sets={pk:set(values) for pk,values in deadlines.items()}
    @lru_cache(maxsize=8192)
    def next_due(pk,day):
        return next((d for d in deadlines[pk] if d > day),None)
    def due(n, day):
        return next_due(n['id'],day)

    def estimate_for(n):
        # Missing duration must not bypass a configured minute limit.
        return n.get('estimated_minutes') or (n.get('fallback_minutes', 60) if modern else 0)

    import re
    sequences={n['id']:tuple((0,int(x)) if x.isdigit() else (1,x.casefold()) for x in re.split(r'(\d+)',n.get('lecture_label',''))) for n in notes} if modern else {}
    def sequence(n):
        return sequences.get(n['id'],())

    def fit(n, left, budget, time):
        amount = min(left, budget)
        estimate = estimate_for(n)
        if time is not None and estimate and not (modern and n.get('page_count')):
            amount = min(amount, max(0, time * 100 // estimate))
        if time == 0:
            return 0
        pages = n.get('page_count')
        if pages and amount:
            previous = 100 - left
            target = previous + amount
            # Greatest achievable percentage at or below the requested target.
            page = min(pages, ((target + 1) * pages - 1) // 100)
            amount = max(0, page * 100 // pages - previous)
            if modern and time is not None:
                # Binary search the exact achievable page boundary, rather than
                # using rounded percentages to estimate elapsed time.
                low, high = 0, amount
                while low < high:
                    middle = (low + high + 1) // 2
                    if cost(n, middle, left) <= time:
                        low = middle
                    else:
                        high = middle - 1
                target = previous + low
                page = min(pages, ((target + 1) * pages - 1) // 100)
                amount = max(0, page * 100 // pages - previous)
        return amount

    def cost(n, amount, left=None):
        estimate = estimate_for(n)
        if not amount:
            return 0
        if modern and n.get('page_count') and left is not None:
            interval=task_page_range(n, 100-left+amount, amount)
            if interval:
                return (estimate*interval['pages_to_study']+n['page_count']-1)//n['page_count']
        return (estimate * amount + 99) // 100

    def charge(amount):
        return 100 if strict_slots and amount else amount

    def demand_units(group, left):
        return sum(charge(left[n['id']]) for n in group)

    forecast_cache={}
    note_ids=tuple(rem)
    def forecast(index, left, budget, time):
        """Reuse exact forecasts within the current day's allocations."""
        key=(index,tuple(left[pk] for pk in note_ids),budget,time)
        if key not in forecast_cache:
            if len(forecast_cache)>=128:
                forecast_cache.clear()
            forecast_cache[key]=forecast_uncached(index,left,budget,time)
        return forecast_cache[key]

    def forecast_uncached(index, left, budget, time):
        """Remaining exam units at each deadline under EDF, excluding exam day.

        Track individual deadline groups so a later exam cannot hide a gap
        in an earlier one. Shared notes are allocated just once.
        """
        work = left.copy()
        day = days[index]
        groups = sorted({d for n in notes if work[n['id']] for d in deadlines[n['id']] if d > day})
        gaps = {}
        for j in range(index, len(days)):
            d = days[j]
            if groups and d >= groups[-1]:
                break
            for deadline in groups:
                if deadline <= d and deadline not in gaps:
                    gaps[deadline] = sum(work[n['id']] for n in notes if deadline in deadlines[n['id']])
            b, m = (budget, time) if j == index else (caps[j], times[j])
            if not b or m == 0:
                continue
            candidates = [n for n in notes if work[n['id']] and due(n,d) and d not in deadline_sets[n['id']]]
            candidates.sort(key=lambda n: (due(n,d), work[n['id']], n['id']))
            for n in candidates:
                if not b or m == 0:
                    break
                a = fit(n, work[n['id']], b, m)
                if a:
                    if m is not None:
                        m -= cost(n,a,work[n['id']])
                    work[n['id']] -= a
                    b -= charge(a)
        for deadline in groups:
            if deadline not in gaps:
                gaps[deadline] = sum(work[n['id']] for n in notes if deadline in deadlines[n['id']])
        return gaps

    def daily_target(index):
        # Spread outstanding work across the current seven-day planning window.
        # Recompute as work is assigned; low-capacity and rest days cannot be
        # counted as interchangeable unlimited study days.
        if not paced:
            return caps[index]
        end = min(len(days), (index // 7 + 1) * 7)
        available = [caps[j] // 100 for j in range(index, end)
                     if caps[j] > 0 and times[j] != 0]
        if not available:
            return 0
        demand = sum(bool(rem[n['id']]) for n in notes)
        # A time-sliced note may consume multiple slots. Account for this
        # conservatively without imposing a minute limit on unlimited days.
        if all(times[j] is not None for j in range(index, end) if caps[j] > 0 and times[j] != 0):
            largest = max(times[j] for j in range(index, end) if caps[j] > 0 and times[j] != 0)
            demand = sum(max(1, (cost(n,rem[n['id']],rem[n['id']])+largest-1)//largest)
                         for n in notes if rem[n['id']])
        # Water-fill: a low-capacity day does not force work into an
        # unavailable slot. If work exceeds the week, use the full capacity.
        target = 1
        while target < max(available) and sum(min(x,target) for x in available) < demand:
            target += 1
        return min(caps[index], target * 100)

    for i, day in enumerate(days):
        forecast_cache.clear()
        budget, time = caps[i], times[i]
        if not budget or time == 0:
            continue
        studied = set()
        day_exam = 0
        day_normal = 0
        current_course = None
        target_budget = daily_target(i)
        while budget and time != 0:
            if paced and caps[i]-budget >= target_budget:
                # Stop at the balanced target unless doing so would worsen
                # an exam deadline relative to using today's full remaining
                # capacity. Keep the original V8 EDF feasibility guard.
                baseline_now = forecast(i, rem, budget, time)
                deferred = forecast(i, rem, 0, time)
                if not any(deferred.get(d,0)>gap for d,gap in baseline_now.items()):
                    break
            eligible = [n for n in notes if rem[n['id']] and n['id'] not in studied and day not in deadline_sets[n['id']] and fit(n,rem[n['id']],budget,time)]
            exams = [n for n in eligible if due(n,day)]
            regular = [n for n in eligible if not due(n,day)]
            if not eligible:
                break
            # Peak cumulative pressure, counting shared notes only once at
            # their earliest deadline. Time limits also influence the pace.
            all_exam = [n for n in notes if rem[n['id']] and due(n,day)]
            pressure = 0.0
            for deadline in sorted({due(n,day) for n in all_exam}):
                group = [n for n in all_exam if due(n,day) <= deadline]
                slots = [j for j in range(i,len(days)) if days[j] < deadline]
                avail = sum(budget if j==i else caps[j] for j in slots)
                demand = demand_units(group, rem)
                pressure = max(pressure, demand / max(1,avail))
                limits = [time if j==i else times[j] for j in slots if (budget if j==i else caps[j])>0]
                if limits and all(m is not None for m in limits):
                    demand_minutes = sum(cost(n,rem[n['id']],rem[n['id']]) for n in group)
                    pressure = max(pressure, demand_minutes/max(1,sum(limits)))
            # A target share, not a rigid quota. For low pressure the first
            # regular task is preferred; deadline feasibility can override it.
            share = min(1.0, pressure)
            prefer_exam = bool(exams) and (not regular or share >= 0.75 or day_exam < share*(day_exam+day_normal))
            if exams and regular and not (day_exam+day_normal):
                prefer_exam = share >= 0.5
            urgency_by_deadline={}
            def exam_key(n):
                if modern:
                    deadline = due(n,day)
                    # All notes with the same deadline share precisely the same
                    # demand/capacity ratio during this sorting operation.
                    if deadline not in urgency_by_deadline:
                        group = [x for x in all_exam if due(x,day) <= deadline]
                        slots = [j for j in range(i,len(days)) if days[j] < deadline]
                        available = sum(budget if j==i else caps[j] for j in slots)
                        urgency = demand_units(group, rem) / max(1,available)
                        limits = [time if j==i else times[j] for j in slots if (budget if j==i else caps[j])>0]
                        if limits and all(m is not None for m in limits):
                            urgency=max(urgency,sum(cost(x,rem[x['id']],rem[x['id']]) for x in group)/max(1,sum(limits)))
                        urgency_by_deadline[deadline]=urgency
                    return (n.get('priority',1), -urgency_by_deadline[deadline], rem[n['id']]==100, deadline, n.get('course_id',0)!=current_course, sequence(n), n['id'])
                return (due(n,day), rem[n['id']]==100, n.get('priority',1), n.get('course_id',0)!=current_course, n['id'])
            def regular_key(n):
                course=n.get('course_id',0)
                seen=last.get(course,'')
                # A small preference bonus, never absolute starvation priority.
                age=(day-day.fromisoformat(seen)).days if seen else 10000
                return (-(age+3*(n.get('priority',1)==0)), rem[n['id']]==100, course!=current_course, sequence(n), course,n['id']) if modern else (rem[n['id']]==100, course!=current_course, -(age+2*(n.get('priority',1)==0)), course,n['id'])
            exams.sort(key=exam_key)
            regular.sort(key=regular_key)
            # Fit whole remaining notes before starting a new partial one.
            regular = [n for n in regular if fit(n,rem[n['id']],budget,time)==rem[n['id']] or not studied]
            regular.sort(key=lambda n: (fit(n,rem[n['id']],budget,time)!=rem[n['id']],regular_key(n)))
            order = (exams+regular) if prefer_exam else (regular+exams)
            if not order:
                break
            baseline = forecast(i,rem,budget,time) if all_exam and (regular or modern and len(exams)>1) else {}
            chosen = None
            preferred_blocked = False
            for n in order:
                a=fit(n,rem[n['id']],budget,time)
                if baseline:
                    after=rem.copy(); after[n['id']]-=a
                    gaps=forecast(i,after,budget-charge(a),None if time is None else time-cost(n,a,rem[n['id']]))
                    if any(gaps.get(d,0)>gap for d,gap in baseline.items()):
                        if modern and n.get("priority",1)==0:
                            preferred_blocked=True
                        continue
                chosen=(n,a); break
            # EDF can be imperfect with discrete pages and minute limits. If
            # every alternative worsens its forecast, use earliest deadline.
            if chosen is None:
                if not exams:
                    break
                n=min(exams,key=lambda x:(due(x,day),rem[x['id']],x['id'])) if modern else exams[0]; chosen=(n,fit(n,rem[n['id']],budget,time))
            n,a=chosen
            if time is not None: time-=cost(n,a,rem[n['id']])
            rem[n['id']]-=a; budget-=charge(a)
            task=dict(lecture_id=n['id'],date=day,units=a,target_progress=100-rem[n['id']])
            if modern and preferred_blocked and n.get('priority',1)!=0 and due(n,day):
                task['priority_reason']='deadline_protection'
            tasks.append(task)
            studied.add(n['id']); current_course=n.get('course_id',0); last[current_course]=day.isoformat()
            if due(n,day): day_exam+=a
            else: day_normal+=a
    return tasks,rem
