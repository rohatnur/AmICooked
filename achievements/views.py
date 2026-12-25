from config.safety import atomic_operation
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .services import BADGES,streak
from .models import UserAchievement
from courses.models import LectureNote
from analysis.models import Analysis
@login_required
@atomic_operation
def index(request):
    from planner.services import ensure_current
    from analysis.services import refresh_risks
    ensure_current(request.user)
    refresh_risks(request.user)
    earned=set(UserAchievement.objects.filter(user=request.user).values_list('achievement__key',flat=True))
    count=LectureNote.objects.filter(course__user=request.user,progress=100).count()
    series=streak(request.user)
    best=0; highs={}
    for a in Analysis.objects.filter(user=request.user,exam__isnull=False).order_by('created_at','pk'):
        k=(a.exam_id,a.rule_version); best=max(best,highs.get(k,a.score)-a.score); highs[k]=max(highs.get(k,0),a.score)
    targets={'first':(count,1),'slayer':(count,10),'comeback':(best,20),'streak':(series,7),'survivor':(0,1),'legend':(0,1)}
    icons={'first':'🌱','slayer':'📚','comeback':'🚀','streak':'⚡','survivor':'🛡️','legend':'🔥'}
    badges=[]
    for key,name,description in BADGES:
        value,target=targets[key]; unlocked=key in earned
        badges.append(dict(name=name,description=description,earned=unlocked,icon=icons[key],value=target if unlocked else min(value,target),target=target))
    return render(request,'achievements/index.html',{'badges':badges,'streak':series})
