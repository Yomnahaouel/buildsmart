from django.db import models
from users.models import User

class Review(models.Model):
    client = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews_given'
    )
    constructor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews_received'
    )
    rating = models.IntegerField()
    comment = models.TextField()

    def __str__(self):
        return f"Note {self.rating}"
