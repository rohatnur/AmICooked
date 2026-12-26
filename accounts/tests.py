import re
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.core import mail
from django.test import override_settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes


class AccountsTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='StudyTest!729'
        )

    def test_register(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'newstudent',
                'email': 'new@example.com',
                'password1': 'NewStudy!829',
                'password2': 'NewStudy!829',
            }
        )

        self.assertRedirects(response, reverse("accounts:verify_signup"))
        self.assertFalse(User.objects.filter(username="newstudent").exists())
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(len(mail.outbox), 1)
        code = re.search(r"\b[0-9]{8}\b", mail.outbox[0].body).group()
        response = self.client.post(reverse("accounts:verify_signup"), {"code": code})
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertTrue(User.objects.filter(username="newstudent").exists())
        self.assertTrue(self.client.login(username="newstudent", password="NewStudy!829"))

    def test_login(self):
        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'testuser',
                'password': 'StudyTest!729',
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('_auth_user_id', self.client.session)

    def test_invalid_login(self):
        self.client.post(
            reverse('accounts:login'),
            {
                'username': 'testuser',
                'password': 'wrongpassword',
            }
        )

        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('accounts:logout')
        )

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_duplicate_email(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'anotherstudent',
                'email': 'TEST@example.com',
                'password1': 'NewStudy!829',
                'password2': 'NewStudy!829',
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            User.objects.filter(
                username='anotherstudent'
            ).exists()
        )

        self.assertContains(
            response,
            "This email address is already in use."
        )

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    )
    def test_password_reset_request(self):
        response = self.client.post(
            reverse('accounts:password_reset'),
            {'email': self.user.email}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.user.email, mail.outbox[0].to)

    def test_password_reset_confirm(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)

        url = reverse(
            'accounts:password_reset_confirm',
            kwargs={'uidb64': uid, 'token': token}
        )

        response = self.client.get(url, follow=True)

        response = self.client.post(
            response.request['PATH_INFO'],
            {
                'new_password1': 'OrangeCloud!482',
                'new_password2': 'OrangeCloud!482',
            }
        )

        self.assertRedirects(response, reverse("accounts:login"), fetch_redirect_response=False)
        landing = self.client.get(response.url)
        self.assertEqual(landing.status_code, 200)
        self.assertTemplateUsed(landing, "accounts/login.html")
        from django.utils.translation import gettext
        self.assertContains(landing, gettext("Your password has been successfully changed."))
        self.assertTemplateUsed(self.client.get(response.url), "accounts/login.html")


        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password('OrangeCloud!482')
        )

        self.assertFalse(
            default_token_generator.check_token(self.user, token)
        )
    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_change_password(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:password_change'), {'old_password':'StudyTest!729','new_password1':'OrangeCloud!482','new_password2':'OrangeCloud!482'})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('StudyTest!729'))
        self.assertEqual(len(mail.outbox), 1)
        url = mail.outbox[0].body.splitlines()[-1].split('testserver', 1)[1]
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {'new_password1':'OrangeCloud!482','new_password2':'OrangeCloud!482'})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OrangeCloud!482'))
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.post(url, {'new_password1':'AnotherStudy!482','new_password2':'AnotherStudy!482'}).status_code, 400)


@override_settings(
    EMAIL_BACKEND='accounts.email_backend.BrevoEmailBackend',
    BREVO_API_KEY='fake-test-key',
    BREVO_SENDER_EMAIL='sender@example.com',
)
class BrevoEmailTests(TestCase):
    def test_password_reset_uses_brevo_https(self):
        import json
        from unittest.mock import patch
        User.objects.create_user('brevo_test', 'recipient@example.com', 'StudyTest!729')
        with patch('accounts.email_backend.urlopen') as send:
            send.return_value.__enter__.return_value.status = 201
            response = self.client.post(reverse('accounts:password_reset'), {'email': 'recipient@example.com'}, secure=True)
        self.assertEqual(response.status_code, 302)
        send.assert_called_once()
        request = send.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://api.brevo.com/v3/smtp/email')
        self.assertEqual(request.get_header('Api-key'), 'fake-test-key')
        self.assertEqual(payload['sender'], {'name': 'AmICooked', 'email': 'sender@example.com'})
        self.assertEqual(payload['to'], [{'email': 'recipient@example.com'}])
        self.assertIn('https://testserver/accounts/reset/', payload['textContent'])

    def test_unknown_email_does_not_call_api(self):
        from unittest.mock import patch
        with patch('accounts.email_backend.urlopen') as send:
            response = self.client.post(reverse('accounts:password_reset'), {'email': 'unknown@example.com'})
        self.assertEqual(response.status_code, 302)
        send.assert_not_called()

    def test_api_error_is_sanitized(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        with patch('accounts.email_backend.urlopen', side_effect=HTTPError('https://api.brevo.com/v3/smtp/email', 401, 'Unauthorized', {}, None)):
            with self.assertRaisesMessage(RuntimeError, 'HTTP 401'):
                mail.send_mail('Subject', 'Body', 'sender@example.com', ['recipient@example.com'])
            self.assertEqual(mail.send_mail('Subject', 'Body', 'sender@example.com', ['recipient@example.com'], fail_silently=True), 0)
