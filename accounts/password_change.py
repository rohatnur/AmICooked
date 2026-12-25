"""Authenticated, email-confirmed password change, separate from password reset."""
from config.safety import atomic_operation, log_failure
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import gettext as _, gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

SALT = 'accounts.password-change.confirm.v1'
MAX_AGE = 1800


class PasswordChangeRequestForm(forms.Form):
    old_password = forms.CharField(label=gettext_lazy('Current password'), strip=False,
                                   widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))


def _proof(user):
    return salted_hmac(SALT, f'{user.pk}:{user.password}:{user.email}', algorithm='sha256').hexdigest()


def _token(user):
    return signing.dumps({'uid': user.pk, 'proof': _proof(user)}, salt=SALT)


def _valid(user, token):
    try:
        data = signing.loads(token, salt=SALT, max_age=MAX_AGE)
        return data['uid'] == user.pk and constant_time_compare(data['proof'], _proof(user))
    except (signing.BadSignature, KeyError, TypeError, ValueError):
        return False


@login_required
@never_cache
@require_http_methods(['GET', 'POST'])
def request_change(request):
    form = PasswordChangeRequestForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = request.user
        if not user.check_password(form.cleaned_data['old_password']):
            form.add_error('old_password', _('Incorrect password.'))
        elif not user.email:
            form.add_error(None, _('Your account has no email address.'))
        else:
            link = request.build_absolute_uri(reverse('accounts:password_change_confirm', args=[_token(user)]))
            try:
                if settings.EMAIL_BACKEND == 'django.core.mail.backends.dummy.EmailBackend':
                    raise RuntimeError('Email delivery is disabled.')
                sent = send_mail(
                    _('Confirm your AmICooked password change'),
                    _('To change your password, open this link within 30 minutes and sign in to your account if needed. If you did not request this, ignore this email.') + '\n\n' + link,
                    settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False,
                )
                if sent != 1:
                    raise RuntimeError('Email not accepted.')
            except Exception as exc:
                log_failure("password_change_email", exc)
                form.add_error(None, _('The confirmation email could not be sent. Please try again.'))
            else:
                messages.success(request, _('A confirmation link has been sent to your email. Your password has not changed yet.'))
                return redirect('dashboard:home')
    return render(request, 'accounts/password_change.html', {'form': form})


@login_required
@never_cache
@require_http_methods(['GET', 'POST'])
@atomic_operation
def confirm_change(request, token):
    form = None
    valid = _valid(request.user, token)
    if valid and request.method == 'POST':
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().filter(pk=request.user.pk).first()
            valid = user is not None and _valid(user, token)
            if valid:
                form = SetPasswordForm(user, request.POST)
                if form.is_valid():
                    form.save()
                    update_session_auth_hash(request, user)
                    messages.success(request, _('Your password has been changed.'))
                    return redirect('dashboard:home')
    elif valid:
        form = SetPasswordForm(request.user)
    response = render(request, 'accounts/password_change_confirm.html', {'valid': valid, 'form': form}, status=200 if valid else 400)
    response['Referrer-Policy'] = 'same-origin'
    return response
