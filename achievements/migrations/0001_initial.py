from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion
import django.core.validators

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Achievement',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('key',models.SlugField(unique=True)),('name',models.CharField(max_length=100))]),
        migrations.CreateModel(name='UserAchievement',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('achievement',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='achievements.achievement')),('earned_at',models.DateTimeField(auto_now_add=True))],options={'unique_together':{('user','achievement')}}),
    ]
