from django.contrib import admin
from .models import Address, CustomerProfile, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "first_name", "last_name", "role", "is_active", "email_verified", "created_at")
    list_filter = ("role", "is_active", "email_verified")
    search_fields = ("email", "first_name", "last_name")


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "preferred_currency", "marketing_opt_in", "gstin")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "label", "recipient_name", "city", "state", "postal_code", "is_default_shipping")
    search_fields = ("recipient_name", "city", "postal_code")
