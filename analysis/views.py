from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.http import require_POST
from django.utils.translation import get_language
from exams.models import Exam
from courses.models import LectureNote
from .models import Analysis
from .services import evaluate
from humor.services import message_for,stable_key
from achievements.services import refresh_badges
from planner.services import preview

@login_required
def index(request):
    exams=Exam.objects.filter(course__user=request.user).order_by('exam_datetime')
    return render(request,'analysis/index.html',{'rows':[(e,evaluate(e)) for e in exams],'history':Analysis.objects.filter(user=request.user).order_by('-created_at')[:30]})

@login_required
def detail(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user)
    result=evaluate(exam)
    notes=list(exam.notes.all()) or list(exam.course.lecture_notes.all())
    tasks,_=preview(request.user,horizon=result['days'])
    assigned={}
    for t in tasks: assigned[t['lecture_id']]=assigned.get(t['lecture_id'],0)+t['units']
    short=[(n,max(0,100-n.progress-assigned.get(n.pk,0))) for n in notes if n.course_id==exam.course_id and n.progress<100]
    return render(request,'analysis/detail.html',{'exam':exam,'result':result,'short':short,'joke':message_for(request.user,exam,result,get_language()) if result['score'] is not None else '', 'history':exam.analyses.order_by('-created_at')[:20]})

@login_required
@require_POST
def save(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user); result=evaluate(exam)
    if result['score'] is not None and not exam.analyses.filter(breakdown=result).exists():
        Analysis.objects.create(user=request.user,exam=exam,exam_label=str(exam),exam_datetime=exam.exam_datetime,score=result['score'],breakdown=result,joke_key=stable_key(request.user.pk,pk,result))
    refresh_badges(request.user); return redirect('analysis:detail',pk=pk)
