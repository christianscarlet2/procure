from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from .roles import Role


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="managed_departments",
    )

    def __str__(self) -> str:
        return self.name


class User(AbstractUser):
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.REQUESTER)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="members")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(role__in=Role.values), name="user_role_valid"),
        ]

    def has_role(self, role: Role) -> bool:
        return self.role == role

    @property
    def is_finance(self) -> bool:
        return self.is_superuser or self.has_role(Role.FINANCE)


class Budget(models.Model):
    """Spend allowance for one department in one period ("2026-Q4")."""

    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="budgets")
    period = models.CharField(max_length=7)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    committed = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["department", "period"], name="budget_one_per_period"),
            models.CheckConstraint(condition=models.Q(amount__gte=0), name="budget_amount_non_negative"),
            models.CheckConstraint(condition=models.Q(committed__gte=0), name="budget_committed_non_negative"),
        ]

    def __str__(self) -> str:
        return f"{self.department} {self.period}"

    @property
    def remaining(self) -> Decimal:
        return self.amount - self.committed
