from django.db import models


class Role(models.TextChoices):
    REQUESTER = "requester"
    MANAGER = "manager"
    FINANCE = "finance"
