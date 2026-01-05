from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import User


class Chantier(models.Model):
    """
    Modèle central représentant un chantier de construction.
    Relie un client (propriétaire) à un constructeur (exécutant).
    Prêt pour intégration Data Science / IA (prévision coûts, suivi avancement).
    """

    # === CHOIX DE STATUT ===
    STATUT_CHOICES = [
        ('planifie', 'Planifié'),
        ('en_cours', 'En cours'),
        ('en_pause', 'En pause'),
        ('termine', 'Terminé'),
        ('annule', 'Annulé'),
    ]

    # === CHOIX DE PRIORITÉ ===
    PRIORITE_CHOICES = [
        ('basse', 'Basse'),
        ('normale', 'Normale'),
        ('haute', 'Haute'),
        ('urgente', 'Urgente'),
    ]

    # === INFORMATIONS GÉNÉRALES ===
    nom = models.CharField(
        max_length=255,
        verbose_name="Nom du chantier"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Description du projet"
    )

    adresse = models.CharField(
        max_length=255,
        verbose_name="Adresse"
    )

    ville = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Ville"
    )

    code_postal = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="Code postal"
    )

    # === RELATIONS UTILISATEURS ===
    client = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='chantiers_client',
        limit_choices_to={'role': 'client'},  # ✅ Sécurité: seuls les clients
        verbose_name="Client"
    )

    constructeur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='chantiers_constructeur',
        limit_choices_to={'role': 'constructor'},  # ✅ Sécurité: seuls les constructeurs
        verbose_name="Constructeur"
    )

    # === DATES ===
    date_debut = models.DateField(
        verbose_name="Date de début"
    )

    date_fin_prevue = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de fin prévue"
    )

    date_fin_reelle = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de fin réelle"
    )

    # === STATUT ET PROGRESSION ===
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='planifie',
        verbose_name="Statut"
    )

    priorite = models.CharField(
        max_length=20,
        choices=PRIORITE_CHOICES,
        default='normale',
        verbose_name="Priorité"
    )

    progression = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="Progression (%)"
    )

    # === DONNÉES FINANCIÈRES (pour IA/Data Science) ===
    budget_prevu = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Budget prévu (€)"
    )

    cout_actuel = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Coût actuel (€)"
    )

    # === MÉTADONNÉES ===
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )

    date_modification = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification"
    )

    class Meta:
        verbose_name = "Chantier"
        verbose_name_plural = "Chantiers"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.nom} - {self.client}"

    # === PROPRIÉTÉS CALCULÉES (utiles pour IA/Dashboard) ===
    @property
    def ecart_budget(self):
        """Écart entre le budget prévu et le coût actuel."""
        return self.budget_prevu - self.cout_actuel

    @property
    def est_en_retard(self):
        """Vérifie si le chantier est en retard."""
        from django.utils import timezone
        if self.date_fin_prevue and self.statut not in ['termine', 'annule']:
            return timezone.now().date() > self.date_fin_prevue
        return False

    @property
    def est_depasse_budget(self):
        """Vérifie si le coût actuel dépasse le budget prévu."""
        return self.cout_actuel > self.budget_prevu


class ChantierPhoto(models.Model):
    """
    Photos de suivi d'un chantier.
    Permet au client de suivre l'avancement à distance.
    """
    
    chantier = models.ForeignKey(
        Chantier,
        on_delete=models.CASCADE,
        related_name='photos',
        verbose_name="Chantier"
    )
    
    image = models.ImageField(
        upload_to='chantiers/photos/%Y/%m/',
        verbose_name="Photo"
    )
    
    titre = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Titre"
    )
    
    description = models.TextField(
        blank=True,
        verbose_name="Description"
    )
    
    date_prise = models.DateField(
        auto_now_add=True,
        verbose_name="Date de prise"
    )
    
    uploaded_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='photos_uploaded',
        verbose_name="Uploadé par"
    )
    
    class Meta:
        verbose_name = "Photo de chantier"
        verbose_name_plural = "Photos de chantier"
        ordering = ['-date_prise']
    
    def __str__(self):
        return f"{self.chantier.nom} - {self.date_prise}"


class ChantierNote(models.Model):
    """
    Notes et commentaires sur l'avancement d'un chantier.
    Permet la communication entre constructeur et client.
    """
    
    TYPE_CHOICES = [
        ('info', 'Information'),
        ('alerte', 'Alerte'),
        ('probleme', 'Problème'),
        ('succes', 'Succès'),
        ('reunion', 'Compte-rendu réunion'),
    ]
    
    chantier = models.ForeignKey(
        Chantier,
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name="Chantier"
    )
    
    type_note = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='info',
        verbose_name="Type"
    )
    
    titre = models.CharField(
        max_length=200,
        verbose_name="Titre"
    )
    
    contenu = models.TextField(
        verbose_name="Contenu"
    )
    
    auteur = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='notes_chantier',
        verbose_name="Auteur"
    )
    
    visible_client = models.BooleanField(
        default=True,
        verbose_name="Visible par le client"
    )
    
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    
    class Meta:
        verbose_name = "Note de chantier"
        verbose_name_plural = "Notes de chantier"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.titre} - {self.chantier.nom}"


class ChantierEvenement(models.Model):
    """
    Timeline des événements importants du chantier.
    Généré automatiquement ou manuellement.
    """
    
    TYPE_CHOICES = [
        ('creation', 'Création du chantier'),
        ('debut', 'Début des travaux'),
        ('progression', 'Mise à jour progression'),
        ('photo', 'Nouvelle photo'),
        ('note', 'Nouvelle note'),
        ('ouvrier_affecte', 'Ouvrier affecté'),
        ('fin', 'Fin des travaux'),
        ('autre', 'Autre'),
    ]
    
    chantier = models.ForeignKey(
        Chantier,
        on_delete=models.CASCADE,
        related_name='evenements',
        verbose_name="Chantier"
    )
    
    type_event = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        verbose_name="Type d'événement"
    )
    
    description = models.CharField(
        max_length=500,
        verbose_name="Description"
    )
    
    date_event = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date"
    )
    
    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ['-date_event']
    
    def __str__(self):
        return f"{self.get_type_event_display()} - {self.chantier.nom}"
