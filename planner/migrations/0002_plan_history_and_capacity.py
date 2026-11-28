from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion
import django.core.validators

class Migration(migrations.Migration):
    dependencies=[('planner','0001_initial')]
    operations=[
        migrations.AddField(model_name='weeklyavailability',name='minutes',field=models.PositiveIntegerField(blank=True,null=True,validators=[django.core.validators.MaxValueValidator(1440)])),
        migrations.AddField(model_name='dateoverride',name='minutes',field=models.PositiveIntegerField(blank=True,null=True,validators=[django.core.validators.MaxValueValidator(1440)])),
        migrations.AddField(model_name='studyplan',name='snapshot',field=models.JSONField(default=dict)),
        migrations.AddField(model_name='studyplan',name='priority',field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='courses.course')),
        migrations.AddConstraint(model_name='studyplan',constraint=models.UniqueConstraint(fields=('user',),condition=models.Q(active=True),name='one_active_study_plan')),
        migrations.AlterField(model_name='plantask',name='lecture',field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='courses.lecturenote')),
        migrations.AddField(model_name='plantask',name='course_label',field=models.CharField(default='',max_length=150)),
        migrations.AddField(model_name='plantask',name='lecture_label',field=models.CharField(default='',max_length=150)),
        migrations.AddField(model_name='plantask',name='estimated_minutes',field=models.PositiveIntegerField(blank=True,null=True)),
        migrations.CreateModel(name='DailyGoal',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('date',models.DateField()),('units',models.PositiveIntegerField(default=0))],options={'unique_together':{('user','date')}}),
    ]
