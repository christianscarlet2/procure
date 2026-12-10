from django.db import models


class Vendor(models.Model):
    """Mirror of the accounting system's vendor record; accounting is the source of truth."""

    external_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    currency = models.CharField(max_length=3)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class CatalogItem(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="catalog_items")
    sku = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["vendor", "sku"], name="catalog_sku_per_vendor"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="catalog_price_non_negative"),
        ]
