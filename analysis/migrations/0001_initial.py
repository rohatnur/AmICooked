from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL),('exams','0001_initial')]
    operations=[migrations.CreateModel(name='Analysis',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='risk_history',to=settings.AUTH_USER_MODEL)),('exam',models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL,null=True,blank=True,related_name='analyses',to='exams.exam')),('exam_label',models.CharField(max_length=305)),('exam_datetime',models.DateTimeField()),('score',models.PositiveSmallIntegerField()),('breakdown',models.JSONField(default=dict)),('created_at',models.DateTimeField(auto_now_add=True)),('joke_key',models.PositiveIntegerField(default=0)),('rule_version',models.CharField(max_length=20,default='1.0'))])]
