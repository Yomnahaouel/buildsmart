from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    """
    Modèle utilisateur personnalisé avec support pour clients et constructeurs.
    Inclut la géolocalisation pour la recherche par distance.
    """
    ROLE_CHOICES = (
        ('client', 'Client'),
        ('constructor', 'Constructeur'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='client'
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        verbose_name="Téléphone"
    )

    address = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Adresse"
    )

    # === GÉOLOCALISATION (pour recherche par distance) ===
    ville = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Ville"
    )

    code_postal = models.CharField(
        max_length=10,
        blank=True,
        null=True,
        verbose_name="Code postal"
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        verbose_name="Latitude"
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        verbose_name="Longitude"
    )

    def __str__(self):
        return self.username

    @property
    def has_location(self):
        """Vérifie si l'utilisateur a des coordonnées GPS"""
        return self.latitude is not None and self.longitude is not None


class ConstructeurProfile(models.Model):
    """
    Profil public étendu pour les constructeurs.
    Contient les informations visibles par les visiteurs non-connectés.
    """
    SPECIALITE_CHOICES = [
        ('construction_neuve', 'Construction neuve'),
        ('renovation', 'Rénovation'),
        ('extension', 'Extension'),
        ('gros_oeuvre', 'Gros œuvre'),
        ('second_oeuvre', 'Second œuvre'),
        ('tous_corps', 'Tous corps d\'état'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='constructeur_profile',
        limit_choices_to={'role': 'constructor'}
    )

    # === INFORMATIONS ENTREPRISE ===
    nom_entreprise = models.CharField(
        max_length=255,
        verbose_name="Nom de l'entreprise"
    )

    siret = models.CharField(
        max_length=14,
        blank=True,
        null=True,
        verbose_name="SIRET"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Description de l'entreprise"
    )

    logo = models.ImageField(
        upload_to='constructeurs/logos/',
        blank=True,
        null=True,
        verbose_name="Logo"
    )

    # === SPÉCIALITÉS ===
    specialite_principale = models.CharField(
        max_length=50,
        choices=SPECIALITE_CHOICES,
        default='tous_corps',
        verbose_name="Spécialité principale"
    )

    # === ZONE D'INTERVENTION ===
    rayon_intervention = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1), MaxValueValidator(500)],
        verbose_name="Rayon d'intervention (km)"
    )

    # === STATISTIQUES PUBLIQUES ===
    annees_experience = models.PositiveIntegerField(
        default=0,
        verbose_name="Années d'expérience"
    )

    projets_realises = models.PositiveIntegerField(
        default=0,
        verbose_name="Projets réalisés"
    )

    # === VISIBILITÉ ===
    est_visible = models.BooleanField(
        default=True,
        verbose_name="Visible dans la recherche"
    )

    est_verifie = models.BooleanField(
        default=False,
        verbose_name="Profil vérifié"
    )

    # === MÉTADONNÉES ===
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil Constructeur"
        verbose_name_plural = "Profils Constructeurs"

    def __str__(self):
        return self.nom_entreprise

    @property
    def note_moyenne(self):
        """Calcule la note moyenne à partir des avis"""
        from reviews.models import Review
        reviews = Review.objects.filter(constructor=self.user)
        if reviews.exists():
            return round(reviews.aggregate(models.Avg('rating'))['rating__avg'], 1)
        return None

    @property
    def nombre_avis(self):
        """Compte le nombre d'avis"""
        from reviews.models import Review
        return Review.objects.filter(constructor=self.user).count()
