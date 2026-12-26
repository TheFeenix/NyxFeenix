from rest_framework.routers import SimpleRouter

from .views import ApunteViewSet

router = SimpleRouter()
router.register("apuntes", ApunteViewSet, basename="apunte")

urlpatterns = router.urls
