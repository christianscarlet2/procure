from django.urls import path

from .views import vendor_catalog

urlpatterns = [path("vendors/<int:vendor_id>/catalog/", vendor_catalog, name="vendor-catalog")]
