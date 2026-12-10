from decimal import Decimal

import factory

from org.models import Budget, Department, User
from org.roles import Role
from org.services import current_period
from purchasing.models import Approval, POLine, PurchaseOrder
from vendors.models import CatalogItem, Vendor


class DepartmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.Sequence(lambda n: f"Department {n}")


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda u: f"{u.username}@example.com")
    role = Role.REQUESTER
    department = factory.SubFactory(DepartmentFactory)


class BudgetFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Budget

    department = factory.SubFactory(DepartmentFactory)
    period = factory.LazyFunction(current_period)
    amount = Decimal("50000.00")


class VendorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Vendor

    external_id = factory.Sequence(lambda n: f"ACCT-V{n:05d}")
    name = factory.Sequence(lambda n: f"Vendor {n}")
    currency = "USD"


class CatalogItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CatalogItem

    vendor = factory.SubFactory(VendorFactory)
    sku = factory.Sequence(lambda n: f"SKU-{n:05d}")
    name = factory.Sequence(lambda n: f"Item {n}")
    unit_price = Decimal("10.00")
    currency = "USD"


class PurchaseOrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PurchaseOrder
        skip_postgeneration_save = True  # the lines hook saves the recomputed total itself

    department = factory.SubFactory(DepartmentFactory)
    vendor = factory.SubFactory(VendorFactory)
    requested_by = factory.SubFactory(UserFactory, department=factory.SelfAttribute("..department"))
    currency = "USD"
    total = Decimal("0.00")

    @factory.post_generation
    def lines(obj, create, extracted, **kwargs):
        if not create or not extracted:
            return
        POLineFactory.create_batch(int(extracted), po=obj, **kwargs)
        obj.total = sum((ln.line_total for ln in obj.lines.all()), Decimal("0.00"))
        obj.save(update_fields=["total"])

    @factory.post_generation
    def approvals(obj, create, extracted, **kwargs):
        if create and extracted:
            ApprovalFactory.create_batch(int(extracted), po=obj, **kwargs)


class POLineFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = POLine

    po = factory.SubFactory(PurchaseOrderFactory)
    sku = factory.Sequence(lambda n: f"SKU-{n:05d}")
    quantity = 2
    unit_price = Decimal("125.50")


class ApprovalFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Approval

    po = factory.SubFactory(PurchaseOrderFactory)
    approver = factory.SubFactory(UserFactory, role=Role.FINANCE)
