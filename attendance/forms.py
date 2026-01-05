from django import forms
from .models import Attendance
from workers.models import Worker


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['worker', 'status', 'motif']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Only allow selecting workers that belong to the connected constructeur
        if user is not None:
            self.fields['worker'].queryset = Worker.objects.filter(constructeur=user)
        # Motif optional and shown conditionally in template
        self.fields['motif'].required = False
        self.fields['motif'].widget.attrs.update({'placeholder': 'Motif (si absent)'})
