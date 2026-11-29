from collections import defaultdict
from django.utils import timezone
from .models import StudySession
from planner.models import DailyGoal

def record_progress(lecture,previous,previous_pages=None,previous_page_count=None):
    delta=max(0,lecture.progress-previous)
    pages=None
    if lecture.page_count and previous_pages is not None and previous_page_count==lecture.page_count:
        pages=max(0,lecture.completed_pages-previous_pages)
    if delta or pages:
        estimate=lecture.estimated_minutes
        if estimate and pages is not None:
            estimate=(estimate*pages+lecture.page_count-1)//lecture.page_count
        elif estimate:
            estimate=(estimate*delta+99)//100
        return StudySession.objects.create(user=lecture.course.user,lecture=lecture,course_label=lecture.course.name,lecture_label=lecture.title,date=timezone.localdate(),units=delta,pages_studied=pages,total_pages_at_study=lecture.page_count if pages is not None else None,estimated_minutes=estimate)
    return None

def reality(user):
    today=timezone.localdate()
    totals=defaultdict(int)
    goals=list(DailyGoal.objects.filter(user=user,date__lt=today,units__gt=0).order_by('-date')[:7])
    from django.db.models import Sum
    for row in StudySession.objects.filter(user=user,date__in=[g.date for g in goals]).values("date").annotate(total=Sum("units")):
        totals[row["date"]]=row["total"]
    rows=[{'date':g.date,'planned':g.units/100,'actual':totals[g.date]/100} for g in goals]
    suggestion=round(sum(totals[g.date] for g in goals)/len(goals)/100,1) if len(goals)>=3 else None
    return rows,suggestion
