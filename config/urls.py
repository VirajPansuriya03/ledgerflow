from django.contrib import admin
from django.urls import include, path
from ledger.api import SummaryView, router

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/summary/", SummaryView.as_view(), name="summary"),
    path("api/", include(router.urls)),
]
