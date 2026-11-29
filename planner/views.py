from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render,redirect,get_object_or_404
from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib import messages
from django.utils.translation import gettext as _
from datetime import timedelta
from .models import WeeklyAvailability,DateOverride,StudyPlan,PlanTask,DailyGoal
from .forms import WeeklyForm,OverrideForm
from .services import generate,preview,ensure_current,capacities,VISIBLE_DAYS
from progress.services import record_progress
from achievements.services import refresh_badges

def initial_week(user):
    initial={}
    for x in WeeklyAvailability.objects.filter(user=user): initial.update({f'day{x.weekday}':x.capacity,f'minutes{x.weekday}':x.minutes})
    return initial

@login_required
def index(request):
    plan=ensure_current(request.user)
    today=timezone.localdate()
    tasks=list(plan.tasks.select_related('lecture__course').order_by('date','pk')) if plan else []
    if plan:
        tasks+=list(PlanTask.objects.filter(plan__user=request.user,plan__active=False,completed=True,completed_at__date=today).exclude(plan=plan).select_related('lecture__course').order_by('pk'))
    cap=capacities(request.user)
    calendar=[]
    for i in range(VISIBLE_DAYS):
        day=today+timedelta(days=i)
        calendar.append({'date':day,'capacity':cap(day),'tasks':[t for t in tasks if t.date==day or (i==0 and t.completed and t.completed_at and timezone.localtime(t.completed_at).date()==today and t.date<today)]})
    _,remaining=preview(request.user)
    return render(request,'planner/index.html',{'plan':plan,'calendar':calendar,'unplanned':sum(remaining.values())/100,'unknown_time':any(t.estimated_minutes is None for t in tasks),'today':today,'history':StudyPlan.objects.filter(user=request.user).order_by('-pk')[:20]})

@login_required
def availability(request):
    form=WeeklyForm(request.POST if request.method=='POST' else None,initial=initial_week(request.user))
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            for i in range(7): WeeklyAvailability.objects.update_or_create(user=request.user,weekday=i,defaults={'capacity':form.cleaned_data[f'day{i}'],'minutes':form.cleaned_data[f'minutes{i}']})
            generate(request.user)
        return redirect('planner:index')
    return render(request,'planner/availability.html',{'form':form,'override_form':OverrideForm(),'overrides':DateOverride.objects.filter(user=request.user).order_by('date')})

@login_required
@require_POST
@transaction.atomic
def override(request):
    form=OverrideForm(request.POST)
    if form.is_valid():
        DateOverride.objects.update_or_create(user=request.user,date=form.cleaned_data['date'],defaults={'capacity':form.cleaned_data['capacity'],'minutes':form.cleaned_data['minutes']})
        generate(request.user); return redirect('planner:index')
    return render(request,'planner/availability.html',{'form':WeeklyForm(initial=initial_week(request.user)),'override_form':form,'overrides':DateOverride.objects.filter(user=request.user)})

@login_required
@require_POST
@transaction.atomic
def remove_override(request,pk):
    get_object_or_404(DateOverride,pk=pk,user=request.user).delete(); generate(request.user); return redirect('planner:availability')

@login_required
@require_POST
def regenerate(request):
    generate(request.user); return redirect('planner:index')

@login_required
@require_POST
@transaction.atomic
def complete(request,pk):
    get_user_model().objects.select_for_update().get(pk=request.user.pk)
    task=get_object_or_404(PlanTask,pk=pk,plan__user=request.user)
    if task.completed: return redirect('planner:index')
    if not task.plan.active or task.date>timezone.localdate() or not task.lecture_id:
        messages.error(request,_('This task is no longer available. Update your plan.')); return redirect('planner:index')
    from django import forms
    time_field=forms.IntegerField(required=False,min_value=1,max_value=1440)
    try:
        actual_minutes=time_field.clean(request.POST.get("actual_minutes"))
    except forms.ValidationError:
        messages.error(request,_("Enter a study time between 1 and 1440 minutes.")); return redirect("planner:index")
    lecture=get_object_or_404(task.lecture.__class__.objects.select_for_update(),pk=task.lecture_id,course__user=request.user)
    previous=lecture.progress
    if lecture.page_count:
        lecture.completed_pages=max(lecture.completed_pages,(task.target_progress*lecture.page_count+99)//100)
    else: lecture.progress=max(lecture.progress,task.target_progress)
    lecture.save()
    session=record_progress(lecture,previous)
    if session and actual_minutes is not None:
        session.actual_minutes=actual_minutes; session.save(update_fields=["actual_minutes"])
    task.completed=True; task.completed_at=timezone.now(); task.save()
    refresh_badges(request.user)
    generate(request.user)
    return redirect('planner:index')

@login_required
def history(request,pk):
    plan=get_object_or_404(StudyPlan,pk=pk,user=request.user)
    return render(request,'planner/history.html',{'plan':plan,'tasks':plan.tasks.order_by('date','pk')})
