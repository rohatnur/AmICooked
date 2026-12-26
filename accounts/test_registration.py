import re
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, Client
from django.urls import reverse
from .registration import KEY


class SignupTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.start = reverse("accounts:register")
        self.verify = reverse("accounts:verify_signup")
        self.data = dict(username="signupuser", email="signup@example.org",
                         password1="Sand!Orange936", password2="Sand!Orange936")

    def begin(self):
        self.assertRedirects(self.client.post(self.start, self.data), self.verify)
        self.assertEqual(mail.outbox[-1].to, [self.data["email"]])
        return re.search(r"\b[0-9]{8}\b", mail.outbox[-1].body).group()

    def test_wrong_code_limit(self):
        code = self.begin()
        for _ in range(5):
            self.client.post(self.verify, {"code": "bad"})
        self.assertNotIn(KEY, self.client.session)
        self.assertRedirects(self.client.post(self.verify, {"code": code}), self.start)
        self.assertFalse(User.objects.exists())

    def test_expiry(self):
        code = self.begin()
        session = self.client.session
        session[KEY]["expires"] = 0
        session.save()
        self.assertRedirects(self.client.post(self.verify, {"code": code}), self.start)
        self.assertFalse(User.objects.exists())

    def test_resend_cooldown_and_replacement(self):
        with patch("accounts.registration.secrets.randbelow", return_value=12):
            first = self.begin()
        self.client.post(self.verify, {"action": "resend"})
        self.assertEqual(len(mail.outbox), 1)
        session = self.client.session
        session["signup_next"] = 0
        session.save()
        cache.clear()
        with patch("accounts.registration.secrets.randbelow", return_value=34):
            self.assertRedirects(self.client.post(self.verify, {"action": "resend"}), self.verify)
        self.assertEqual(len(mail.outbox), 2)
        self.client.post(self.verify, {"code": first})
        self.assertFalse(User.objects.exists())
        self.assertRedirects(self.client.post(self.verify, {"code": "00000034"}), reverse("accounts:login"))

    def test_provider_failure(self):
        with patch("accounts.registration.send_mail", side_effect=RuntimeError("unavailable")):
            response = self.client.post(self.start, self.data)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertFalse(User.objects.exists())
        self.assertNotIn(KEY, self.client.session)

    def test_session_and_reuse(self):
        code = self.begin()
        self.assertNotIn(self.data["password1"], str(self.client.session[KEY]))
        self.assertNotIn("code", self.client.session[KEY])
        self.assertRedirects(Client().post(self.verify, {"code": code}), self.start)
        self.assertFalse(User.objects.exists())
        self.client.post(self.verify, {"code": code})
        self.assertNotIn(KEY, self.client.session)
        self.assertRedirects(self.client.post(self.verify, {"code": code}), self.start)
        self.assertEqual(User.objects.count(), 1)

    def test_email_taken_during_verification(self):
        code = self.begin()
        User.objects.create_user(username="earlier", email=self.data["email"])
        self.assertRedirects(self.client.post(self.verify, {"code": code}), self.start)
        self.assertEqual(User.objects.count(), 1)
