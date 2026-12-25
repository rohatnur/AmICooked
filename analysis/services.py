from django.utils import timezone
from datetime import timedelta
from planner.services import preview,capacities,minute_limits,MAX_HORIZON,study_usage,capacity_functions,planning_state
from planner.engine import risk_factors,allocate,CURRENT_RULE,RISK_RULE

def risk_context(user, capacity=None, minutes=None, *, usage=None):
    today=timezone.localdate()
    if capacity is None or minutes is None:
        base,limits=capacity_functions(user)
        capacity=capacity or base
        minutes=minutes or limits
    done,spent,_=usage if usage is not None else study_usage(user,today)
    return today, capacity, minutes, done, spent

def evaluate(exam, tasks=None, capacity=None, minutes=None, *, context=None):
    if context is None:
        user=exam.course.user
        context=risk_context(user,capacity,minutes)
    if tasks is None:
        tasks,_=preview(exam.course.user,capacity=capacity,minutes=minutes)
    today,cap,minute_rule,done,spent=context
    today_left=max(0,cap(today)-done)*100
    notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
    notes=[n for n in notes if n.course_id==exam.course_id]
    remaining=sum(100-n.progress for n in notes)
    deadline=timezone.localtime(exam.exam_datetime).date()
    days=max(0,(deadline-today).days)
    ids={n.pk for n in notes}
    assigned=sum(t['units'] for t in tasks if t['lecture_id'] in ids and t['date']<deadline)
    free=sum(cap(today+timedelta(days=i))*100 for i in range(min(MAX_HORIZON,days)))
    if days: free-=cap(today)*100-today_left
    # Capacity that the exam could use in isolation. A minute limit is time
    # pressure, not competition from another course.
    dates=[today+timedelta(days=i) for i in range(min(MAX_HORIZON,days))]
    if remaining:
        def effective(d):
            value=minute_rule(d)
            return max(0,value-spent) if value is not None and d==today else value
        isolated=[dict(id=n.pk,remaining=100-n.progress,course_id=n.course_id,deadlines=[deadline],page_count=n.page_count,completed_pages=n.completed_pages,estimated_minutes=n.estimated_minutes) for n in notes if n.progress<100]
        _,left=allocate(isolated,dates,lambda d: today_left/100 if d==today else cap(d),effective,rule=CURRENT_RULE)
        free=min(free,remaining-sum(left.values()))
    result=risk_factors(len(notes),remaining,assigned,max(0,free))
    result.update(days=days,count=len(notes),assigned=min(remaining,assigned),free=max(0,free),past=exam.exam_datetime<=timezone.now(),rule=RISK_RULE)
    if result['past']: result['score']=None
    return result


def scoped_exams(user, *, upcoming=True):
    from exams.models import Exam
    qs=Exam.objects.filter(course__user=user)
    if upcoming:
        qs=qs.filter(exam_datetime__gt=timezone.now())
    return qs.select_related('course').prefetch_related('notes','course__lecture_notes').order_by('exam_datetime')

def exam_results(user, tasks=None, capacity=None, minutes=None, *, upcoming=True, exams=None, context=None):
    if tasks is None:
        tasks,_=preview(user,capacity=capacity,minutes=minutes)
    if exams is None:
        exams=scoped_exams(user,upcoming=upcoming)
    if context is None:
        context=risk_context(user,capacity,minutes)
    return [(exam,evaluate(exam,tasks,capacity,minutes,context=context)) for exam in exams]

def upcoming_results(user, tasks=None, capacity=None, minutes=None):
    return exam_results(user,tasks,capacity,minutes)

