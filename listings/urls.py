from django.urls import path
from . import views

urlpatterns = [

    path("", views.listing_list, name="listing_list"),

    path("listing/<str:code>/", views.listing_detail, name="listing_detail"),

    path("analytics/", views.analytics_page, name="analytics"),

    path("charts/", views.charts_page, name="charts"),

    path("upload/", views.upload, name="upload"),

    path("compare/", views.compare_listings, name="compare_listings"),

    path("compare/toggle/<int:pk>/", views.toggle_compare, name="toggle_compare"),

    path("compare/clear/", views.clear_compare, name="clear_compare"),
]