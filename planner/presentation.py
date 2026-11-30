"""Shared page-aware presentation of tasks without changing stored progress units."""
from .engine import task_page_range


def describe_task(task, note):
    """Decorate a task dictionary (preview) or PlanTask (stored plan)."""
    is_dict = isinstance(task, dict)
    target = task['target_progress'] if is_dict else task.target_progress
    units = task['units'] if is_dict else task.units
    values = {'start_progress': target - units, 'page_range': task_page_range(note, target, units) if note else None}
    if is_dict:
        task.update(values)
    else:
        for key, value in values.items():
            setattr(task, key, value)
    return task


def describe_stored_tasks(tasks, plan):
    notes = {n['id']: n for n in plan.snapshot.get('notes', [])} if plan else {}
    for task in tasks:
        describe_task(task, notes.get(task.lecture_id))
        task.priority_reason=plan.snapshot.get('task_reasons',{}).get(f'{task.date.isoformat()}:{task.lecture_id}') if plan else None
    return tasks


def group_completed_sessions(sessions):
    """Group same-day work for display only; never change StudySession rows."""
    from copy import copy
    grouped = {}
    for session in sessions:
        # A removed lecture no longer has a reliable identity. Do not merge
        # different deleted notes just because they had the same title.
        key=(session.date, session.lecture_id) if session.lecture_id is not None else (session.date, None, session.pk)
        current=grouped.get(key)
        if current is None:
            grouped[key]=copy(session)
            continue
        current.units += session.units
        if (current.pages_studied is not None and session.pages_studied is not None
                and current.total_pages_at_study==session.total_pages_at_study):
            current.pages_studied += session.pages_studied
        else:
            # A change in note format/page count makes page totals incomparable.
            current.pages_studied = None
    return list(grouped.values())


def calendar_rows(tasks, sessions):
    """Keep planned task order, replacing a completed row with its daily total."""
    by_note={s.lecture_id:s for s in sessions if s.lecture_id is not None}
    completed_ids={t.lecture_id for t in tasks if t.completed and t.lecture_id in by_note}
    rows=[{'session':s} for s in sessions if s.lecture_id not in completed_ids]
    emitted=set()
    for task in tasks:
        if task.completed and task.lecture_id in completed_ids:
            if task.lecture_id not in emitted:
                rows.append({'session':by_note[task.lecture_id]})
                emitted.add(task.lecture_id)
        else:
            rows.append({'task':task})
    return rows
