from config.safety import atomic_operation
from django.utils.translation import gettext_lazy as _
from django.shortcuts import render, redirect
from django.contrib.auth import login

from .forms import RegisterForm


@atomic_operation
def register(request):

    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            from .models import Profile
            from django.utils.translation import get_language
            Profile.objects.get_or_create(user=user,defaults={"preferred_language":"tr" if get_language()=="tr" else "en"})

            return redirect('dashboard:home')

    else:
        form = RegisterForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )
from django.contrib.auth.decorators import login_required
from django.utils.translation import activate
from django.conf import settings
from django import forms
from .models import Profile

class ProfileForm(forms.ModelForm):
    class Meta:
        model=Profile
        fields=['preferred_language']
        labels={'preferred_language':_('Preferred language')}

@login_required
@atomic_operation
def profile(request):
    item,created=Profile.objects.get_or_create(user=request.user,defaults={"preferred_language":"tr" if get_language()=="tr" else "en"})
    form=ProfileForm(request.POST if request.method=='POST' else None,instance=item)
    if request.method=='POST' and form.is_valid():
        form.save(); activate(item.preferred_language)
        response=redirect('dashboard:home'); response.set_cookie(settings.LANGUAGE_COOKIE_NAME,item.preferred_language); return response
    return render(request,'shared/form.html',{'form':form,'title':_('Profile'),'back':'dashboard:home'})

from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import get_language

@require_POST
@atomic_operation
def language(request):
    code=request.POST.get('language','en')
    if code not in ('en','tr'): code='en'
    if request.user.is_authenticated:
        Profile.objects.update_or_create(user=request.user,defaults={'preferred_language':code})
    next_url=request.POST.get('next','/')
    if not url_has_allowed_host_and_scheme(next_url,allowed_hosts={request.get_host()},require_https=request.is_secure()): next_url='/'
    response=redirect(next_url)
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME,code,max_age=31536000,samesite='Lax',secure=not settings.DEBUG and request.is_secure())
    return response


def privacy(request):
    return render(request, "accounts/privacy.html")
