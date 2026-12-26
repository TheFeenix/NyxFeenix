from rest_framework.routers import SimpleRouter

from .views import TemaViewSet

router = SimpleRouter()
router.register("temas", TemaViewSet, basename="tema")

urlpatterns = router.urls
