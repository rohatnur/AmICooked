from django.utils import timezone
from datetime import timedelta
from planner.services import preview,capacities,MAX_HORIZON,remaining_today
from planner.engine import risk_factors

def evaluate(exam, tasks=None, capacity=None):
    notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
    notes=[n for n in notes if n.course_id==exam.course_id]
    remaining=sum(100-n.progress for n in notes)
    today=timezone.localdate(); deadline=timezone.localtime(exam.exam_datetime).date()
    days=max(0,(deadline-today).days)
    cap=capacity or capacities(exam.course.user)
    if tasks is None: tasks,_=preview(exam.course.user,horizon=min(MAX_HORIZON,days))
    ids={n.pk for n in notes}
    assigned=sum(t['units'] for t in tasks if t['lecture_id'] in ids and t['date']<deadline)
    free=sum(cap(today+timedelta(days=i))*100 for i in range(min(MAX_HORIZON,days)))
    if days: free-=cap(today)*100-remaining_today(exam.course.user,cap)
    result=risk_factors(len(notes),remaining,assigned,max(0,free))
    result.update(days=days,count=len(notes),assigned=min(remaining,assigned),free=max(0,free),past=exam.exam_datetime<=timezone.now(),rule='1.0')
    if result['past']: result['score']=None
    return result
