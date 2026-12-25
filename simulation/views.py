from config.safety import atomic_operation
from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from django.urls import reverse
from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.core import signing
from django.utils.translation import gettext as _
from django.utils import timezone
from datetime import timedelta,date
from .forms import ScenarioForm,HistoricalForm
from planner.services import preview,capacities,minute_limits,generate,inputs,horizon_for,remaining_today,active_priority,capacity_functions
from planner.models import DateOverride,StudyPlan
from planner.engine import allocate, CURRENT_RULE
from planner.presentation import describe_task
from exams.models import Exam
from analysis.services import exam_results,scoped_exams
from courses.models import Course
import hashlib,json

def fingerprint(user,base,mins):
    today=timezone.localdate()
    data=[CURRENT_RULE,user.pk,today.isoformat(),inputs(user),[(base(today+timedelta(days=i)),mins(today+timedelta(days=i))) for i in range(horizon_for(user))],remaining_today(user,base),active_priority(user)]
    from progress.models import StudySession
    data.append(list(StudySession.objects.filter(user=user,date=today).values_list('pk','units','actual_minutes')))
    data.append(list(Exam.objects.filter(course__user=user).values_list('pk','exam_datetime','course_id').order_by('pk')))
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()

@login_required
@atomic_operation
def index(request):
    # Only internal, authorized destinations are accepted for cancellation.
    source = request.GET.get('source', '')
    cancel_url = reverse('planner:index')
    if source == 'exams':
        cancel_url = reverse('exams:index')
    elif source == 'exam':
        exam_id = request.GET.get('exam', '')
        if exam_id.isascii() and exam_id.isdigit() and len(exam_id) <= 18:
            source_exam = Exam.objects.filter(pk=int(exam_id), course__user=request.user).first()
            if source_exam:
                cancel_url = reverse('analysis:detail', args=[source_exam.pk])
    try: extra_initial=max(-30,min(30,int(request.GET.get('extra','0'))))
    except ValueError: extra_initial=0
    try: minute_initial=max(-1440,min(1440,int(request.GET.get('extra_minutes','0'))))
    except ValueError: minute_initial=0
    form=ScenarioForm(request.POST if request.method=='POST' else None,user=request.user,initial={'extra':extra_initial,'extra_minutes':minute_initial})
    rows=[]; comparison=None; course_rows=[]; token=''; alternative_days=[]
    if request.method=='POST' and form.is_valid():
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        extra=form.cleaned_data['extra']; priority=form.cleaned_data['priority']; base,mins=capacity_functions(request.user)
        today=timezone.localdate(); special=form.cleaned_data['special_date']; special_cap=form.cleaned_data['special_capacity']
        def capacity(day):
            if not 0<=(day-today).days<14: return base(day)
            if day==special: return special_cap
            explicit=form.cleaned_data[f'day{day.weekday()}']
            if explicit is not None: return explicit
            return max(0,min(30,base(day)+extra)) if base(day)>0 else 0
        def scenario_minutes(day):
            value=mins(day)
            if value is None or not 0 <= (day-today).days < 14 or capacity(day)==0: return value
            return max(0,min(1440,value+(form.cleaned_data['extra_minutes'] or 0)))
        p=priority.pk if priority else active_priority(request.user)
        old,remaining=preview(request.user); new,new_remaining=preview(request.user,capacity,p,minutes=scenario_minutes)
        comparison=(sum(remaining.values())/100,sum(new_remaining.values())/100)
        exams=list(scoped_exams(request.user))
        before_rows=exam_results(request.user,old,exams=exams)
        after_rows=exam_results(request.user,new,capacity,scenario_minutes,exams=exams)
        for (exam,before),(after_exam,after) in zip(before_rows,after_rows):
            delta=after['score']-before['score'] if before['score'] is not None and after['score'] is not None else None
            rows.append(dict(exam=exam,old=before,new=after,delta=delta,change=abs(delta) if delta is not None else 0,old_gap=before['unplanned']/100,new_gap=after['unplanned']/100,old_done=before['assigned']/100,new_done=after['assigned']/100))
        labels={n['id']:n for n in inputs(request.user)}
        for i in range(14):
            day=today+timedelta(days=i)
            alternative_days.append(dict(date=day,capacity=capacity(day),minutes=scenario_minutes(day),tasks=[describe_task(dict(t,label=labels[t['lecture_id']]['course_label']+' · '+labels[t['lecture_id']]['lecture_label']),labels[t['lecture_id']]) for t in new if t['date']==day]))
        for course in Course.objects.filter(user=request.user).prefetch_related("lecture_notes"):
            ids={n.pk for n in course.lecture_notes.all()}
            course_rows.append((course,sum(t['units'] for t in old if t['lecture_id'] in ids and t['date']<today+timedelta(days=14))/100,sum(t['units'] for t in new if t['lecture_id'] in ids and t['date']<today+timedelta(days=14))/100))
        payload={'fingerprint':fingerprint(request.user,base,mins),'values':{k:str(v) for k,v in form.cleaned_data.items()},'user':request.user.pk}
        token=signing.dumps(payload,salt='study-scenario')
        if request.POST.get('action')=='apply':
            try: valid=signing.loads(request.POST.get('preview_token',''),salt='study-scenario',max_age=3600)==payload
            except signing.BadSignature: valid=False
            if valid:
                from analysis.services import ensure_risk_baseline
                ensure_risk_baseline(request.user,old)
                for i in range(14):
                    day=today+timedelta(days=i)
                    if capacity(day)!=base(day) or scenario_minutes(day)!=mins(day): DateOverride.objects.update_or_create(user=request.user,date=day,defaults={'capacity':capacity(day),'minutes':scenario_minutes(day)})
                generate(request.user,priority=p,revise_goal=True)
                return redirect('planner:index')
            messages.warning(request,_('The inputs changed. Review the new comparison before applying.'))
    from humor.services import scenario_message
    from django.utils.translation import get_language
    comment=scenario_message(rows,comparison,get_language()) if comparison is not None else ''
    return render(request,'simulation/index.html',{'cancel_url':cancel_url,'comment':comment,'form':form,'rows':rows,'comparison':comparison,'course_rows':course_rows,'preview_token':token,'alternative_days':alternative_days})

@login_required
def historical(request,pk):
    plan=get_object_or_404(StudyPlan,pk=pk,user=request.user)
    form=HistoricalForm(request.POST if request.method=='POST' else None)
    snapshot=plan.snapshot; result=None
    if request.method=='POST' and form.is_valid() and snapshot.get('days'):
        dates=[date.fromisoformat(d['date']) for d in snapshot['days']]
        notes=[dict(n,deadlines=[date.fromisoformat(d) for d in n['deadlines']]) for n in snapshot['notes']]
        caps={date.fromisoformat(d['date']):d['capacity'] for d in snapshot['days']}
        mins={date.fromisoformat(d['date']):d['minutes'] for d in snapshot['days']}
        extra=form.cleaned_data['extra']; alt=lambda day:max(0,min(30,caps[day]+extra)) if caps[day]>0 else 0
        old,r=allocate(notes,dates,lambda day:caps[day],lambda day:mins[day],rule=snapshot.get("rule","1.0")); new,n=allocate(notes,dates,alt,lambda day:mins[day],rule=snapshot.get("rule","1.0"))
        result=(sum(r.values())/100,sum(n.values())/100,sum(t['units'] for t in old)/100,sum(t['units'] for t in new)/100)
    return render(request,'simulation/historical.html',{'form':form,'plan':plan,'result':result})
