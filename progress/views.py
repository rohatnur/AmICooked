from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from .forms import SessionForm
from .models import StudySession
from .services import reality
from planner.models import DailyGoal,StudyPlan
from planner.services import generate,ensure_current
from django.utils import timezone
@login_required
def index(request):
    ensure_current(request.user)
    sessions=StudySession.objects.filter(user=request.user).order_by('-date','-pk')
    actual=sum(s.units for s in sessions.filter(date=timezone.localdate()))/100
    goal=DailyGoal.objects.filter(user=request.user,date=timezone.localdate()).first()
    timed=[s for s in sessions if s.actual_minutes is not None and s.estimated_minutes is not None]
    rows,suggestion=reality(request.user)
    planned=goal.units/100 if goal else 0
    estimated=sum(s.estimated_minutes for s in timed); minutes=sum(s.actual_minutes for s in timed)
    completion=round(actual/planned*100) if planned else None
    return render(request,'progress/index.html',{'sessions':sessions,'actual':actual,'planned':goal.units/100 if goal else 0,'estimated':sum(s.estimated_minutes for s in timed),'minutes':sum(s.actual_minutes for s in timed),'timed_count':len(timed),'rows':rows,'suggestion':suggestion,'completion':completion,'difference':abs(minutes-estimated)})
@login_required
def edit(request,pk):
    session=get_object_or_404(StudySession,pk=pk,user=request.user)
    form=SessionForm(request.POST if request.method=='POST' else None,instance=session)
    if request.method=='POST' and form.is_valid():
        form.save()
        if StudyPlan.objects.filter(user=request.user,active=True).exists(): generate(request.user)
        return redirect('progress:index')
    return render(request,'shared/form.html',{'form':form,'title':_('Log actual study time'),'back':'progress:index'})
