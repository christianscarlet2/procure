"""Vendor writes and cached catalog reads (D10).

Catalog reads are cached under a key that contains a catalog version. Every write path in this
module bumps the version in the same code path as the write, including the bulk import path that
post_save signals would never see. Old keys are never deleted; they age out.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.core.cache import cache
from django.db import transaction

from .models import CatalogItem, Vendor

VERSION_KEY = "catalog:version"
CATALOG_TTL = 60 * 60


def catalog_version() -> int:
    cache.add(VERSION_KEY, 1, timeout=None)
    return cache.get(VERSION_KEY) or 1


def bump_catalog_version() -> int:
    cache.add(VERSION_KEY, 1, timeout=None)
    return cache.incr(VERSION_KEY)


def catalog_key(vendor_id: int) -> str:
    return f"catalog:v{catalog_version()}:vendor:{vendor_id}"


def get_catalog(vendor_id: int) -> list[dict[str, Any]]:
    key = catalog_key(vendor_id)
    items = cache.get(key)
    if items is None:
        items = [
            {"sku": i.sku, "name": i.name, "unit_price": str(i.unit_price), "currency": i.currency}
            for i in CatalogItem.objects.filter(vendor_id=vendor_id).order_by("sku")
        ]
        cache.set(key, items, CATALOG_TTL)
    return items


def upsert_vendors(rows: Iterable[dict[str, Any]]) -> int:
    objs = [Vendor(external_id=r["external_id"], name=r["name"], currency=r["currency"],
                   is_active=r.get("is_active", True)) for r in rows]
    with transaction.atomic():
        Vendor.objects.bulk_create(objs, update_conflicts=True, unique_fields=["external_id"],
                                   update_fields=["name", "currency", "is_active"])
        transaction.on_commit(bump_catalog_version)
    return len(objs)


def import_catalog(vendor_id: int, rows: Iterable[dict[str, Any]]) -> int:
    objs = [CatalogItem(vendor_id=vendor_id, sku=r["sku"], name=r["name"], unit_price=r["unit_price"],
                        currency=r["currency"]) for r in rows]
    with transaction.atomic():
        CatalogItem.objects.bulk_create(objs, update_conflicts=True, unique_fields=["vendor", "sku"],
                                        update_fields=["name", "unit_price", "currency"])
        transaction.on_commit(bump_catalog_version)
    return len(objs)
