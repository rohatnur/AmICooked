from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='HumorMessage',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL)),('context_key',models.CharField(max_length=64)),('language',models.CharField(max_length=2)),('text',models.TextField()),('created_at',models.DateTimeField(auto_now_add=True))],options={'unique_together':{('user','context_key','language')}})]
