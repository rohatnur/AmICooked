from config.safety import atomic_operation
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render,redirect,get_object_or_404
from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib import messages
from django.utils.translation import gettext as _
from datetime import timedelta
from courses.models import Course
from .models import WeeklyAvailability,DateOverride,StudyPlan,PlanTask,DailyGoal
from .forms import WeeklyForm,OverrideForm
from .presentation import describe_stored_tasks,group_completed_sessions,calendar_rows
from .services import generate,preview,ensure_current,capacities,minute_limits,VISIBLE_DAYS,active_priority,capacity_functions
from progress.services import record_progress

def cleanup_expired_overrides(user):
    DateOverride.objects.filter(user=user, date__lt=timezone.localdate()).delete()

def initial_week(user):
    initial={}
    for x in WeeklyAvailability.objects.filter(user=user): initial.update({f'day{x.weekday}':x.capacity,f'minutes{x.weekday}':x.minutes})
    return initial

@login_required
@atomic_operation
def index(request):
    plan=ensure_current(request.user)
    cleanup_expired_overrides(request.user)
    today=timezone.localdate()
    tasks=list(plan.tasks.select_related('lecture__course').order_by('date','pk')) if plan else []
    describe_stored_tasks(tasks,plan)
    from progress.models import StudySession
    completed_today=group_completed_sessions(StudySession.objects.filter(user=request.user,date=today).order_by("pk"))
    cap,mins=capacity_functions(request.user)
    from exams.models import Exam
    deadlines={}
    for exam in Exam.objects.filter(course__user=request.user,exam_datetime__gt=timezone.now()).prefetch_related("notes","course__lecture_notes"):
        for note in list(exam.notes.all()) or list(exam.course.lecture_notes.all()):
            if note.course_id==exam.course_id:
                deadlines.setdefault(note.pk,[]).append(timezone.localtime(exam.exam_datetime).date())
    for task in tasks:
        task.start_progress=max(0,task.target_progress-task.units)
        task.exam_prep=any(d>task.date for d in deadlines.get(task.lecture_id,[]))
    calendar=[]
    for i in range(VISIBLE_DAYS):
        day=today+timedelta(days=i)
        day_tasks=[t for t in tasks if t.date==day]
        sessions=completed_today if i==0 else []
        calendar.append({'date':day,'capacity':cap(day),'minutes':mins(day),'tasks':day_tasks,'sessions':sessions,'rows':calendar_rows(day_tasks,sessions),'load':len({(t.lecture_id,) if t.lecture_id is not None else (None,t.course_label,t.lecture_label) for t in day_tasks} | {(s.lecture_id,) if s.lecture_id is not None else (None,s.course_label,s.lecture_label) for s in sessions})})
    forecast_tasks,remaining=preview(request.user)
    from analysis.services import upcoming_results
    exam_gaps=[(exam,result) for exam,result in upcoming_results(request.user,forecast_tasks) if result["unplanned"]]
    from courses.models import Course
    return render(request,'planner/index.html',{'plan':plan,'calendar':calendar,'priority_courses':Course.objects.filter(user=request.user).order_by('name'),'priority_id':active_priority(request.user),'form':WeeklyForm(initial=initial_week(request.user)),'override_form':OverrideForm(),'overrides':DateOverride.objects.filter(user=request.user).order_by('date'),'unplanned':sum(remaining.values())/100,'exam_gaps':exam_gaps,'unknown_time':any(t.estimated_minutes is None and mins(t.date) is not None for t in tasks),'today':today,'beyond_horizon': Exam.objects.filter(course__user=request.user,exam_datetime__gt=timezone.now()+timedelta(days=366)).exists()})

@login_required
@atomic_operation
def availability(request):
    cleanup_expired_overrides(request.user)
    form=WeeklyForm(request.POST if request.method=='POST' else None,initial=initial_week(request.user))
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            from analysis.services import ensure_risk_baseline
            ensure_risk_baseline(request.user)
            # All seven rows are validated by WeeklyForm, and the unique key
            # and CHECK constraints remain enforced by the database.
            WeeklyAvailability.objects.bulk_create(
                [WeeklyAvailability(user=request.user,weekday=i,capacity=form.cleaned_data[f'day{i}'],minutes=form.cleaned_data[f'minutes{i}']) for i in range(7)],
                update_conflicts=True,update_fields=['capacity','minutes'],unique_fields=['user','weekday'],
            )
            generate(request.user,revise_goal=True)
        return redirect('planner:index')
    return render(request,'planner/availability.html',{'form':form,'override_form':OverrideForm(),'overrides':DateOverride.objects.filter(user=request.user).order_by('date'),'priority_courses':Course.objects.filter(user=request.user).order_by('name'),'priority_id':active_priority(request.user)})

