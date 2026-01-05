from django.db import models
from django.conf import settings

from users.models import User


class Worker(models.Model):
    """
    Modèle représentant un ouvrier/travailleur.
    Lié à un constructeur et peut être affecté à plusieurs chantiers.
    """

    # Choix de postes courants dans le BTP
    POSTE_CHOICES = [
        ('macon', 'Maçon'),
        ('electricien', 'Électricien'),
        ('plombier', 'Plombier'),
        ('peintre', 'Peintre'),
        ('carreleur', 'Carreleur'),
        ('menuisier', 'Menuisier'),
        ('charpentier', 'Charpentier'),
        ('couvreur', 'Couvreur'),
        ('platrier', 'Plâtrier'),
        ('ferronnier', 'Ferronnier'),
        ('grutier', 'Grutier'),
        ('conducteur_engins', 'Conducteur d\'engins'),
        ('chef_chantier', 'Chef de chantier'),
        ('chef_equipe', 'Chef d\'équipe'),
        ('manoeuvre', 'Manœuvre'),
        ('apprenti', 'Apprenti'),
        ('autre', 'Autre'),
    ]

    nom = models.CharField(
        max_length=100,
        verbose_name="Nom"
    )

    prenom = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Prénom"
    )

    poste = models.CharField(
        max_length=100,
        choices=POSTE_CHOICES,
        default='manoeuvre',
        verbose_name="Poste"
    )

    telephone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Téléphone"
    )

    email = models.EmailField(
        blank=True,
        verbose_name="Email"
    )

    date_embauche = models.DateField(
        verbose_name="Date d'embauche"
    )

    salaire_journalier = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Salaire journalier (€)"
    )

    notes = models.TextField(
        blank=True,
        verbose_name="Notes / Remarques"
    )

    constructeur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="workers",
        limit_choices_to={'role': 'constructor'},
        verbose_name="Constructeur",
        null=True,
        blank=True
    )

    # Relation Many-to-Many avec les chantiers
    chantiers = models.ManyToManyField(
        'projects.Chantier',
        related_name='workers',
        blank=True,
        verbose_name="Chantiers affectés"
    )

    actif = models.BooleanField(
        default=True,
        verbose_name="Actif"
    )

    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
        null=True  # Pour les données existantes
    )

    date_modification = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification",
        null=True  # Pour les données existantes
    )

    class Meta:
        verbose_name = "Ouvrier"
        verbose_name_plural = "Ouvriers"
        ordering = ['nom', 'prenom']

    def __str__(self):
        if self.prenom:
            return f"{self.nom} {self.prenom}"
        return self.nom

    @property
    def nom_complet(self):
        """Retourne le nom complet de l'ouvrier."""
        return f"{self.nom} {self.prenom}".strip()

    @property
    def nb_chantiers(self):
        """Nombre de chantiers affectés."""
        return self.chantiers.count()

    @property
    def anciennete_jours(self):
        """Calcule l'ancienneté en jours."""
        from django.utils import timezone
        if self.date_embauche:
            return (timezone.now().date() - self.date_embauche).days
        return 0
