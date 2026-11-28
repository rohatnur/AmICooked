from django.db import models
from django.conf import settings
from exams.models import Exam
class Analysis(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='risk_history')
    exam = models.ForeignKey(Exam,on_delete=models.SET_NULL,null=True,blank=True,related_name='analyses')
    exam_label = models.CharField(max_length=305)
    exam_datetime = models.DateTimeField()
    score = models.PositiveSmallIntegerField()
    breakdown = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    joke_key = models.PositiveIntegerField(default=0)
    rule_version = models.CharField(max_length=20,default='1.0')
