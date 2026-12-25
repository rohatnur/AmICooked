from config.safety import atomic_operation
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from .forms import SessionForm
from .models import StudySession
from .services import reality
from planner.models import DailyGoal,StudyPlan
from planner.services import generate,ensure_current
from django.utils import timezone
from django.db.models import Sum, Count
@login_required
@atomic_operation
def index(request):
    ensure_current(request.user)
    sessions=StudySession.objects.filter(user=request.user).order_by('-date','-pk')
    actual=(sessions.filter(date=timezone.localdate()).aggregate(total=Sum("units"))["total"] or 0)/100
    goal=DailyGoal.objects.filter(user=request.user,date=timezone.localdate()).first()
    timed=sessions.filter(actual_minutes__isnull=False,estimated_minutes__isnull=False).aggregate(estimated=Sum("estimated_minutes"),minutes=Sum("actual_minutes"),count=Count("pk"))
    rows,suggestion=reality(request.user)
    from datetime import timedelta
    today=timezone.localdate()
    goals=dict(DailyGoal.objects.filter(user=request.user,date__gte=today-timedelta(days=6),date__lte=today).values_list("date","units"))
    totals={}
    for s in sessions.filter(date__gte=today-timedelta(days=6),date__lte=today): totals[s.date]=totals.get(s.date,0)+s.units
    chart=[]
    for i in range(6,-1,-1):
        day=today-timedelta(days=i); planned_units=goals.get(day); actual_units=totals.get(day,0)
        chart.append(dict(date=day,planned=None if planned_units is None else planned_units/100,actual=actual_units/100,completion=round(actual_units*100/planned_units) if planned_units else None,bar_pct=min(100,round(actual_units*100/planned_units)) if planned_units else 0))
    planned=goal.units/100 if goal else 0
    estimated=timed["estimated"] or 0; minutes=timed["minutes"] or 0
    completion=round(actual/planned*100) if planned else None
    from humor.services import progress_message
    from django.utils.translation import get_language
    comment=progress_message(request.user,today,round(actual*100),goal.units if goal else None,get_language())
    from django.core.paginator import Paginator
    from django.utils.dateparse import parse_date
    show_all=request.GET.get('history')=='all'
    history=sessions
    start=request.GET.get('start',''); end=request.GET.get('end','')
    def safe_date(value):
        try: return parse_date(value)
        except (ValueError, TypeError): return None
    if show_all:
        if safe_date(start): history=history.filter(date__gte=safe_date(start))
        if safe_date(end): history=history.filter(date__lte=safe_date(end))
    else: history=history.filter(date__gte=today-timedelta(days=6),date__lte=today)
    page=Paginator(history,20).get_page(request.GET.get('page'))
    return render(request,'progress/index.html' ,{'comment':comment,'sessions':page,'history_page':page,'show_all':show_all,'start':start,'end':end,'chart':chart,'actual':actual,'planned':goal.units/100 if goal else 0,'estimated':estimated,'minutes':minutes,'timed_count':timed['count'],'rows':rows,'suggestion':suggestion,'completion':completion,'difference':abs(minutes-estimated)})
@login_required
@atomic_operation
def edit(request,pk):
    session=get_object_or_404(StudySession,pk=pk,user=request.user)
    form=SessionForm(request.POST if request.method=='POST' else None,instance=session)
    if request.method=='POST' and form.is_valid():
        form.save()
        if StudyPlan.objects.filter(user=request.user,active=True).exists(): generate(request.user)
        return redirect('progress:index')
    return render(request,'shared/form.html',{'form':form,'title':_('Edit time') if session.actual_minutes is not None else _('Add time'),'back':'progress:index'})
