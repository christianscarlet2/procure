from decimal import Decimal

import pytest

from integrations import tasks
from vendors import services
from vendors.models import CatalogItem

from .factories import CatalogItemFactory, VendorFactory

pytestmark = pytest.mark.django_db


def test_catalog_reads_are_cached(django_assert_num_queries):
    vendor = VendorFactory()
    CatalogItemFactory.create_batch(3, vendor=vendor)
    with django_assert_num_queries(1):
        first = services.get_catalog(vendor.pk)
    with django_assert_num_queries(0):
        assert services.get_catalog(vendor.pk) == first


def test_bulk_import_bumps_the_version_and_reads_are_fresh(django_capture_on_commit_callbacks):
    vendor = VendorFactory()
    CatalogItemFactory(vendor=vendor, sku="A", unit_price=Decimal("1.00"))
    assert services.get_catalog(vendor.pk)[0]["unit_price"] == "1.00"
    v1 = services.catalog_version()

    # bulk_create(update_conflicts=True) fires no post_save: exactly the path signals would miss (D10).
    with django_capture_on_commit_callbacks(execute=True):
        services.import_catalog(vendor.pk, [{"sku": "A", "name": "A", "unit_price": "2.00", "currency": "USD"},
                                            {"sku": "B", "name": "B", "unit_price": "3.00", "currency": "USD"}])
    assert services.catalog_version() == v1 + 1
    assert [i["unit_price"] for i in services.get_catalog(vendor.pk)] == ["2.00", "3.00"]


def test_version_is_bumped_only_after_commit(django_capture_on_commit_callbacks):
    vendor = VendorFactory()
    v1 = services.catalog_version()
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        services.import_catalog(vendor.pk, [{"sku": "A", "name": "A", "unit_price": "2.00", "currency": "USD"}])
    assert services.catalog_version() == v1          # readers cannot cache uncommitted data under a new key
    for cb in callbacks:
        cb()
    assert services.catalog_version() == v1 + 1


def test_writes_that_bypass_the_service_are_stale(django_capture_on_commit_callbacks):
    """Documents why every write must go through vendors.services."""
    vendor = VendorFactory()
    CatalogItemFactory(vendor=vendor, sku="A", unit_price=Decimal("1.00"))
    services.get_catalog(vendor.pk)
    CatalogItem.objects.filter(vendor=vendor).update(unit_price=Decimal("9.00"))
    assert services.get_catalog(vendor.pk)[0]["unit_price"] == "1.00"


def test_nightly_reconcile_mirrors_vendors(fake_accounting, django_capture_on_commit_callbacks):
    fake_accounting.vendors = [{"external_id": "ACCT-9", "name": "Globex", "currency": "EUR"}]
    v1 = services.catalog_version()
    with django_capture_on_commit_callbacks(execute=True):
        assert tasks.reconcile_vendors() == 1
    assert services.catalog_version() == v1 + 1
