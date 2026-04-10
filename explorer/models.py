"""
Explorer app models - stores search history and saved places.
"""

from django.db import models
from django.utils import timezone


class SearchHistory(models.Model):
    """Records every location search made by users."""
    query = models.CharField(max_length=255, verbose_name="Search Query")
    results_count = models.IntegerField(default=0, verbose_name="Results Found")
    searched_at = models.DateTimeField(default=timezone.now, verbose_name="Searched At")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP Address")

    class Meta:
        verbose_name = "Search History"
        verbose_name_plural = "Search Histories"
        ordering = ['-searched_at']

    def __str__(self):
        return f'"{self.query}" — {self.results_count} results ({self.searched_at.strftime("%d %b %Y %H:%M")})'


class SavedAttraction(models.Model):
    """Stores tourist attractions that users might want to save."""
    name = models.CharField(max_length=300, verbose_name="Attraction Name")
    description = models.TextField(blank=True, verbose_name="Description")
    image_url = models.URLField(max_length=1000, blank=True, verbose_name="Image URL")
    address = models.CharField(max_length=500, blank=True, verbose_name="Address")
    latitude = models.FloatField(null=True, blank=True, verbose_name="Latitude")
    longitude = models.FloatField(null=True, blank=True, verbose_name="Longitude")
    location_query = models.CharField(max_length=255, verbose_name="Searched Location")
    saved_at = models.DateTimeField(default=timezone.now, verbose_name="Saved At")

    class Meta:
        verbose_name = "Saved Attraction"
        verbose_name_plural = "Saved Attractions"
        ordering = ['-saved_at']

    def __str__(self):
        return f"{self.name} ({self.location_query})"
