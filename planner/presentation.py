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
