from django import forms
from .models import DevisRequest, TypeProjet, ServiceDevis
from users.models import ConstructeurProfile


# Liste des gouvernorats tunisiens
GOUVERNORATS_TUNISIE = [
    ('', 'Sélectionnez un gouvernorat'),
    ('tunis', 'Tunis'),
    ('ariana', 'Ariana'),
    ('ben_arous', 'Ben Arous'),
    ('manouba', 'Manouba'),
    ('sousse', 'Sousse'),
    ('monastir', 'Monastir'),
    ('mahdia', 'Mahdia'),
    ('sfax', 'Sfax'),
    ('nabeul', 'Nabeul'),
    ('bizerte', 'Bizerte'),
    ('gabes', 'Gabès'),
    ('kairouan', 'Kairouan'),
    ('kasserine', 'Kasserine'),
    ('sidi_bouzid', 'Sidi Bouzid'),
    ('gafsa', 'Gafsa'),
    ('beja', 'Béja'),
    ('jendouba', 'Jendouba'),
    ('kef', 'Le Kef'),
    ('siliana', 'Siliana'),
    ('zaghouan', 'Zaghouan'),
    ('medenine', 'Médenine'),
    ('tataouine', 'Tataouine'),
    ('tozeur', 'Tozeur'),
    ('kebili', 'Kébili'),
]

# Types de projet compatibles avec le dataset ML tunisien
TYPES_PROJET_CHOICES = [
    ('', 'Sélectionnez un type de projet'),
    ('construction_neuve', 'Construction neuve'),
    ('villa', 'Villa'),
    ('appartement', 'Appartement'),
    ('renovation', 'Rénovation'),
    ('extension', 'Extension'),
    ('commercial', 'Local commercial'),
    ('industriel', 'Bâtiment industriel'),
    ('gros_oeuvre', 'Gros œuvre'),
    ('second_oeuvre', 'Second œuvre'),
]

# Niveaux de finition
NIVEAUX_FINITION_CHOICES = [
    ('economique', 'Économique (-30%)'),
    ('standard', 'Standard'),
    ('premium', 'Premium (+40%)'),
    ('luxe', 'Luxe (+100%)'),
]

# Mois de l'année
MOIS_CHOICES = [
    ('', 'Non défini'),
    (1, 'Janvier'), (2, 'Février'), (3, 'Mars'),
    (4, 'Avril'), (5, 'Mai'), (6, 'Juin'),
    (7, 'Juillet'), (8, 'Août'), (9, 'Septembre'),
    (10, 'Octobre'), (11, 'Novembre'), (12, 'Décembre'),
]


class DevisSimpleForm(forms.Form):
    """
    Formulaire de devis simplifié basé uniquement sur les données du dataset ML.
    7 champs seulement pour une estimation précise.
    """
    
    gouvernorat = forms.ChoiceField(
        choices=GOUVERNORATS_TUNISIE,
        required=True,
        label="Gouvernorat",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-lg',
            'id': 'gouvernorat',
        })
    )
    
    type_projet = forms.ChoiceField(
        choices=TYPES_PROJET_CHOICES,
        required=True,
        label="Type de projet",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-lg',
            'id': 'type_projet',
        })
    )
    
    surface = forms.IntegerField(
        min_value=10,
        max_value=10000,
        required=True,
        label="Surface (m²)",
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Ex: 150',
            'id': 'surface',
        })
    )
    
    nombre_pieces = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=4,
        required=True,
        label="Nombre de pièces",
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'id': 'nombre_pieces',
        })
    )
    
    nombre_etages = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        required=True,
        label="Nombre d'étages",
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'id': 'nombre_etages',
        })
    )
    
    niveau_finition = forms.ChoiceField(
        choices=NIVEAUX_FINITION_CHOICES,
        initial='standard',
        required=True,
        label="Niveau de finition",
        widget=forms.RadioSelect(attrs={
            'class': 'btn-check',
        })
    )
    
    mois_debut = forms.ChoiceField(
        choices=MOIS_CHOICES,
        required=False,
        label="Mois de début prévu",
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'mois_debut',
        })
    )


class SearchConstructeurForm(forms.Form):
    """Formulaire de recherche de constructeurs"""
    
    gouvernorat = forms.ChoiceField(
        choices=GOUVERNORATS_TUNISIE,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )
    
    ville = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ville (ex: Tunis, Sfax...)',
        })
    )
    
    code_postal = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Code postal (ex: 1000)',
        })
    )
    
    rayon = forms.IntegerField(
        min_value=5,
        max_value=200,
        initial=50,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Rayon (km)',
        })
    )
    
    specialite = forms.ChoiceField(
        choices=[('', 'Toutes spécialités')] + list(ConstructeurProfile.SPECIALITE_CHOICES),
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )


class DevisRequestForm(forms.ModelForm):
    """Formulaire de demande de devis"""
    
    gouvernorat = forms.ChoiceField(
        choices=GOUVERNORATS_TUNISIE,
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )
    
    class Meta:
        model = DevisRequest
        fields = [
            'nom', 'prenom', 'email', 'telephone',
            'adresse', 'ville', 'gouvernorat', 'code_postal',
            'type_projet', 'surface', 'nombre_pieces', 'nombre_etages',
            'niveau_finition', 'services_demandes',
            'description_projet', 'budget_max',
            'date_debut_souhaitee', 'delai_souhaite',
        ]
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Votre nom',
            }),
            'prenom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Votre prénom',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'votre@email.com',
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '06 12 34 56 78',
            }),
            'adresse': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Adresse du projet',
            }),
            'ville': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ville (ex: La Marsa, Hammamet...)',
            }),
            'code_postal': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Code postal (ex: 1000)',
            }),
            'type_projet': forms.Select(attrs={
                'class': 'form-select',
            }),
            'surface': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Surface en m²',
                'min': 1,
            }),
            'nombre_pieces': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
            }),
            'nombre_etages': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 10,
            }),
            'niveau_finition': forms.Select(attrs={
                'class': 'form-select',
            }),
            'services_demandes': forms.CheckboxSelectMultiple(attrs={
                'class': 'form-check-input',
            }),
            'description_projet': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Décrivez votre projet en détail...',
            }),
            'budget_max': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Budget maximum en TND (optionnel)',
                'min': 0,
            }),
            'date_debut_souhaitee': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'delai_souhaite': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Délai en mois',
                'min': 1,
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Marquer les champs obligatoires
        self.fields['nom'].required = True
        self.fields['prenom'].required = True
        self.fields['email'].required = True
        self.fields['telephone'].required = True
        self.fields['adresse'].required = True
        self.fields['ville'].required = True
        self.fields['code_postal'].required = True
        self.fields['surface'].required = True
        
        # Filtrer les services actifs
        self.fields['services_demandes'].queryset = ServiceDevis.objects.filter(est_actif=True)
