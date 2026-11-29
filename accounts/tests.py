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

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            User.objects.filter(username='newstudent').exists()
        )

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

        self.assertEqual(response.status_code, 302)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password('OrangeCloud!482')
        )

        self.assertFalse(
            default_token_generator.check_token(self.user, token)
        )
    def test_change_password(self):
        self.client.force_login(self.user)
        response=self.client.post(reverse('accounts:password_change'),{'old_password':'StudyTest!729','new_password1':'OrangeCloud!482','new_password2':'OrangeCloud!482'})
        self.assertEqual(response.status_code,302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OrangeCloud!482'))
        self.assertIn('_auth_user_id',self.client.session)
