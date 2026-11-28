from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
class DashboardTests(TestCase):
    def test_public_home(self): self.assertEqual(self.client.get(reverse('dashboard:home')).status_code,200)
    def test_authenticated_pages(self):
        user=get_user_model().objects.create_user('smoke-user'); self.client.force_login(user)
        for name in ['dashboard:home','accounts:profile','courses:course_list','exams:index','planner:index','planner:availability','analysis:index','simulation:index','progress:index','achievements:index']:
            with self.subTest(name=name): self.assertEqual(self.client.get(reverse(name)).status_code,200)
    def test_turkish_switch(self):
        user=get_user_model().objects.create_user('language-user'); self.client.force_login(user); self.client.post(reverse('accounts:language'),{'language':'tr','next':'/'})
        self.assertContains(self.client.get(reverse('dashboard:home')),'Kontrol Paneli')
