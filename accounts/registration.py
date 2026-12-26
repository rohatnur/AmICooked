"""Email verification before account creation. Pending data lives in the DB session."""
import secrets
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import get_language
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from config.safety import log_failure
from .forms import RegisterForm
from .models import Profile

KEY = "pending_signup"
LIFETIME = 600
COOLDOWN = 60
ATTEMPTS = 5


def tr():
    return (get_language() or "en").startswith("tr")


def text(turkish, english):
    return turkish if tr() else english


def digest(scope, value):
    return salted_hmac("signup." + scope, value, algorithm="sha256").hexdigest()


def issue(request, pending):
    now = int(time.time())
    email = pending["email"]
    key = "signup:send:" + digest("recipient", email)
    if now < request.session.get("signup_next", 0) or not cache.add(key, 1, COOLDOWN):
        return text("Yeni kod için bir dakika bekle.", "Please wait a minute before requesting another code.")
    code = f"{secrets.randbelow(100000000):08d}"
    nonce = secrets.token_hex(16)
    body = text(
        f"AmICooked kayıt kodun: {code}\nKod 10 dakika geçerli. Kimseyle paylaşma. Kayıt isteği sana ait değilse bu e-postayı yok say.",
        f"Your AmICooked registration code: {code}\nIt expires in 10 minutes. Do not share it. Ignore this email if you did not request an account.",
    )
    try:
        if settings.EMAIL_BACKEND.endswith(".dummy.EmailBackend"):
            raise RuntimeError("Email is not configured.")
        if send_mail(text("AmICooked kayıt doğrulaması", "Verify your AmICooked account"),
                     body, None, [email], fail_silently=False) != 1:
            raise RuntimeError("Email not accepted.")
    except Exception as exc:
        log_failure("signup_email", exc)
        return text("Kod gönderilemedi. Bir dakika sonra tekrar dene.",
                    "We could not send the code. Try again in a minute.")
    request.session["signup_next"] = now + COOLDOWN
    request.session[KEY] = dict(pending, nonce=nonce, proof=digest(nonce, code),
                                expires=now + LIFETIME, attempts=ATTEMPTS)
    return None


@never_cache
@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        error = issue(request, {"username": user.username, "email": user.email,
                                "password_hash": user.password, "language": "tr" if tr() else "en"})
        if not error:
            return redirect("accounts:verify_signup")
        form.add_error(None, error)
    return render(request, "accounts/register.html", {"form": form})


def restart(request, message):
    request.session.pop(KEY, None)
    messages.error(request, message)
    return redirect("accounts:register")


@never_cache
@sensitive_post_parameters("code")
@require_http_methods(["GET", "POST"])
def verify_signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    pending = request.session.get(KEY)
    if not pending or time.time() >= pending["expires"]:
        return restart(request, text("Kodun süresi doldu. Yeniden kayıt ol.",
                                     "The code expired. Please register again."))
    error = None
    if request.method == "POST":
        if request.POST.get("action") == "resend":
            error = issue(request, pending)
            if not error:
                messages.success(request, text("Yeni kod gönderildi.", "A new code was sent."))
                return redirect("accounts:verify_signup")
        else:
            code = request.POST.get("code", "").strip()
            if len(code) != 8 or not constant_time_compare(digest(pending["nonce"], code), pending["proof"]):
                pending["attempts"] -= 1
                if pending["attempts"] <= 0:
                    return restart(request, text("Deneme hakkın bitti. Yeniden kayıt ol.",
                                                 "Too many attempts. Please register again."))
                request.session[KEY] = pending
                error = text("Kod hatalı. Son gelen kodu gir.", "Incorrect code. Enter the latest code.")
            else:
                try:
                    with transaction.atomic():
                        if User.objects.filter(email__iexact=pending["email"]).exists():
                            return restart(request, text("E-posta zaten kayıtlı.", "Email already registered."))
                        user = User.objects.create(username=pending["username"], email=pending["email"],
                                                   password=pending["password_hash"])
                        Profile.objects.update_or_create(user=user, defaults={"preferred_language": pending["language"]})
                except IntegrityError:
                    return restart(request, text("Kayıt tamamlanamadı. Kullanıcı adını kontrol et.",
                                                 "Registration failed. Check your username."))
                request.session.pop(KEY, None)
                messages.success(request, text("E-postan doğrulandı. Şimdi giriş yapabilirsin.",
                                               "Email verified. You can now sign in."))
                return redirect("accounts:login")
    return render(request, "accounts/verify_signup.html", {
        "tr": tr(), "email": pending["email"], "error": error, "remaining": pending["attempts"],
    })
