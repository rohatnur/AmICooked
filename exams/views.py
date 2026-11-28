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
@login_required
def index(request):
    exams=Exam.objects.filter(course__user=request.user).order_by('exam_datetime')
    return render(request,'exams/index.html',{'rows':[(e,evaluate(e)) for e in exams]})
@login_required
def edit(request,pk=None):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user) if pk else None
    form=ExamForm(request.POST if request.method=='POST' else None,user=request.user,instance=exam)
    if request.method=='POST' and form.is_valid():
        form.save(); refresh_plan(request.user); return redirect('exams:index')
    return render(request,'shared/form.html',{'form':form,'title':_('Edit Exam') if pk else _('Add Exam'),'back':'exams:index'})
@login_required
def delete(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user)
    if request.method=='POST': exam.delete(); refresh_plan(request.user); return redirect('exams:index')
    return render(request,'shared/delete.html',{'object':exam,'back':'exams:index'})
