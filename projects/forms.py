from django import forms
from .models import Chantier, ChantierPhoto, ChantierNote
from users.models import User


class ChantierForm(forms.ModelForm):
    """
    Formulaire pour créer/modifier un chantier.
    Le champ 'constructeur' est exclu (défini automatiquement dans la vue).
    """

    class Meta:
        model = Chantier
        fields = [
            'nom',
            'description',
            'adresse',
            'ville',
            'code_postal',
            'client',
            'date_debut',
            'date_fin_prevue',
            'statut',
            'priorite',
            'budget_prevu',
            'progression',
        ]
        # ⚠️ 'constructeur' est exclu - défini automatiquement dans la vue

        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du chantier'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description du projet...'
            }),
            'adresse': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Adresse du chantier'
            }),
            'ville': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ville'
            }),
            'code_postal': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Code postal'
            }),
            'client': forms.Select(attrs={
                'class': 'form-control'
            }),
            'date_debut': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'date_fin_prevue': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'statut': forms.Select(attrs={
                'class': 'form-control'
            }),
            'priorite': forms.Select(attrs={
                'class': 'form-control'
            }),
            'budget_prevu': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'min': '0',
                'step': '0.01'
            }),
            'progression': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0',
                'min': '0',
                'max': '100'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # ✅ Filtrer le dropdown client pour n'afficher que les utilisateurs avec role='client'
        self.fields['client'].queryset = User.objects.filter(role='client')
        self.fields['client'].empty_label = "-- Sélectionner un client --"


class ChantierPhotoForm(forms.ModelForm):
    """Formulaire pour uploader une photo de chantier."""
    
    class Meta:
        model = ChantierPhoto
        fields = ['image', 'titre', 'description']
        widgets = {
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'titre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de la photo (optionnel)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Description (optionnel)'
            }),
        }


class ChantierNoteForm(forms.ModelForm):
    """Formulaire pour ajouter une note au chantier."""
    
    class Meta:
        model = ChantierNote
        fields = ['type_note', 'titre', 'contenu', 'visible_client']
        widgets = {
            'type_note': forms.Select(attrs={
                'class': 'form-control'
            }),
            'titre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de la note'
            }),
            'contenu': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Contenu de la note...'
            }),
            'visible_client': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'visible_client': 'Visible par le client'
        }
