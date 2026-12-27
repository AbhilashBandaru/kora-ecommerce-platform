from rest_framework import permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import IsAdminRole
from apps.audit.services import log_audit_event
from .models import Coupon, StoreConfig


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [
            "id",
            "code",
            "title",
            "description",
            "discount_type",
            "discount_value",
            "min_order_amount",
            "max_discount_amount",
            "usage_limit",
            "per_user_limit",
            "used_count",
            "starts_at",
            "expires_at",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "used_count", "created_at"]


class PublicStoreConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreConfig
        fields = [
            "store_name",
            "gst_number",
            "default_gst_rate",
            "free_shipping_threshold",
            "standard_shipping_fee",
            "express_shipping_fee",
            "cod_enabled",
            "cod_fee",
            "cod_max_amount",
            "support_email",
            "support_phone",
        ]


class PublicStoreConfigView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(PublicStoreConfigSerializer(StoreConfig.get_solo()).data)


class PublicCouponListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Coupon.objects.filter(is_active=True)[:6]
        return Response(
            [
                {
                    "code": c.code,
                    "title": c.title,
                    "description": c.description,
                    "discount_type": c.discount_type,
                    "discount_value": str(c.discount_value),
                    "min_order_amount": str(c.min_order_amount),
                }
                for c in qs
            ]
        )


class AdminCouponViewSet(viewsets.ModelViewSet):
    serializer_class = CouponSerializer
    permission_classes = [IsAdminRole]
    pagination_class = None
    queryset = Coupon.objects.all().order_by("-created_at")

    def perform_create(self, serializer):
        coupon = serializer.save()
        log_audit_event(
            action="admin.coupon_created",
            resource_type="coupon",
            resource_id=str(coupon.id),
            description=f"Created coupon {coupon.code}",
            actor=self.request.user,
            request=self.request,
        )


class AdminStoreConfigView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(PublicStoreConfigSerializer(StoreConfig.get_solo()).data)

    def patch(self, request):
        config = StoreConfig.get_solo()
        serializer = PublicStoreConfigSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_audit_event(
            action="admin.store_config_updated",
            resource_type="store_config",
            resource_id="default",
            description="Updated store tax/shipping settings",
            changes=serializer.validated_data,
            actor=request.user,
            request=request,
        )
        return Response(serializer.data)
