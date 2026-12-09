from django.contrib import admin
from .models import Listing


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("listed_at", "listing_code", "district", "kind", "rooms", "price")
    list_filter = ("district", "kind")
    search_fields = ("listing_code", "description")