from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "resource_type", "actor_email", "ip_address", "created_at")
    list_filter = ("action", "resource_type")
