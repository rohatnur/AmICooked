from datetime import timedelta, date
from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model
from courses.models import LectureNote
from exams.models import Exam
from .models import WeeklyAvailability, DateOverride, StudyPlan, PlanTask, DailyGoal
from .engine import allocate, CURRENT_RULE, task_page_range

VISIBLE_DAYS = 7
SCENARIO_DAYS = 14
MAX_HORIZON = 366

def capacity_rules(user):
    weekly={x.weekday:(x.capacity,x.minutes) for x in WeeklyAvailability.objects.filter(user=user)}
    overrides={x.date:(x.capacity,x.minutes) for x in DateOverride.objects.filter(user=user)}
    return weekly,overrides

def capacity_functions(user):
    """Read routine rows once; both functions use exactly the same snapshot."""
    weekly,overrides=capacity_rules(user)
    def rule(day):
        return overrides.get(day,weekly.get(day.weekday(),(0,None)))
    return lambda day: rule(day)[0], lambda day: rule(day)[1]

def capacities(user):
    return capacity_functions(user)[0]

def minute_limits(user):
    return capacity_functions(user)[1]

def inputs(user, today=None, priority=None):
    deadlines={}
    for exam in Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).prefetch_related('notes','course__lecture_notes'):
        day=timezone.localtime(exam.exam_datetime).date()
        notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
        for n in notes:
            if n.course_id==exam.course_id: deadlines.setdefault(n.pk,set()).add(day)
    from progress.models import StudySession
    from django.db.models import Max
    recent={row['lecture__course_id']:row['last'].isoformat() for row in StudySession.objects.filter(user=user,lecture__isnull=False).values('lecture__course_id').annotate(last=Max('date'))}
    return [dict(id=n.pk,course_id=n.course_id,course_label=n.course.name,lecture_label=n.title,remaining=100-n.progress,deadlines=sorted(deadlines.get(n.pk,set())),estimated_minutes=n.estimated_minutes,page_count=n.page_count,completed_pages=n.completed_pages,last_studied=recent.get(n.course_id,''),priority=0 if n.course_id==priority else 1) for n in LectureNote.objects.filter(course__user=user,progress__lt=100).select_related('course').order_by('pk')]

def horizon_for(user):
    last=Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).order_by('-exam_datetime').first()
    return min(MAX_HORIZON,max(SCENARIO_DAYS,(timezone.localtime(last.exam_datetime).date()-timezone.localdate()).days if last else 0))

def active_priority(user):
    return StudyPlan.objects.filter(user=user,active=True).values_list('priority_id',flat=True).first()

def _session_minutes(s):
    if s.actual_minutes is not None: return s.actual_minutes
    if s.estimated_minutes is not None: return s.estimated_minutes
    if s.pages_studied is not None and s.total_pages_at_study:
        return (60*s.pages_studied+s.total_pages_at_study-1)//s.total_pages_at_study
    return (60*s.units+99)//100

def study_usage(user, day):
    """A request-local read of today's occupied slots, minutes and work."""
    from progress.models import StudySession
    sessions=list(StudySession.objects.filter(user=user,date=day))
    done=len({(s.lecture_id,) if s.lecture_id is not None else (None,s.course_label,s.lecture_label) for s in sessions})
    return done, sum(_session_minutes(s) for s in sessions), sum(s.units for s in sessions)

def remaining_today(user, capacity):
    today=timezone.localdate()
    done,_,_=study_usage(user,today)
    return max(0,capacity(today)-done)*100

def spent_minutes(user,day):
    return study_usage(user,day)[1]

def planning_state(user, priority=None):
    """Read inputs once for several calculations in one operation only."""
    today=timezone.localdate()
    priority=active_priority(user) if priority is None else priority
    cap,minutes=capacity_functions(user)
    return dict(today=today, notes=inputs(user,today,priority),
                horizon=horizon_for(user), cap=cap, minutes=minutes,
                usage=study_usage(user,today))

def preview(user, capacity=None, priority=None, horizon=None, minutes=None, *, fresh=False, state=None):
    today=timezone.localdate()
    # Ordinary reads show the saved plan, not a new distribution after each
    # completion. Explicit regeneration and scenarios still use the engine.
    if not fresh and capacity is None and priority is None and horizon is None and minutes is None:
        plan=StudyPlan.objects.filter(user=user,active=True).first()
        if (plan and plan.snapshot.get('start')==today.isoformat()
                and plan.snapshot.get('rule')==CURRENT_RULE and 'forecast_tasks' in plan.snapshot):
            completed=set(plan.tasks.filter(completed=True).values_list('date','lecture_id'))
            remaining={pk:100-progress for pk,progress in LectureNote.objects.filter(course__user=user,progress__lt=100).values_list('pk','progress')}
            tasks=[]
            for row in plan.snapshot['forecast_tasks']:
                day=date.fromisoformat(row['date']); key=(day,row['lecture_id'])
                if key in completed or not remaining.get(row['lecture_id']):
                    continue
                amount=min(row['units'],remaining[row['lecture_id']])
                if amount:
                    tasks.append(dict(row,date=day,units=amount,target_progress=100-remaining[row['lecture_id']]+amount))
                    remaining[row['lecture_id']]-=amount
            return tasks,remaining
    state=state if state is not None else planning_state(user,priority)
    today=state['today']
    notes=state['notes']
    horizon=state['horizon'] if horizon is None else max(0,min(MAX_HORIZON,horizon))
    days=[today+timedelta(days=i) for i in range(horizon)]
    base=capacity or state['cap']
    done,spent,_=state['usage']
    today_left=max(0,base(today)-done)*100
    base_minutes=minutes or state['minutes']
    def effective_minutes(day):
        m=base_minutes(day)
        return max(0,m-spent) if m is not None and day==today else m
    # Each distinct note already studied today consumes a full daily slot.
    return allocate(notes,days,lambda day: today_left/100 if day==today else base(day),effective_minutes,rule=CURRENT_RULE)

