"""Wipe the demo database and load a small, consistent company. Run on a schedule by the host."""

from decimal import Decimal

from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from demo import accounting as demo_accounting
from demo.people import PEOPLE
from org.models import Budget, Department, User
from org.services import current_period
from purchasing import services
from vendors import services as vendor_services
from vendors.models import CatalogItem, Vendor

VENDORS = [
    ("ACCT-V00001", "Northwind Hardware", [("NW-LAP-14", "14-inch developer laptop", "1450.00"),
                                           ("NW-MON-27", "27-inch monitor", "320.00"),
                                           ("NW-RACK-42", "42U server rack, installed", "14500.00")]),
    ("ACCT-V00002", "Bluepeak Cloud", [("BP-RI-1Y", "Reserved compute, 1 year", "6000.00")]),
    ("ACCT-V00003", "Harbor Print Co.", [("HP-BRO-A4", "Product brochure, A4", "1.25")]),
    ("ACCT-V00004", "Tallgrass Events", [("TE-BOOTH-10", "Trade show booth, 10x10", "3800.00"),
                                         ("TE-VID-60", "60-second product video", "9500.00")]),
    ("ACCT-V00005", "Oakline Furniture", [("OK-DESK-SIT", "Sit-stand desk", "640.00")]),
]

# (requester, department, vendor external id, [(sku, qty)], what happens to it)
ORDERS = [
    ("riley", "Engineering", "ACCT-V00001", [("NW-LAP-14", 3)], "approve:maya"),
    ("riley", "Engineering", "ACCT-V00005", [("OK-DESK-SIT", 6)], "reject:maya"),
    ("sam", "Marketing", "ACCT-V00004", [("TE-BOOTH-10", 1)], "approve:omar"),
    ("riley", "Engineering", "ACCT-V00002", [("BP-RI-1Y", 1)], "submit"),
    ("riley", "Engineering", "ACCT-V00001", [("NW-RACK-42", 1)], "submit"),
    ("sam", "Marketing", "ACCT-V00003", [("HP-BRO-A4", 2000)], "submit"),
    ("sam", "Marketing", "ACCT-V00004", [("TE-VID-60", 1)], "submit"),
    ("riley", "Engineering", "ACCT-V00001", [("NW-MON-27", 4)], "draft"),
]


class Command(BaseCommand):
    help = "Reset the public demo: flush every table and load the demo company."

    def handle(self, *args, **opts):
        call_command("flush", interactive=False, verbosity=0)
        demo_accounting.set_down(False)
        with transaction.atomic():
            self._seed()
        cache.set("demo:seeded-at", timezone.now().isoformat(), timeout=None)
        self.stdout.write(self.style.SUCCESS("demo seeded"))

    def _seed(self):
        depts = {name: Department.objects.create(name=name) for name in ("Engineering", "Marketing")}
        period = current_period()
        Budget.objects.create(department=depts["Engineering"], period=period, amount=Decimal("25000.00"))
        Budget.objects.create(department=depts["Marketing"], period=period, amount=Decimal("12000.00"))

        people = dict(PEOPLE, sam=dict(first_name="Sam", role="requester", dept="Marketing"))
        users = {}
        for username, p in people.items():
            u = User(username=username, first_name=p["first_name"], role=p["role"],
                     department=depts.get(p["dept"]) if p["dept"] else None)
            u.set_unusable_password()
            u.save()
            users[username] = u
        depts["Engineering"].manager = users["maya"]
        depts["Marketing"].manager = users["omar"]
        for d in depts.values():
            d.save(update_fields=["manager"])

        prices = {}
        vendors = {}
        for ext, name, items in VENDORS:
            vendors[ext] = Vendor.objects.create(external_id=ext, name=name, currency="USD")
            for sku, item, price in items:
                CatalogItem.objects.create(vendor=vendors[ext], sku=sku, name=item, unit_price=Decimal(price),
                                           currency="USD")
                prices[sku] = (item, price)
        transaction.on_commit(vendor_services.bump_catalog_version)

        for who, dept, vendor, lines, fate in ORDERS:
            po = services.create_draft(
                users[who], department_id=depts[dept].pk, vendor_id=vendors[vendor].pk, currency="USD",
                lines=[dict(sku=sku, description=prices[sku][0], quantity=q, unit_price=prices[sku][1])
                       for sku, q in lines])
            if fate == "draft":
                continue
            services.submit(po.pk, users[who])
            if fate.startswith("approve:"):
                services.approve(po.pk, users[fate.split(":")[1]])
            elif fate.startswith("reject:"):
                services.reject(po.pk, users[fate.split(":")[1]], "Desks are covered by the facilities budget.")
