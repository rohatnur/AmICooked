from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from accounts.password_change import _token
from accounts.deletion import _token as deletion_token


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', LANGUAGE_CODE='en')
class PasswordChangeSecurityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('change-test', 'change@example.com', 'StudyTest!729')
        self.client.force_login(self.user)
        self.url = reverse('accounts:password_change')
        self.data = {'new_password1': 'OrangeCloud!482', 'new_password2': 'OrangeCloud!482'}

    def confirm_url(self, token):
        return reverse('accounts:password_change_confirm', args=[token])

    def test_wrong_password(self):
        self.assertEqual(self.client.post(self.url, {'old_password': 'wrong'}).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_mail_failure(self):
        with patch('accounts.password_change.send_mail', side_effect=RuntimeError('failed')):
            self.assertEqual(self.client.post(self.url, {'old_password': 'StudyTest!729'}).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('StudyTest!729'))

    def test_expired_and_wrong_purpose(self):
        with patch('django.core.signing.time.time', return_value=1000):
            token = _token(self.user)
        with patch('django.core.signing.time.time', return_value=2801):
            self.assertEqual(self.client.post(self.confirm_url(token), self.data).status_code, 400)
        self.assertEqual(self.client.post(self.confirm_url(deletion_token(self.user)), self.data).status_code, 400)

    def test_wrong_account(self):
        other = get_user_model().objects.create_user('other-change', 'other@example.com', 'OtherStudy!729')
        self.client.force_login(other)
        self.assertEqual(self.client.post(self.confirm_url(_token(self.user)), self.data).status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('StudyTest!729'))

    def test_get_does_not_change_and_post_requires_csrf(self):
        url = self.confirm_url(_token(self.user))
        self.assertEqual(self.client.get(url).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('StudyTest!729'))
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(url, self.data).status_code, 403)

    def test_weak_password_rejected(self):
        self.assertEqual(self.client.post(self.confirm_url(_token(self.user)), {'new_password1':'123','new_password2':'123'}).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('StudyTest!729'))
