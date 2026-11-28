from django.db import models
from django.conf import settings
class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    preferred_language = models.CharField(max_length=2,default='en',choices=[('en','English'),('tr','Türkçe')])
