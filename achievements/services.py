from datetime import timedelta
from django.utils import timezone
from .models import Achievement,UserAchievement
from courses.models import LectureNote
from progress.models import StudySession
from analysis.models import Analysis
from planner.models import DailyGoal
from exams.models import Exam
from django.utils.translation import gettext_lazy as _
BADGES=[('first',_('First Step'),_('Complete your first lecture.')),('slayer',_('Slide Slayer'),_('Complete 10 distinct lectures.')),('comeback',_('Academic Comeback'),_('Lower the saved risk of one exam by 20 points.')),('streak',_('Unstoppable'),_('Meet your goal on 7 study days in a row.')),('survivor',_('Academic Survivor'),_('Complete all notes for an exam before it starts.')),('legend',_('Last-Minute Legend'),_('Meet your study goal the day before an exam.'))]

def day_totals(user):
    totals={}
    for day,units in StudySession.objects.filter(user=user).values_list('date','units'):
        totals[day]=totals.get(day,0)+units
    return totals

def streak(user):
    totals=day_totals(user); today=timezone.localdate(); count=0
    goals=DailyGoal.objects.filter(user=user,date__lte=today).order_by('-date')
    for g in goals:
        if not g.units: continue
        if g.date==today and totals.get(g.date,0)<g.units: continue
        if totals.get(g.date,0)<g.units: break
        count+=1
    return count

def refresh_badges(user):
    count=LectureNote.objects.filter(course__user=user,progress=100).count()
    high={}; comeback=False
    for a in Analysis.objects.filter(user=user,exam__isnull=False).order_by('created_at','pk'):
        key=(a.exam_id,a.rule_version)
        if high.get(key,a.score)-a.score>=20: comeback=True
        high[key]=max(high.get(key,0),a.score)
    survivor=False; legend=False; totals=day_totals(user)
    goals=dict(DailyGoal.objects.filter(user=user).values_list('date','units'))
    for e in Exam.objects.filter(course__user=user).prefetch_related('notes','course__lecture_notes'):
        notes=list(e.notes.all()) or list(e.course.lecture_notes.all())
        if notes and all(n.progress==100 and n.completed_at and n.completed_at<e.exam_datetime for n in notes): survivor=True
        previous=timezone.localtime(e.exam_datetime).date()-timedelta(days=1)
        if goals.get(previous,0)>0 and totals.get(previous,0)>=goals[previous]: legend=True
    conditions=[count>=1,count>=10,comeback,streak(user)>=7,survivor,legend]
    for (key,name,_description),earned in zip(BADGES,conditions):
        if earned:
            badge,_=Achievement.objects.get_or_create(key=key,defaults={'name':str(name)}); UserAchievement.objects.get_or_create(user=user,achievement=badge)
