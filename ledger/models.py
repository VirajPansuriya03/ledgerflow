from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

positive = MinValueValidator(Decimal("0.01"))


class Transaction(models.Model):
    class Kind(models.TextChoices):
        INCOME = "income"
        EXPENSE = "expense"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="transactions")
    kind = models.CharField(max_length=7, choices=Kind.choices)
    category = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[positive])
    occurred_on = models.DateField()
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-occurred_on", "-id"]
        indexes = [models.Index(fields=["user", "occurred_on"])]


class Budget(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="budgets")
    category = models.CharField(max_length=50)
    monthly_limit = models.DecimalField(max_digits=12, decimal_places=2, validators=[positive])
    alerted_month = models.DateField(null=True, editable=False)

    class Meta:
        ordering = ["category"]
        constraints = [
            models.UniqueConstraint(fields=["user", "category"], name="one_budget_per_category")
        ]
