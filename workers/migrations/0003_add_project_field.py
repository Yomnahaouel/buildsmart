from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('workers', '0002_alter_worker_date_embauche'),
        ('projects', '0003_chantier'),
    ]

    operations = [
        migrations.AddField(
            model_name='worker',
            name='project',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='workers', to='projects.project'),
        ),
    ]