@transaction.atomic
def generate(user, capacity=None, priority=None, revise_goal=False):
    get_user_model().objects.select_for_update().get(pk=user.pk)
    if priority is None: priority=active_priority(user)
    state=planning_state(user,priority)
    tasks,remaining=preview(user,capacity,priority,fresh=True,state=state)
    today=state['today']; notes={n['id']:n for n in state['notes']}
    cap=capacity or state['cap']; mins=state['minutes']
    done,spent,studied_units=state['usage']
    snapshot={'start':today.isoformat(),'notes':[dict(n,deadlines=[d.isoformat() for d in n['deadlines']]) for n in notes.values()], 'days':[{ 'date':(today+timedelta(days=i)).isoformat(),'capacity':cap(today+timedelta(days=i)),'minutes':mins(today+timedelta(days=i))} for i in range(state["horizon"])], 'rule':CURRENT_RULE,'daily_units':{d.isoformat():sum(t['units'] for t in tasks if t['date']==d) for d in [today+timedelta(days=i) for i in range(state["horizon"])]}}
    snapshot['forecast_tasks']=[dict(t,date=t['date'].isoformat()) for t in tasks]
    snapshot['task_reasons']={f"{t['date'].isoformat()}:{t['lecture_id']}":t['priority_reason'] for t in tasks if t.get('priority_reason')}
    from progress.models import StudySession
    if snapshot['days']:
        snapshot['days'][0]['capacity']=max(0,cap(today)-done)
        if snapshot['days'][0]['minutes'] is not None:
            snapshot['days'][0]['minutes']=max(0,snapshot['days'][0]['minutes']-spent)
    old=StudyPlan.objects.filter(user=user,active=True).first()
    if old:
        start=timezone.localtime(old.created_at).date()
        for i in range(min(MAX_HORIZON,max(0,(today-start).days))):
            d=start+timedelta(days=i)
            planned=old.snapshot.get('daily_units',{}).get(d.isoformat())
            if planned is None:
                planned=sum(old.tasks.filter(date=d).values_list('units',flat=True))
            DailyGoal.objects.get_or_create(user=user,date=d,defaults={'units':planned})
    StudyPlan.objects.filter(user=user,active=True).update(active=False)
    plan=StudyPlan.objects.create(user=user,priority_id=priority or None,snapshot=snapshot)
    records=[]
    for t in tasks:
        if t['date']>=today+timedelta(days=VISIBLE_DAYS): continue
        n=notes[t['lecture_id']]; estimate=n['estimated_minutes']
        interval=task_page_range(n,t['target_progress'],t['units'])
        if estimate and interval:
            estimated=(estimate*interval['pages_to_study']+n['page_count']-1)//n['page_count']
        else:
            estimated=(estimate*t['units']+99)//100 if estimate else None
        records.append(PlanTask(plan=plan,**{k:v for k,v in t.items() if k!='priority_reason'},course_label=n['course_label'],lecture_label=n['lecture_label'],estimated_minutes=estimated))
    PlanTask.objects.bulk_create(records)
    # Explicit revisions can change today’s target; completion never regenerates.
    from progress.models import StudySession
    new_goal=sum(t.units for t in records if t.date==today)+studied_units
    goal,created=DailyGoal.objects.get_or_create(user=user,date=today,defaults={'units':new_goal})
    if not created and goal.units != new_goal and (revise_goal or not done):
        goal.units=new_goal; goal.save(update_fields=['units'])
    prune_history(user)
    from analysis.services import refresh_risks
    refresh_risks(user,tasks)
    return plan,remaining

def prune_history(user):
    keep=list(StudyPlan.objects.filter(user=user).order_by("-active","-pk").values_list("pk",flat=True)[:5])
    StudyPlan.objects.filter(user=user,active=False).exclude(pk__in=keep).delete()

def ensure_current(user):
    plan=StudyPlan.objects.filter(user=user,active=True).first()
    # A new day naturally replans missed work; explicit changes also regenerate.
    if plan and (timezone.localtime(plan.created_at).date()!=timezone.localdate() or plan.snapshot.get("rule")!=CURRENT_RULE):
        plan,_=generate(user)
    return plan
