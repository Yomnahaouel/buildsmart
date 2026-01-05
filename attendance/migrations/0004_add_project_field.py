from django.db import migrations, models
import django.db.models.deletion


def fill_attendance_project(apps, schema_editor):
    Attendance = apps.get_model('attendance', 'Attendance')
    Worker = apps.get_model('workers', 'Worker')
    for a in Attendance.objects.select_related('worker').all():
        try:
            w = Worker.objects.get(pk=a.worker_id)
            if hasattr(w, 'project') and w.project_id:
                a.project_id = w.project_id
                a.save()
        except Worker.DoesNotExist:
            continue


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0003_add_constructeur_and_fields'),
        ('workers', '0003_add_project_field'),
        ('projects', '0003_chantier'),
    ]

    operations = [
        migrations.AddField(
            model_name='attendance',
            name='project',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='attendances', to='projects.project'),
        ),
        migrations.RunPython(fill_attendance_project, migrations.RunPython.noop),
    ]
