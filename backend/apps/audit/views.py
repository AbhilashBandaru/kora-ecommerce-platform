from rest_framework import serializers, viewsets
from apps.accounts.permissions import IsStrictAdmin
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor_email",
            "action",
            "resource_type",
            "resource_id",
            "description",
            "changes",
            "ip_address",
            "created_at",
        ]


class AdminAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsStrictAdmin]
    filterset_fields = ["action", "resource_type"]
    search_fields = ["actor_email", "action", "description", "resource_id"]
    queryset = AuditLog.objects.all().order_by("-created_at")
