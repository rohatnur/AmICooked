from collections import defaultdict
from django.utils import timezone
from .models import StudySession
from planner.models import DailyGoal

def record_progress(lecture,previous):
    delta=lecture.progress-previous
    if delta>0:
        return StudySession.objects.create(user=lecture.course.user,lecture=lecture,course_label=lecture.course.name,lecture_label=lecture.title,date=timezone.localdate(),units=delta,estimated_minutes=(lecture.estimated_minutes*delta+99)//100 if lecture.estimated_minutes else None)
    return None

def reality(user):
    today=timezone.localdate()
    totals=defaultdict(int)
    for session in StudySession.objects.filter(user=user): totals[session.date]+=session.units
    goals=list(DailyGoal.objects.filter(user=user,date__lt=today,units__gt=0).order_by('-date')[:7])
    rows=[{'date':g.date,'planned':g.units/100,'actual':totals[g.date]/100} for g in goals]
    suggestion=round(sum(totals[g.date] for g in goals)/len(goals)/100,1) if len(goals)>=3 else None
    return rows,suggestion
