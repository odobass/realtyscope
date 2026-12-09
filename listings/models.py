from django.db import models
from django.utils import timezone
from .constants import (
    DISTRICT_CHOICES,
    DISTRICT_LABELS,
    KIND_CHOICES,
    KIND_LABELS,
)


class Listing(models.Model):
    """Жылжымайтын мүлік хабарландыруы."""

    listed_at = models.DateTimeField("Жарияланған уақыты", db_index=True)
    listing_code = models.CharField("Хабарландыру коды", max_length=20, unique=True)
    district = models.CharField("Аудан", max_length=20, choices=DISTRICT_CHOICES)
    kind = models.CharField("Нысан түрі", max_length=20, choices=KIND_CHOICES)
    rooms = models.IntegerField("Бөлме саны", default=0)
    price = models.IntegerField("Бағасы (₸)")
    description = models.CharField("Сипаттама", max_length=255, blank=True)

    class Meta:
        ordering = ["-listed_at"]
        verbose_name = "хабарландыру"
        verbose_name_plural = "хабарландырулар"

    def __str__(self):
        local = timezone.localtime(self.listed_at)
        return f"{local:%d.%m.%Y %H:%M} | {self.listing_code} | {self.district_label}"

    @property
    def district_label(self):
        return DISTRICT_LABELS.get(self.district, self.district)

    @property
    def kind_label(self):
        return KIND_LABELS.get(self.kind, self.kind)

    def is_night(self):
        hour = timezone.localtime(self.listed_at).hour
        return hour >= 22 or hour < 6