from django.utils import timezone
from datetime import timedelta
from planner.services import preview,capacities,minute_limits,MAX_HORIZON,remaining_today,spent_minutes
from planner.engine import risk_factors,allocate,CURRENT_RULE,RISK_RULE

def evaluate(exam, tasks=None, capacity=None, minutes=None):
    notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
    notes=[n for n in notes if n.course_id==exam.course_id]
    remaining=sum(100-n.progress for n in notes)
    today=timezone.localdate(); deadline=timezone.localtime(exam.exam_datetime).date()
    days=max(0,(deadline-today).days)
    cap=capacity or capacities(exam.course.user)
    if tasks is None: tasks,_=preview(exam.course.user,capacity=capacity,minutes=minutes)
    ids={n.pk for n in notes}
    assigned=sum(t['units'] for t in tasks if t['lecture_id'] in ids and t['date']<deadline)
    free=sum(cap(today+timedelta(days=i))*100 for i in range(min(MAX_HORIZON,days)))
    if days: free-=cap(today)*100-remaining_today(exam.course.user,cap)
    # Capacity that the exam could use in isolation. A minute limit is time
    # pressure, not competition from another course.
    minute_rule=minutes or minute_limits(exam.course.user)
    dates=[today+timedelta(days=i) for i in range(min(MAX_HORIZON,days))]
    if remaining:
        spent=spent_minutes(exam.course.user,today)
        def effective(d):
            value=minute_rule(d)
            return max(0,value-spent) if value is not None and d==today else value
        isolated=[dict(id=n.pk,remaining=100-n.progress,course_id=n.course_id,deadlines=[deadline],page_count=n.page_count,completed_pages=n.completed_pages,estimated_minutes=n.estimated_minutes) for n in notes if n.progress<100]
        _,left=allocate(isolated,dates,lambda d: remaining_today(exam.course.user,cap)/100 if d==today else cap(d),effective,rule=CURRENT_RULE)
        free=min(free,remaining-sum(left.values()))
    result=risk_factors(len(notes),remaining,assigned,max(0,free))
    result.update(days=days,count=len(notes),assigned=min(remaining,assigned),free=max(0,free),past=exam.exam_datetime<=timezone.now(),rule=RISK_RULE)
    if result['past']: result['score']=None
    return result


def upcoming_results(user, tasks=None, capacity=None, minutes=None):
    from exams.models import Exam
    if tasks is None:
        tasks, _ = preview(user,capacity=capacity,minutes=minutes)
    return [(exam, evaluate(exam, tasks, capacity, minutes)) for exam in
            Exam.objects.filter(course__user=user, exam_datetime__gt=timezone.now()).order_by('exam_datetime')]


def recovery(user, exam, rows):
    """Offer a verified, bounded 14-day change, protecting other exam gaps."""
    base, mins = capacities(user), minute_limits(user)
    today = timezone.localdate()
    current = {e.pk:r for e,r in rows}
    target = current.get(exam.pk)
    if not target or target['score'] is None or not target['unplanned']:
        return None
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
        tasks,_=preview(user,capacity=cap,minutes=time)
        alternative=upcoming_results(user,tasks,cap,time)
        if all(r['unplanned']<=current[e.pk]['unplanned'] for e,r in alternative):
            new=dict((e.pk,r) for e,r in alternative)[exam.pk]
            if not new['unplanned']: return {'extra':extra,'extra_minutes':extra_minutes,'score':new['score']}
        return None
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
    exams=list(Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).exclude(pk__in=known))
    if not exams:
        return
    if tasks is None:
        tasks,_=preview(user)
    for exam in exams:
        record_risk(user,exam,evaluate(exam,tasks))
