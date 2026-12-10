from rest_framework.routers import SimpleRouter

from .views import POViewSet

router = SimpleRouter()
router.trailing_slash = "/?"  # /purchase-orders/4821/approve and .../approve/ both resolve
router.register("purchase-orders", POViewSet, basename="purchase-order")

urlpatterns = router.urls
