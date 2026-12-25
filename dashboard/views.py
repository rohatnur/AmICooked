from config.safety import atomic_operation
from django.shortcuts import render
from django.utils import timezone
from courses.models import Course,LectureNote
from exams.models import Exam
from planner.models import PlanTask,DailyGoal,StudyPlan
from planner.services import ensure_current
from planner.presentation import describe_stored_tasks
from progress.models import StudySession
from analysis.services import upcoming_results,record_risk
from achievements.services import streak,refresh_badges
from humor.services import message_for,daily_message
from django.utils.translation import get_language

@atomic_operation
def home(request):
    if not request.user.is_authenticated: return render(request,'home.html')
    user=request.user; plan=ensure_current(user); notes=LectureNote.objects.filter(course__user=user)
    risk_rows=upcoming_results(user); exams=[e for e,r in risk_rows]; urgent=exams[0] if exams else None
    scored=[(e,r) for e,r in risk_rows if r['score'] is not None]
    riskiest,result=max(scored,key=lambda pair:pair[1]['score']) if scored else (None,None)
    from planner.models import WeeklyAvailability
    setup={'courses':Course.objects.filter(user=user).exists(),'notes':notes.exists(),'capacity':WeeklyAvailability.objects.filter(user=user).exists(),'plan':StudyPlan.objects.filter(user=user,active=True).exists()}
    today=timezone.localdate(); tasks=PlanTask.objects.filter(plan__user=user,plan__active=True,date=today).select_related('lecture__course')
    done=tasks.filter(completed=True).count()
    tasks=describe_stored_tasks(list(tasks),plan)
    actual=sum(StudySession.objects.filter(user=user,date=today).values_list('units',flat=True)); goal=DailyGoal.objects.filter(user=user,date=today).first()
    for exam,risk in risk_rows:
        record_risk(user,exam,risk)
    refresh_badges(user)
    return render(request,'dashboard/index.html',{'courses':Course.objects.filter(user=user),'notes_count':notes.count(),'completed':notes.filter(progress=100).count(),'exams':exams[:5],'urgent':urgent,'riskiest':riskiest,'risk_rows':risk_rows,'setup':setup,'result':result,'tasks':tasks,'done':done,'daily_actual':actual/100,'daily_percent':min(100,round(actual*100/goal.units)) if goal and goal.units else 0,'overall_percent':round(sum(notes.values_list('progress',flat=True))/max(1,notes.count())), 'daily_joke':daily_message(user,today,actual,goal.units if goal else 0,get_language()),'daily_goal':goal.units/100 if goal else 0,'streak':streak(user),'joke':message_for(user,riskiest,result,get_language()) if riskiest and result and result['score'] is not None else ''})
