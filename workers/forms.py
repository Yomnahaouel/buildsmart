from django import forms
from .models import Worker
from projects.models import Chantier


class WorkerForm(forms.ModelForm):
    """Formulaire professionnel pour la gestion des ouvriers."""
    
    class Meta:
        model = Worker
        fields = [
            'nom', 
            'prenom', 
            'poste', 
            'telephone', 
            'email', 
            'date_embauche',
            'salaire_journalier',
            'chantiers',
            'notes',
            'actif'
        ]
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de famille'
            }),
            'prenom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Prénom'
            }),
            'poste': forms.Select(attrs={
                'class': 'form-control'
            }, choices=Worker.POSTE_CHOICES),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+33 6 12 34 56 78'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@exemple.com'
            }),
            'date_embauche': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'salaire_journalier': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '150.00',
                'step': '0.01',
                'min': '0'
            }),
            'chantiers': forms.SelectMultiple(attrs={
                'class': 'form-control',
                'size': '5'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': '3',
                'placeholder': 'Remarques, compétences particulières, certifications...'
            }),
            'actif': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'nom': 'Nom de famille',
            'prenom': 'Prénom',
            'poste': 'Poste / Métier',
            'telephone': 'Téléphone',
            'email': 'Adresse email',
            'date_embauche': "Date d'embauche",
            'salaire_journalier': 'Salaire journalier (€)',
            'chantiers': 'Chantiers affectés',
            'notes': 'Notes / Remarques',
            'actif': 'Ouvrier actif',
        }
        help_texts = {
            'chantiers': 'Maintenez Ctrl pour sélectionner plusieurs chantiers.',
            'actif': 'Décochez pour désactiver temporairement cet ouvrier.',
            'salaire_journalier': 'Montant brut par jour de travail.',
            'notes': 'Informations complémentaires sur l\'ouvrier.',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer les chantiers pour n'afficher que ceux du constructeur
        if user:
            self.fields['chantiers'].queryset = Chantier.objects.filter(
                constructeur=user
            ).order_by('nom')
