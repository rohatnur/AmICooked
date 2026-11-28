from django.db import models
from django.conf import settings
class HumorMessage(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    context_key = models.CharField(max_length=64)
    language = models.CharField(max_length=2)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together=('user','context_key','language')
