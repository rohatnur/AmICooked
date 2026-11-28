from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required

from .models import Course, LectureNote
from .forms import CourseForm, LectureNoteForm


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
        {'form': form, 'title': 'Add Course'}
    )


@login_required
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
        {'form': form, 'title': 'Edit Course'}
    )


@login_required
def course_delete(request, pk):
    course = get_object_or_404(
        Course, pk=pk, user=request.user
    )

    if request.method == 'POST':
        course.delete()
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
            'lecture_notes': lecture_notes
        }
    )

@login_required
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
            'title': 'Add Lecture'
        }
    )

@login_required
def lecture_update(request, pk):
    lecture = get_object_or_404(
        LectureNote,
        pk=pk,
        course__user=request.user
    )

    if request.method == 'POST':
        form = LectureNoteForm(
            request.POST, instance=lecture
        )

        if form.is_valid():
            form.save()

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
            'title': 'Edit Lecture'
        }
    )

@login_required
def lecture_delete(request, pk):
    lecture = get_object_or_404(
        LectureNote,
        pk=pk,
        course__user=request.user
    )

    if request.method == 'POST':
        course_pk = lecture.course.pk
        lecture.delete()

        return redirect(
            'courses:course_detail', pk=course_pk
        )

    return render(
        request,
        'courses/lecture_confirm_delete.html',
        {'lecture': lecture}
    )