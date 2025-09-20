from django.db import models

# Create your models here.

class Item(models.Model):
    value = models.CharField(max_length=255)

    def __str__(self):
        return str(self.value)