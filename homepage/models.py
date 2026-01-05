from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import User, ConstructeurProfile


class TypeProjet(models.Model):
    """Types de projets disponibles pour les devis"""
    nom = models.CharField(max_length=100, verbose_name="Nom du type")
    description = models.TextField(blank=True)
    icone = models.CharField(max_length=50, default="bi-building", verbose_name="Icône Bootstrap")
    
    # Coefficients pour l'estimation AI
    coefficient_prix_m2 = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1200,
        verbose_name="Prix moyen au m² (TND)"
    )
    
    coefficient_duree = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=1.0,
        verbose_name="Coefficient durée"
    )

    class Meta:
        verbose_name = "Type de projet"
        verbose_name_plural = "Types de projets"

    def __str__(self):
        return self.nom


class ServiceDevis(models.Model):
    """Services disponibles pour un devis"""
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icone = models.CharField(max_length=50, default="bi-tools")
    
    # Prix estimé par m² pour ce service
    prix_m2_base = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=80,
        verbose_name="Prix de base au m² (TND)"
    )
    
    # Durée estimée en jours par 100m²
    duree_base = models.PositiveIntegerField(
        default=5,
        verbose_name="Durée base (jours/100m²)"
    )
    
    est_actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Service"
        verbose_name_plural = "Services"
        ordering = ['nom']

    def __str__(self):
        return self.nom


class DevisRequest(models.Model):
    """
    Demande de devis soumise par un visiteur (avec ou sans compte).
    Utilisé pour l'estimation AI et la mise en relation avec constructeurs.
    """
    NIVEAU_FINITION_CHOICES = [
        ('economique', 'Économique'),
        ('standard', 'Standard'),
        ('premium', 'Premium'),
        ('luxe', 'Luxe'),
    ]

    STATUT_CHOICES = [
        ('nouveau', 'Nouveau'),
        ('en_cours', 'En cours de traitement'),
        ('envoye', 'Envoyé aux constructeurs'),
        ('repondu', 'Réponses reçues'),
        ('accepte', 'Devis accepté'),
        ('refuse', 'Refusé'),
        ('expire', 'Expiré'),
    ]

    # === INFORMATIONS CONTACT ===
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, verbose_name="Prénom")
    email = models.EmailField(verbose_name="Email")
    telephone = models.CharField(max_length=20, verbose_name="Téléphone")
    
    # Lien optionnel vers un compte utilisateur
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='demandes_devis'
    )

    # === LOCALISATION DU PROJET ===
    adresse = models.CharField(max_length=255, verbose_name="Adresse du projet")
    ville = models.CharField(max_length=100, verbose_name="Ville")
    gouvernorat = models.CharField(
        max_length=50,
        verbose_name="Gouvernorat",
        blank=True,
        default=''
    )
    code_postal = models.CharField(max_length=10, verbose_name="Code postal", blank=True, default='')
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )

    # === DÉTAILS DU PROJET ===
    # Types de projet compatibles avec le dataset ML tunisien
    TYPE_PROJET_CHOICES = [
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
    
    type_projet = models.CharField(
        max_length=50,
        choices=TYPE_PROJET_CHOICES,
        default='construction_neuve',
        verbose_name="Type de projet"
    )
    
    # Lien optionnel vers TypeProjet pour les coefficients personnalisés
    type_projet_custom = models.ForeignKey(
        TypeProjet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Type de projet personnalisé"
    )
    
    surface = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Surface (m²)"
    )
    
    nombre_pieces = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Nombre de pièces"
    )
    
    nombre_etages = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Nombre d'étages"
    )
    
    niveau_finition = models.CharField(
        max_length=20,
        choices=NIVEAU_FINITION_CHOICES,
        default='standard',
        verbose_name="Niveau de finition"
    )
    
    services_demandes = models.ManyToManyField(
        ServiceDevis,
        blank=True,
        verbose_name="Services demandés"
    )
    
    description_projet = models.TextField(
        blank=True,
        verbose_name="Description détaillée du projet"
    )

    # === PRÉFÉRENCES ===
    budget_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Budget maximum (TND)"
    )
    
    date_debut_souhaitee = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de début souhaitée"
    )
    
    delai_souhaite = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Délai souhaité (mois)"
    )

    # === ESTIMATION AI ===
    estimation_cout_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Estimation coût minimum (€)"
    )
    
    estimation_cout_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Estimation coût maximum (€)"
    )
    
    estimation_duree = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Durée estimée (jours)"
    )
    
    estimation_ouvriers = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Nombre d'ouvriers estimé"
    )

    # === STATUT ET SUIVI ===
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='nouveau'
    )
    
    constructeurs_contactes = models.ManyToManyField(
        ConstructeurProfile,
        blank=True,
        related_name='demandes_recues',
        verbose_name="Constructeurs contactés"
    )

    # === MÉTADONNÉES ===
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    source = models.CharField(max_length=50, default='web', verbose_name="Source")

    class Meta:
        verbose_name = "Demande de devis"
        verbose_name_plural = "Demandes de devis"
        ordering = ['-date_creation']

    def __str__(self):
        return f"Devis #{self.pk} - {self.prenom} {self.nom} - {self.ville}"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    @property
    def estimation_moyenne(self):
        if self.estimation_cout_min and self.estimation_cout_max:
            return (self.estimation_cout_min + self.estimation_cout_max) / 2
        return None


class ReponseDevis(models.Model):
    """Réponse d'un constructeur à une demande de devis"""
    demande = models.ForeignKey(
        DevisRequest,
        on_delete=models.CASCADE,
        related_name='reponses'
    )
    
    constructeur = models.ForeignKey(
        ConstructeurProfile,
        on_delete=models.CASCADE,
        related_name='reponses_devis'
    )
    
    montant_propose = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Montant proposé (€)"
    )
    
    delai_propose = models.PositiveIntegerField(
        verbose_name="Délai proposé (jours)"
    )
    
    message = models.TextField(
        verbose_name="Message au client"
    )
    
    document = models.FileField(
        upload_to='devis/reponses/',
        blank=True,
        null=True,
        verbose_name="Document devis (PDF)"
    )
    
    est_accepte = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Réponse devis"
        verbose_name_plural = "Réponses devis"
        unique_together = ['demande', 'constructeur']

    def __str__(self):
        return f"Réponse de {self.constructeur} pour {self.demande}"
