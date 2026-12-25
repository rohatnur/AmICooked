from config.safety import atomic_operation
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from .models import Exam
from .forms import ExamForm
from analysis.services import evaluate
from planner.models import StudyPlan
from planner.services import generate

def refresh_plan(user):
    if StudyPlan.objects.filter(user=user,active=True).exists(): generate(user)
    else:
        from analysis.services import refresh_risks
        refresh_risks(user)
@login_required
def index(request):
    exams=Exam.objects.filter(course__user=request.user).order_by('exam_datetime')
    return render(request,'exams/index.html',{'rows':[(e,evaluate(e)) for e in exams]})
@login_required
@atomic_operation
def edit(request,pk=None):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user) if pk else None
    initial={}
    from courses.models import Course
    source_course = None
    course_id = request.GET.get('course', '')
    if course_id.isascii() and course_id.isdigit() and len(course_id) <= 18:
        source_course = Course.objects.filter(user=request.user,pk=int(course_id)).first()
    if not exam and source_course and request.method=='GET':
        initial['course']=source_course
    form=ExamForm(request.POST if request.method=='POST' else None,user=request.user,instance=exam,initial=initial)
    if request.method=='POST' and form.is_valid():
        from analysis.services import ensure_risk_baseline
        ensure_risk_baseline(request.user)
        saved = form.save()
        refresh_plan(request.user)
        if source_course and saved.course_id == source_course.pk:
            return redirect('courses:course_detail', pk=source_course.pk)
        return redirect('exams:index')
    return render(request,'shared/form.html',{'form':form,'title':_('Edit Exam') if pk else _('Add Exam'),'back':'exams:index','back_course':source_course,'delete_exam':exam})
@login_required
@atomic_operation
def delete(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user)
    if request.method=='POST': exam.delete(); refresh_plan(request.user); return redirect('exams:index')
    return render(request,'shared/delete.html',{'object':exam,'back':'exams:index'})
