from django.db import models

class Service(models.Model):
    name = models.CharField(max_length=100)
    price_estimated = models.FloatField()
    duration_estimated = models.IntegerField(help_text="Durée en jours")

    def __str__(self):
        return self.name