@login_required
@require_POST
@atomic_operation
def override(request):
    cleanup_expired_overrides(request.user)
    form=OverrideForm(request.POST)
    if form.is_valid():
        from analysis.services import ensure_risk_baseline
        ensure_risk_baseline(request.user)
        DateOverride.objects.update_or_create(user=request.user,date=form.cleaned_data['date'],defaults={'capacity':form.cleaned_data['capacity'],'minutes':form.cleaned_data['minutes']})
        generate(request.user,revise_goal=True); return redirect('planner:index')
    return render(request,'planner/availability.html',{'form':WeeklyForm(initial=initial_week(request.user)),'override_form':form,'overrides':DateOverride.objects.filter(user=request.user),'priority_courses':Course.objects.filter(user=request.user).order_by('name'),'priority_id':active_priority(request.user)})

@login_required
@require_POST
@atomic_operation
def remove_override(request,pk):
    item=get_object_or_404(DateOverride,pk=pk,user=request.user)
    from analysis.services import ensure_risk_baseline
    ensure_risk_baseline(request.user)
    item.delete(); generate(request.user,revise_goal=True); return redirect('planner:index')

@login_required
@require_POST
@atomic_operation
def regenerate(request):
    if 'priority' in request.POST:
        from django import forms
        from courses.models import Course
        field=forms.ModelChoiceField(queryset=Course.objects.filter(user=request.user),required=False)
        try:
            course=field.clean(request.POST.get('priority'))
        except (forms.ValidationError, ValueError, OverflowError):
            messages.error(request,_('Choose one of your own courses.'))
            return redirect('planner:index')
        from analysis.services import ensure_risk_baseline
        ensure_risk_baseline(request.user)
        generate(request.user,priority=course.pk if course else 0,revise_goal=True)
    else:
        from analysis.services import ensure_risk_baseline
        ensure_risk_baseline(request.user)
        generate(request.user,revise_goal=True)
    return redirect('planner:index')

@login_required
@require_POST
@atomic_operation
def complete(request,pk):
    target = 'dashboard:home' if request.POST.get('return_to') == 'dashboard' else 'planner:index'
    get_user_model().objects.select_for_update().get(pk=request.user.pk)
    task=get_object_or_404(PlanTask,pk=pk,plan__user=request.user)
    if task.completed: return redirect(target)
    if not task.plan.active or not task.lecture_id:
        messages.error(request,_('This task is no longer available. Update your plan.')); return redirect(target)
    from django import forms
    time_field=forms.IntegerField(required=False,min_value=1,max_value=1440)
    try:
        actual_minutes=time_field.clean(request.POST.get("actual_minutes"))
    except forms.ValidationError:
        messages.error(request,_("Enter a study time between 1 and 1440 minutes.")); return redirect(target)
    lecture=get_object_or_404(task.lecture.__class__.objects.select_for_update(),pk=task.lecture_id,course__user=request.user)
    previous=lecture.progress
    previous_pages, previous_page_count = lecture.completed_pages, lecture.page_count
    if previous < task.target_progress-task.units:
        messages.error(request,_("Complete the earlier part of this note first.")); return redirect(target)
    from analysis.services import ensure_risk_baseline,refresh_risks
    ensure_risk_baseline(request.user)
    if lecture.page_count:
        lecture.completed_pages=max(lecture.completed_pages,(task.target_progress*lecture.page_count+99)//100)
    else: lecture.progress=max(lecture.progress,task.target_progress)
    lecture.save()
    session=record_progress(lecture,previous,previous_pages,previous_page_count)
    if session and actual_minutes is not None:
        session.actual_minutes=actual_minutes; session.save(update_fields=["actual_minutes"])
    task.completed=True; task.completed_at=timezone.now(); task.save()
    refresh_risks(request.user)
    from humor.services import daily_message
    from django.utils.translation import get_language
    from progress.models import StudySession
    today=timezone.localdate()
    goal=DailyGoal.objects.filter(user=request.user,date=today).first()
    actual=sum(StudySession.objects.filter(user=request.user,date=today).values_list("units",flat=True))
    messages.success(request,daily_message(request.user,today,actual,goal.units if goal else 0,get_language()))
    return redirect(target)

@login_required
def history(request,pk):
    plan=get_object_or_404(StudyPlan,pk=pk,user=request.user)
    tasks=list(plan.tasks.order_by('date','pk'))
    describe_stored_tasks(tasks,plan)
    return render(request,'planner/history.html',{'plan':plan,'tasks':tasks})
