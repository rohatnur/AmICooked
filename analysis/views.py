from django.contrib.auth.decorators import login_required
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.http import require_POST
from django.utils.translation import get_language
from exams.models import Exam
from courses.models import LectureNote
from .models import Analysis
from .services import evaluate, upcoming_results, recovery
from humor.services import message_for,stable_key
from achievements.services import refresh_badges
from planner.services import preview,inputs
from planner.presentation import describe_task

@login_required
def index(request):
    exams=Exam.objects.filter(course__user=request.user).order_by('exam_datetime')
    return render(request,'analysis/index.html',{'rows':[(e,evaluate(e)) for e in exams]})

@login_required
def detail(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user)
    notes=[n for n in (list(exam.notes.all()) or list(exam.course.lecture_notes.all())) if n.course_id==exam.course_id]
    tasks,_=preview(request.user)
    result=evaluate(exam,tasks)
    from django.utils import timezone
    deadline=timezone.localtime(exam.exam_datetime).date()
    ids={n.pk for n in notes if n.course_id==exam.course_id}
    labels={n.pk:n.title for n in notes}
    exam_tasks=[dict(t,label=labels[t['lecture_id']]) for t in tasks if t['lecture_id'] in ids and t['date']<deadline and not result['past']]
    record_risk(request.user, exam, result)
    rows=upcoming_results(request.user,tasks)
    suggestion=recovery(request.user,exam,rows) if not result['past'] else None
    note_data={n['id']:n for n in inputs(request.user)}
    for task in exam_tasks: describe_task(task,note_data.get(task['lecture_id']))
    tasks=exam_tasks
    assigned={}
    for t in tasks: assigned[t['lecture_id']]=assigned.get(t['lecture_id'],0)+t['units']
    short=[(n,max(0,100-n.progress-assigned.get(n.pk,0))) for n in notes if n.course_id==exam.course_id and n.progress<100]
    return render(request,'analysis/detail.html',{'exam':exam,'result':result,'gap_notes':result['unplanned']/100,'short':[(n,gap) for n,gap in short if gap],'notes':notes,'scope_done':sum(n.progress==100 for n in notes),'scope_percent':round(sum(n.progress for n in notes)/len(notes)) if notes else None,'exam_tasks':exam_tasks,'suggestion':suggestion,'joke':message_for(request.user,exam,result,get_language()) if result['score'] is not None else ''})

def record_risk(user, exam, result):
    """Preserve badge evidence automatically, without duplicate unchanged scores."""
    if result['score'] is None:
        return
    last = Analysis.objects.filter(user=user, exam=exam, rule_version=result['rule']).order_by('-created_at', '-pk').first()
    if last is None or last.score != result['score']:
        Analysis.objects.create(user=user, exam=exam, exam_label=str(exam), exam_datetime=exam.exam_datetime, score=result['score'], rule_version=result['rule'], breakdown=result, joke_key=stable_key(user.pk,exam.pk,result))
        refresh_badges(user)

@login_required
@require_POST
def save(request,pk):
    exam=get_object_or_404(Exam,pk=pk,course__user=request.user)
    record_risk(request.user, exam, evaluate(exam))
    return redirect('analysis:detail',pk=pk)
