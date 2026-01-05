from django.db import migrations, models
import django.db.models.deletion
from django.utils import timezone


def fill_constructeur_and_created_at(apps, schema_editor):
    Attendance = apps.get_model('attendance', 'Attendance')
    Worker = apps.get_model('workers', 'Worker')
    now = timezone.now()
    for a in Attendance.objects.select_related('worker').all():
        if a.worker_id:
            try:
                worker = Worker.objects.get(pk=a.worker_id)
                if worker.constructeur_id:
                    a.constructeur_id = worker.constructeur_id
            except Worker.DoesNotExist:
                pass
        if not a.created_at:
            a.created_at = now
        a.save()


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0002_initial'),
        ('workers', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='attendance',
            name='constructeur',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attendances', blank=True, null=True, to='users.user'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='motif',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='attendance',
            name='created_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(fill_constructeur_and_created_at, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='attendance',
            constraint=models.UniqueConstraint(fields=('worker', 'date'), name='unique_worker_date'),
        ),
    ]
