from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255, blank=True, default="")
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    stock = models.PositiveIntegerField(null=True, blank=True)
    description = models.TextField(blank=True, default="")
    body_text = models.TextField(blank=True, default="")
    cover_url = models.URLField(max_length=500, blank=True, default="")
    source_url = models.URLField(max_length=500, blank=True, default="", db_index=True)

    genre = models.CharField(max_length=100, blank=True, default="")
    summary = models.TextField(blank=True, default="")
    sentiment = models.CharField(max_length=20, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
