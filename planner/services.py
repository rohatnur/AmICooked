from datetime import timedelta, date
from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model
from courses.models import LectureNote
from exams.models import Exam
from .models import WeeklyAvailability, DateOverride, StudyPlan, PlanTask, DailyGoal
from .engine import allocate

VISIBLE_DAYS = 7
SCENARIO_DAYS = 14
MAX_HORIZON = 366

def capacity_rules(user):
    weekly={x.weekday:(x.capacity,x.minutes) for x in WeeklyAvailability.objects.filter(user=user)}
    overrides={x.date:(x.capacity,x.minutes) for x in DateOverride.objects.filter(user=user)}
    return weekly,overrides

def capacities(user):
    weekly,overrides=capacity_rules(user)
    return lambda day: overrides.get(day,weekly.get(day.weekday(),(0,None)))[0]

def minute_limits(user):
    weekly,overrides=capacity_rules(user)
    return lambda day: overrides.get(day,weekly.get(day.weekday(),(0,None)))[1]

def inputs(user, today=None, priority=None):
    deadlines={}
    for exam in Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).prefetch_related('notes','course__lecture_notes'):
        day=timezone.localtime(exam.exam_datetime).date()
        notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
        for n in notes:
            if n.course_id==exam.course_id: deadlines.setdefault(n.pk,set()).add(day)
    return [dict(id=n.pk,course_id=n.course_id,course_label=n.course.name,lecture_label=n.title,remaining=100-n.progress,deadlines=sorted(deadlines.get(n.pk,set())),estimated_minutes=n.estimated_minutes,page_count=n.page_count,priority=0 if n.course_id==priority else 1) for n in LectureNote.objects.filter(course__user=user,progress__lt=100).select_related('course').order_by('pk')]

def horizon_for(user):
    last=Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).order_by('-exam_datetime').first()
    return min(MAX_HORIZON,max(SCENARIO_DAYS,(timezone.localtime(last.exam_datetime).date()-timezone.localdate()).days if last else 0))

def active_priority(user):
    return StudyPlan.objects.filter(user=user,active=True).values_list('priority_id',flat=True).first()

def remaining_today(user, capacity):
    from progress.models import StudySession
    today=timezone.localdate()
    done=sum(StudySession.objects.filter(user=user,date=today).values_list('units',flat=True))
    # The pure allocator accepts integer lecture limits by default, with exact
    # partial units provided through its separate units callback below.
    return max(0,capacity(today)*100-done)

def preview(user, capacity=None, priority=None, horizon=None, minutes=None):
    today=timezone.localdate(); priority=active_priority(user) if priority is None else priority
    notes=inputs(user,today,priority); horizon=horizon_for(user) if horizon is None else max(0,min(MAX_HORIZON,horizon))
    days=[today+timedelta(days=i) for i in range(horizon)]
    base=capacity or capacities(user); today_left=remaining_today(user,base)
    from progress.models import StudySession
    spent=sum(StudySession.objects.filter(user=user,date=today,actual_minutes__isnull=False).values_list('actual_minutes',flat=True))
    base_minutes=minutes or minute_limits(user)
    def effective_minutes(day):
        m=base_minutes(day)
        return max(0,m-spent) if m is not None and day==today else m
    # The allocator receives units, not rounded-down lecture counts.
    return allocate(notes,days,lambda day: today_left/100 if day==today else base(day),effective_minutes)

@transaction.atomic
def generate(user, capacity=None, priority=None):
    get_user_model().objects.select_for_update().get(pk=user.pk)
    if priority is None: priority=active_priority(user)
    tasks,remaining=preview(user,capacity,priority)
    today=timezone.localdate(); notes={n['id']:n for n in inputs(user,priority=priority)}
    cap=capacity or capacities(user); mins=minute_limits(user)
    snapshot={'start':today.isoformat(),'notes':[dict(n,deadlines=[d.isoformat() for d in n['deadlines']]) for n in notes.values()], 'days':[{ 'date':(today+timedelta(days=i)).isoformat(),'capacity':cap(today+timedelta(days=i)),'minutes':mins(today+timedelta(days=i))} for i in range(horizon_for(user))], 'rule':'1.0','daily_units':{d.isoformat():sum(t['units'] for t in tasks if t['date']==d) for d in [today+timedelta(days=i) for i in range(horizon_for(user))]}}
    from progress.models import StudySession
    if snapshot['days']:
        snapshot['days'][0]['capacity']=remaining_today(user,cap)/100
        if snapshot['days'][0]['minutes'] is not None:
            spent=sum(StudySession.objects.filter(user=user,date=today,actual_minutes__isnull=False).values_list('actual_minutes',flat=True))
            snapshot['days'][0]['minutes']=max(0,snapshot['days'][0]['minutes']-spent)
    old=StudyPlan.objects.filter(user=user,active=True).first()
    if old:
        start=timezone.localtime(old.created_at).date()
        for i in range(min(MAX_HORIZON,max(0,(today-start).days))):
            d=start+timedelta(days=i)
            planned=old.snapshot.get('daily_units',{}).get(d.isoformat(),sum(old.tasks.filter(date=d).values_list('units',flat=True)))
            DailyGoal.objects.get_or_create(user=user,date=d,defaults={'units':planned})
    StudyPlan.objects.filter(user=user,active=True).update(active=False)
    plan=StudyPlan.objects.create(user=user,priority_id=priority or None,snapshot=snapshot)
    records=[]
    for t in tasks:
        if t['date']>=today+timedelta(days=VISIBLE_DAYS): continue
        n=notes[t['lecture_id']]; estimate=n['estimated_minutes']
        records.append(PlanTask(plan=plan,**t,course_label=n['course_label'],lecture_label=n['lecture_label'],estimated_minutes=(estimate*t['units']+99)//100 if estimate else None))
    PlanTask.objects.bulk_create(records)
    # Freeze today's goal, never rewrite past days. Preserve goals on replan.
    from progress.models import StudySession
    new_goal=sum(t.units for t in records if t.date==today)
    goal,created=DailyGoal.objects.get_or_create(user=user,date=today,defaults={'units':new_goal})
    if not created and not StudySession.objects.filter(user=user,date=today).exists():
        goal.units=new_goal; goal.save(update_fields=['units'])
    return plan,remaining

def ensure_current(user):
    plan=StudyPlan.objects.filter(user=user,active=True).first()
    # A new day naturally replans missed work; explicit changes also regenerate.
    if plan and timezone.localtime(plan.created_at).date()!=timezone.localdate():
        plan,_=generate(user)
    return plan
