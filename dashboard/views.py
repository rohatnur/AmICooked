from django.shortcuts import render
from django.utils import timezone
from courses.models import Course,LectureNote
from exams.models import Exam
from planner.models import PlanTask,DailyGoal
from planner.services import ensure_current
from progress.models import StudySession
from analysis.services import evaluate
from achievements.services import streak,refresh_badges
from humor.services import message_for,daily_message
from django.utils.translation import get_language

def home(request):
    if not request.user.is_authenticated: return render(request,'home.html')
    user=request.user; ensure_current(user); notes=LectureNote.objects.filter(course__user=user)
    exams=Exam.objects.filter(course__user=user,exam_datetime__gt=timezone.now()).order_by('exam_datetime'); urgent=exams.first(); result=evaluate(urgent) if urgent else None
    today=timezone.localdate(); tasks=PlanTask.objects.filter(plan__user=user,plan__active=True,date=today).select_related('lecture__course')
    actual=sum(StudySession.objects.filter(user=user,date=today).values_list('units',flat=True)); goal=DailyGoal.objects.filter(user=user,date=today).first()
    refresh_badges(user)
    return render(request,'dashboard/index.html',{'courses':Course.objects.filter(user=user),'notes_count':notes.count(),'completed':notes.filter(progress=100).count(),'exams':exams[:5],'urgent':urgent,'result':result,'tasks':tasks,'done':tasks.filter(completed=True).count(),'daily_actual':actual/100,'daily_percent':min(100,round(actual*100/goal.units)) if goal and goal.units else 0,'overall_percent':round(sum(notes.values_list('progress',flat=True))/max(1,notes.count())), 'daily_joke':daily_message(user,today,actual,goal.units if goal else 0,get_language()),'daily_goal':goal.units/100 if goal else 0,'streak':streak(user),'joke':message_for(user,urgent,result,get_language()) if urgent and result and result['score'] is not None else ''})
