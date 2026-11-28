from django.db import models
from django.conf import settings
class Achievement(models.Model):
    key = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
class UserAchievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    achievement = models.ForeignKey(Achievement,on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('user','achievement')
