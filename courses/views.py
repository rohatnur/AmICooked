from config.safety import atomic_operation
from django.utils.translation import gettext_lazy as _
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required

from .models import Course, LectureNote
from .forms import CourseForm, LectureNoteForm, BulkLectureForm
from django.utils import timezone
from progress.services import record_progress
from achievements.services import refresh_badges
from planner.models import StudyPlan
from planner.services import generate

def refresh_plan(user):
    if StudyPlan.objects.filter(user=user,active=True).exists(): generate(user)
    else:
        from analysis.services import refresh_risks
        refresh_risks(user)


@login_required
def course_list(request):
    courses = Course.objects.filter(
        user=request.user
    ).order_by('name')

    return render(
        request,
        'courses/course_list.html',
        {'courses': courses}
    )


@login_required
@atomic_operation
def course_create(request):
    if request.method == 'POST':
        form = CourseForm(request.POST)

        if form.is_valid():
            course = form.save(commit=False)
            course.user = request.user
            course.save()

            return redirect('courses:course_list')

    else:
        form = CourseForm()

    return render(
        request,
        'courses/course_form.html',
        {'form': form, 'title': _('Add Course')}
    )


@login_required
@atomic_operation
def course_update(request, pk):
    course = get_object_or_404(
        Course, pk=pk, user=request.user
    )

    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)

        if form.is_valid():
            form.save()
            return redirect('courses:course_list')

    else:
        form = CourseForm(instance=course)

    return render(
        request,
        'courses/course_form.html',
        {'form': form, 'title': _('Edit Course')}
    )


@login_required
@atomic_operation
def course_delete(request, pk):
    course = get_object_or_404(
        Course, pk=pk, user=request.user
    )

    if request.method == 'POST':
        course.delete()
        refresh_plan(request.user)
        return redirect('courses:course_list')

    return render(
        request,
        'courses/course_confirm_delete.html',
        {'course': course}
    )

@login_required
def course_detail(request, pk):
    course = get_object_or_404(
        Course, pk=pk, user=request.user
    )

    lecture_notes = course.lecture_notes.all().order_by('id')

    return render(
        request,
        'courses/course_detail.html',
        {
            'course': course,
            'lecture_notes': lecture_notes, 'exams': course.exams.order_by('exam_datetime'), 'bulk_form': BulkLectureForm()
        }
    )

@login_required
@atomic_operation
def lecture_create(request, course_pk):
    course = get_object_or_404(
        Course, pk=course_pk, user=request.user
    )

    if request.method == 'POST':
        form = LectureNoteForm(request.POST)

        if form.is_valid():
            lecture = form.save(commit=False)
            lecture.course = course
            lecture.save()
            refresh_badges(request.user)
            refresh_plan(request.user)

            return redirect(
                'courses:course_detail', pk=course.pk
            )

    else:
        form = LectureNoteForm()

    return render(
        request,
        'courses/lecture_form.html',
        {
            'form': form,
            'course': course,
            'title': _('Add Lecture')
        }
    )

@login_required
@atomic_operation
def lecture_update(request, pk):
    lecture = get_object_or_404(
        LectureNote,
        pk=pk,
        course__user=request.user
    )

    previous = lecture.progress
    previous_pages, previous_page_count = lecture.completed_pages, lecture.page_count
    if request.method == 'POST':
        form = LectureNoteForm(
            request.POST, instance=lecture
        )

        if form.is_valid():
            from analysis.services import ensure_risk_baseline
            ensure_risk_baseline(request.user)
            form.save()
            record_progress(lecture,previous,previous_pages,previous_page_count)
            refresh_badges(request.user)
            refresh_plan(request.user)

            return redirect(
                'courses:course_detail',
                pk=lecture.course.pk
            )

    else:
        form = LectureNoteForm(instance=lecture)

    return render(
        request,
        'courses/lecture_form.html',
        {
            'form': form,
            'course': lecture.course,
            'title': _('Edit Lecture')
        }
    )

@login_required
@atomic_operation
def lecture_delete(request, pk):
    lecture = get_object_or_404(
        LectureNote,
        pk=pk,
        course__user=request.user
    )

    if request.method == 'POST':
        course_pk = lecture.course.pk
        lecture.delete()
        refresh_plan(request.user)

        return redirect(
            'courses:course_detail', pk=course_pk
        )

    return render(
        request,
        'courses/lecture_confirm_delete.html',
        {'lecture': lecture}
    )

@login_required
@atomic_operation
def lecture_bulk(request, course_pk):
    from django.db import transaction
    course = get_object_or_404(Course, pk=course_pk, user=request.user)
    form = BulkLectureForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            for title in form.cleaned_data['titles']:
                LectureNote.objects.create(course=course, title=title)
            refresh_badges(request.user)
            refresh_plan(request.user)
        return redirect('courses:course_detail', pk=course.pk)
    return render(request, 'courses/bulk_form.html', {'form': form, 'course': course})


from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib.auth import get_user_model
from django import forms
from django.contrib import messages

@login_required
@require_POST
@atomic_operation
def lecture_progress(request, pk):
    get_user_model().objects.select_for_update().get(pk=request.user.pk)
    lecture = get_object_or_404(LectureNote.objects.select_for_update(), pk=pk, course__user=request.user)
    limit = lecture.page_count or 100
    try:
        amount = forms.IntegerField(min_value=0, max_value=limit).clean(request.POST.get('amount'))
    except forms.ValidationError:
        messages.error(request, _('Enter a valid progress amount.'))
        return redirect('courses:course_detail', pk=lecture.course_id)
    previous = lecture.progress
    previous_pages, previous_page_count = lecture.completed_pages, lecture.page_count
    from analysis.services import ensure_risk_baseline
    ensure_risk_baseline(request.user)
    if lecture.page_count:
        lecture.completed_pages = amount
    else:
        lecture.progress = amount
    lecture.save()
    record_progress(lecture, previous, previous_pages, previous_page_count)
    refresh_badges(request.user)
    refresh_plan(request.user)
    return redirect('courses:course_detail', pk=lecture.course_id)
