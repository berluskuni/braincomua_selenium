from django.contrib.postgres.fields import ArrayField
from django.db import models

class Product(models.Model):
    # This model stores detailed product information from the parser
    title = models.CharField(max_length=500, null=True, blank=True)
    link = models.URLField(max_length=1000, blank=True, null=True)
    vendor = models.CharField(max_length=255, null=True, blank=True)
    color = models.CharField(max_length=100, null=True, blank=True)
    memory = models.CharField(max_length=100, null=True, blank=True)
    price = models.CharField(max_length=100, null=True, blank=True)
    original_price = models.CharField(max_length=100, null=True, blank=True)
    sku = models.CharField(max_length=100, null=True, blank=True)
    reviews_count = models.CharField(max_length=50, null=True, blank=True)
    diagonal = models.CharField(max_length=50, null=True, blank=True)
    resolution = models.CharField(max_length=100, null=True, blank=True)
    img_urls = models.TextField(null=True, blank=True)  # Store as string or JSON
    specifications = ArrayField(models.CharField(max_length=100), null=True, blank=True)

    def __str__(self):
        return self.title if self.title else self.link
