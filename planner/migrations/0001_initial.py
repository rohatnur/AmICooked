from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion
import django.core.validators

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL),('courses','0002_lecturenote_completed_pages')]
    operations = [
        migrations.CreateModel(name='WeeklyAvailability',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('weekday',models.PositiveSmallIntegerField(validators=[django.core.validators.MaxValueValidator(6)])),('capacity',models.PositiveSmallIntegerField(default=2,validators=[django.core.validators.MaxValueValidator(30)]))],options={'unique_together':{('user','weekday')}}),
        migrations.CreateModel(name='DateOverride',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('date',models.DateField()),('capacity',models.PositiveSmallIntegerField(validators=[django.core.validators.MaxValueValidator(30)]))],options={'unique_together':{('user','date')}}),
        migrations.CreateModel(name='StudyPlan',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('created_at',models.DateTimeField(auto_now_add=True)),('active',models.BooleanField(default=True))]),
        migrations.CreateModel(name='PlanTask',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('plan',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='tasks',to='planner.studyplan')),('lecture',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='courses.lecturenote')),('date',models.DateField()),('target_progress',models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1),django.core.validators.MaxValueValidator(100)])),('units',models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1),django.core.validators.MaxValueValidator(100)])),('completed',models.BooleanField(default=False)),('completed_at',models.DateTimeField(blank=True,null=True))]),
    ]
