from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class PromoCode(models.Model):
    code = models.CharField("Промокод", max_length=32, unique=True)
    discount_percent = models.PositiveSmallIntegerField(
        "Знижка (%)",
        validators=[MinValueValidator(1), MaxValueValidator(90)],
    )
    valid_from = models.DateTimeField("Дійсний з")
    valid_to = models.DateTimeField("Дійсний до")
    active = models.BooleanField("Активний", default=True)

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоди"
        ordering = ["-valid_from"]

    def __str__(self):
        return f"{self.code} (-{self.discount_percent}%)"

    def is_valid_now(self):
        now = timezone.now()
        return self.active and self.valid_from <= now <= self.valid_to