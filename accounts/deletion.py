"""Email-confirmed, authenticated account deletion (separate from password reset)."""
from config.safety import atomic_operation, log_failure
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

SALT = 'accounts.delete.confirm.v1'
MAX_AGE = 1800


class DeleteRequestForm(forms.Form):
    password = forms.CharField(label=gettext_lazy('Current password'), widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}), strip=False)


def _fingerprint(user):
    return salted_hmac(SALT, f'{user.pk}:{user.password}:{user.email}', algorithm='sha256').hexdigest()


def _token(user):
    return signing.dumps({'uid': user.pk, 'proof': _fingerprint(user)}, salt=SALT)


def _valid(user, token):
    try:
        data = signing.loads(token, salt=SALT, max_age=MAX_AGE)
        return data['uid'] == user.pk and constant_time_compare(data['proof'], _fingerprint(user))
    except (signing.BadSignature, KeyError, TypeError, ValueError):
        return False


@login_required
@never_cache
@require_http_methods(['GET', 'POST'])
def request_delete(request):
    form = DeleteRequestForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = request.user
        if not user.check_password(form.cleaned_data['password']):
            form.add_error('password', _('Incorrect password.'))
        elif not user.email:
            form.add_error(None, _('Your account has no email address.'))
        else:
            link = request.build_absolute_uri(reverse('accounts:delete_confirm', args=[_token(user)]))
            try:
                if settings.EMAIL_BACKEND == 'django.core.mail.backends.dummy.EmailBackend':
                    raise RuntimeError('Email delivery is disabled.')
                sent = send_mail(
                    _('Confirm deletion of your AmICooked account'),
                    _('To permanently delete your account, open this link within 30 minutes and confirm the action. If you did not request this, ignore this email.') + '\n\n' + link,
                    settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False,
                )
                if sent != 1:
                    raise RuntimeError('Email not accepted.')
            except Exception as exc:
                log_failure("account_delete_email", exc)
                # Never expose the token or provider credentials in an error message.
                form.add_error(None, _('The confirmation email could not be sent. Please try again.'))
            else:
                messages.success(request, _('A confirmation link has been sent to your email. Your account has not been deleted yet.'))
                return redirect('dashboard:home')
    return render(request, 'accounts/delete_request.html', {'form': form})


@login_required
@never_cache
@require_http_methods(['GET', 'POST'])
@atomic_operation
def confirm_delete(request, token):
    if not _valid(request.user, token):
        return render(request, 'accounts/delete_confirm.html', {'valid': False}, status=400)
    if request.method == 'POST':
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().filter(pk=request.user.pk).first()
            if user is None or not _valid(user, token):
                return render(request, 'accounts/delete_confirm.html', {'valid': False}, status=400)
            # The project uses database-backed sessions. Remove this user's sessions,
            # including expired ones, without touching other accounts' sessions.
            uid = str(user.pk)
            keys = [s.session_key for s in Session.objects.all().iterator() if str(s.get_decoded().get('_auth_user_id', '')) == uid]
            Session.objects.filter(session_key__in=keys).delete()
            # All personal application models cascade through the user or their courses/plans.
            user.delete()
        logout(request)
        messages.success(request, _('Your account has been permanently deleted.'))
        return redirect('dashboard:home')
    response = render(request, 'accounts/delete_confirm.html', {'valid': True})
    response['Referrer-Policy'] = 'same-origin'
    return response
