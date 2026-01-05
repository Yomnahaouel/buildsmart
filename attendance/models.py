from django.db import models
from django.conf import settings
from django.utils import timezone
from workers.models import Worker


class Attendance(models.Model):
    """Daily attendance record for a Worker owned by a Constructor.

    One Attendance per (worker, date, chantier). The record links to the worker,
    the chantier, and optionally the constructor. The date defaults to today.
    """

    STATUS_PRESENT = 'present'
    STATUS_ABSENT = 'absent'
    STATUS_RETARD = 'retard'
    STATUS_DEMI_JOURNEE = 'demi_journee'

    STATUS_CHOICES = (
        (STATUS_PRESENT, 'Présent'),
        (STATUS_ABSENT, 'Absent'),
        (STATUS_RETARD, 'En retard'),
        (STATUS_DEMI_JOURNEE, 'Demi-journée'),
    )

    worker = models.ForeignKey(
        Worker,
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name="Ouvrier"
    )
    
    chantier = models.ForeignKey(
        'projects.Chantier',
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name="Chantier",
        null=True,
        blank=True
    )
    
    date = models.DateField(
        default=timezone.localdate,
        verbose_name="Date"
    )
    
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        verbose_name="Statut"
    )
    
    heure_arrivee = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Heure d'arrivée"
    )
    
    heure_depart = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Heure de départ"
    )
    
    motif = models.TextField(
        blank=True,
        null=True,
        verbose_name="Motif"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        null=True
    )

    class Meta:
        verbose_name = "Présence"
        verbose_name_plural = "Présences"
        ordering = ['-date', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['worker', 'date', 'chantier'],
                name='unique_worker_date_chantier'
            )
        ]

    def __str__(self):
        chantier_nom = self.chantier.nom if self.chantier else "Non assigné"
        return f"{self.worker.nom} - {self.date} - {chantier_nom} ({self.status})"
    
    @property
    def heures_travaillees(self):
        """Calcule les heures travaillées si les heures sont renseignées."""
        if self.heure_arrivee and self.heure_depart:
            from datetime import datetime, timedelta
            debut = datetime.combine(self.date, self.heure_arrivee)
            fin = datetime.combine(self.date, self.heure_depart)
            diff = fin - debut
            return diff.total_seconds() / 3600  # En heures
        return 0
    
    @property
    def salaire_jour(self):
        """Calcule le salaire de la journée basé sur le statut."""
        if not self.worker.salaire_journalier:
            return 0
        
        salaire = self.worker.salaire_journalier
        if self.status == self.STATUS_PRESENT:
            return salaire
        elif self.status == self.STATUS_DEMI_JOURNEE:
            return salaire / 2
        elif self.status == self.STATUS_RETARD:
            return salaire * 0.9  # -10% pour retard
        return 0  # Absent