def recovery(user, exam, rows):
    """Offer a verified, bounded 14-day change, protecting other exam gaps."""
    current = {e.pk:r for e,r in rows}
    target = current.get(exam.pk)
    if not target or target['score'] is None or not target['unplanned']:
        return None
    state=planning_state(user)
    base,mins=state['cap'],state['minutes']
    today=state['today']
    exams=[e for e,_ in rows]
    # Recovery only requires the resulting deadline gaps during its search.
    # Isolated risk scoring is needed once, for the successful candidate.
    scopes={}
    for e in exams:
        notes=[n for n in (list(e.notes.all()) or list(e.course.lecture_notes.all())) if n.course_id==e.course_id]
        scopes[e.pk]=({n.pk for n in notes},sum(100-n.progress for n in notes),timezone.localtime(e.exam_datetime).date())
    seen=set()
    deadline=timezone.localtime(exam.exam_datetime).date()
    days=[today+timedelta(days=i) for i in range(min(14,max(0,(deadline-today).days)))]
    if not any(base(d)>0 for d in days): return None
    can_add_notes=any(0<base(d)<30 for d in days)
    can_add_time=any(base(d)>0 and mins(d) is not None and mins(d)<1440 for d in days)
    def check(extra, extra_minutes):
        def cap(day):
            original=base(day)
            return min(30,original+extra) if original>0 and 0 <= (day-today).days < 14 else original
        def time(day):
            original=mins(day)
            return min(1440,original+extra_minutes) if original is not None and base(day)>0 and 0 <= (day-today).days < 14 else original
        # After the first 14 days, all scenarios have the same routine.
        signature=tuple((cap(today+timedelta(days=i)),time(today+timedelta(days=i))) for i in range(min(14,state['horizon'])))
        if signature in seen:
            return None
        seen.add(signature)
        tasks,_=preview(user,capacity=cap,minutes=time,state=state)
        for pk,(ids,remaining,due) in scopes.items():
            assigned=sum(t['units'] for t in tasks if t['lecture_id'] in ids and t['date']<due)
            gap=max(0,remaining-assigned)
            if gap>current[pk]['unplanned'] or (pk==exam.pk and gap):
                return None
        context=risk_context(user,cap,time,usage=state["usage"])
        target_exam=next(e for e in exams if e.pk==exam.pk)
        result=evaluate(target_exam,tasks,cap,time,context=context)
        return {'extra':extra,'extra_minutes':extra_minutes,'score':result['score']}
    # Prefer a change to just one limit; then try bounded joint alternatives.
    if can_add_notes:
        for extra in range(1,31):
            result=check(extra,0)
            if result: return result
    if can_add_time:
        for extra_minutes in (15,30,45,60,90,120,180,240,360,480,720,1440):
            result=check(0,extra_minutes)
            if result: return result
    if can_add_time and can_add_notes:
        for extra in (1,2,3,5,10,30):
            for extra_minutes in (30,60,120,240,480,1440):
                result=check(extra,extra_minutes)
                if result: return result
    return None


def record_risk(user, exam, result):
    """Persist changed real scores only, never hypothetical scenario results."""
    from .models import Analysis
    from humor.services import stable_key
    if result['score'] is None:
        return
    last=Analysis.objects.filter(user=user,exam=exam,rule_version=result['rule']).order_by('-created_at','-pk').first()
    if last is None or last.score != result['score']:
        Analysis.objects.create(user=user,exam=exam,exam_label=str(exam),exam_datetime=exam.exam_datetime,score=result['score'],rule_version=result['rule'],breakdown=result,joke_key=stable_key(user.pk,exam.pk,result))
        return True


def refresh_risks(user, tasks=None):
    """Update all real upcoming exam scores and badges after a real change."""
    from achievements.services import refresh_badges
    for exam,result in upcoming_results(user,tasks):
        record_risk(user,exam,result)
    refresh_badges(user)


def ensure_risk_baseline(user, tasks=None):
    """Capture the initial real risk before a mutation, when not recorded yet."""
    from .models import Analysis
    from exams.models import Exam
    known=Analysis.objects.filter(user=user,rule_version=RISK_RULE,exam__isnull=False).values('exam_id')
    exams=list(scoped_exams(user).exclude(pk__in=known))
    if not exams:
        return
    if tasks is None:
        tasks,_=preview(user)
    context=risk_context(user)
    for exam in exams:
        record_risk(user,exam,evaluate(exam,tasks,context=context))
