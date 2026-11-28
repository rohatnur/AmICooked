from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .services import BADGES,streak,refresh_badges
from .models import UserAchievement
@login_required
def index(request):
    refresh_badges(request.user)
    earned=set(UserAchievement.objects.filter(user=request.user).values_list('achievement__key',flat=True))
    return render(request,'achievements/index.html',{'badges':[(name,description,key in earned) for key,name,description in BADGES],'streak':streak(request.user)})
