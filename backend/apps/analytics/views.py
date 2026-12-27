import csv
from datetime import timedelta
from django.db.models import Count, DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce, TruncDate
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.models import Role, User
from apps.accounts.permissions import IsAdminRole, IsStrictAdmin
from apps.audit.services import log_audit_event
from apps.catalog.models import Product, Review
from apps.inventory.models import Inventory
from apps.orders.models import Order, OrderItem, ReturnRequest


class AdminDashboardOverviewView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        since = timezone.now() - timedelta(days=days)
        valid_orders = Order.objects.exclude(status=Order.Status.CANCELLED)

        revenue_total = valid_orders.aggregate(
            total=Coalesce(Sum("total_amount"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2))
        )["total"]
        revenue_period = valid_orders.filter(placed_at__gte=since).aggregate(
            total=Coalesce(Sum("total_amount"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2))
        )["total"]
        paid_revenue = valid_orders.filter(payment_status=Order.PaymentStatus.PAID).aggregate(
            total=Coalesce(Sum("total_amount"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2))
        )["total"]

        orders_total = Order.objects.count()
        orders_period = Order.objects.filter(placed_at__gte=since).count()
        pending_orders = Order.objects.filter(
            status__in=[Order.Status.CONFIRMED, Order.Status.PROCESSING, Order.Status.PACKED]
        ).count()
        pending_returns = ReturnRequest.objects.filter(status=ReturnRequest.Status.REQUESTED).count()

        customers_total = User.objects.filter(role=Role.CUSTOMER).count()
        new_customers = User.objects.filter(role=Role.CUSTOMER, created_at__gte=since).count()

        products_total = Product.objects.count()
        low_stock_count = Inventory.objects.filter(
            quantity_on_hand__lte=F("quantity_reserved") + F("low_stock_threshold")
        ).count()
        out_of_stock_count = Inventory.objects.filter(quantity_on_hand__lte=F("quantity_reserved")).count()

        avg_order_value = (revenue_total / orders_total) if orders_total else 0

        daily_sales = (
            valid_orders.filter(placed_at__gte=since)
            .annotate(date=TruncDate("placed_at"))
            .values("date")
            .annotate(
                revenue=Coalesce(Sum("total_amount"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2)),
                orders=Count("id"),
            )
            .order_by("date")
        )

        status_breakdown = list(
            Order.objects.values("status").annotate(count=Count("id")).order_by("-count")
        )

        top_products = list(
            OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
            .values("product_name", "sku")
            .annotate(
                units_sold=Sum("quantity"),
                revenue=Coalesce(Sum("line_total"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2)),
            )
            .order_by("-revenue")[:6]
        )

        category_revenue = list(
            OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
            .filter(product__isnull=False)
            .values(category=F("product__category__name"))
            .annotate(
                revenue=Coalesce(Sum("line_total"), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2)),
                units=Sum("quantity"),
            )
            .order_by("-revenue")
        )

        recent_orders = [
            {
                "id": str(o.id),
                "order_number": o.order_number,
                "customer_name": o.user.full_name or o.user.email,
                "customer_email": o.user.email,
                "status": o.status,
                "status_display": o.get_status_display(),
                "payment_status": o.payment_status,
                "total_amount": str(o.total_amount),
                "placed_at": o.placed_at.isoformat(),
            }
            for o in Order.objects.select_related("user").order_by("-placed_at")[:8]
        ]

        low_stock_alerts = [
            {
                "id": str(inv.id),
                "sku": inv.variant.sku,
                "product_name": inv.variant.product.name,
                "variant_name": inv.variant.name,
                "quantity_available": inv.quantity_available,
                "low_stock_threshold": inv.low_stock_threshold,
            }
            for inv in Inventory.objects.select_related("variant", "variant__product")
            .filter(quantity_on_hand__lte=F("quantity_reserved") + F("low_stock_threshold"))
            .order_by("quantity_on_hand")[:8]
        ]

        return Response(
            {
                "kpis": {
                    "revenue_total": str(round(revenue_total, 2)),
                    "revenue_period": str(round(revenue_period, 2)),
                    "paid_revenue": str(round(paid_revenue, 2)),
                    "orders_total": orders_total,
                    "orders_period": orders_period,
                    "pending_orders": pending_orders,
                    "pending_returns": pending_returns,
                    "avg_order_value": str(round(avg_order_value, 2)),
                    "customers_total": customers_total,
                    "new_customers": new_customers,
                    "products_total": products_total,
                    "low_stock_count": low_stock_count,
                    "out_of_stock_count": out_of_stock_count,
                    "pending_reviews": Review.objects.filter(status=Review.Status.PENDING).count(),
                },
                "sales_series": [
                    {
                        "date": str(row["date"]),
                        "revenue": float(row["revenue"]),
                        "orders": row["orders"],
                    }
                    for row in daily_sales
                ],
                "status_breakdown": status_breakdown,
                "top_products": [
                    {
                        "product_name": p["product_name"],
                        "sku": p["sku"],
                        "units_sold": p["units_sold"],
                        "revenue": float(p["revenue"]),
                    }
                    for p in top_products
                ],
                "category_revenue": [
                    {
                        "category": c["category"],
                        "revenue": float(c["revenue"]),
                        "units": c["units"],
                    }
                    for c in category_revenue
                ],
                "recent_orders": recent_orders,
                "low_stock_alerts": low_stock_alerts,
            }
        )


def _csv_safe(value) -> str:
    """Neutralize spreadsheet formula injection (CWE-1236) in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


class AdminExportOrdersCSVView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="kora-orders.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "Order Number",
            "Invoice Number",
            "Customer Name",
            "Customer Email",
            "Status",
            "Payment Method",
            "Payment Status",
            "Subtotal",
            "Discount",
            "Tax (GST)",
            "Shipping",
            "Total Amount",
            "Placed At",
        ])
        for o in Order.objects.select_related("user").order_by("-placed_at"):
            writer.writerow([
                _csv_safe(o.order_number),
                _csv_safe(o.invoice_number),
                _csv_safe(o.user.full_name),
                _csv_safe(o.user.email),
                _csv_safe(o.status),
                _csv_safe(o.payment_method),
                _csv_safe(o.payment_status),
                str(o.subtotal),
                str(o.discount_amount),
                str(o.tax_amount),
                str(o.shipping_fee),
                str(o.total_amount),
                o.placed_at.isoformat(),
            ])
        log_audit_event(
            action="admin.export_orders_csv",
            resource_type="order",
            description="Exported orders CSV",
            actor=request.user,
            request=request,
        )
        return response


class AdminExportInventoryCSVView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="kora-inventory.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "SKU",
            "Product",
            "Variant",
            "On Hand",
            "Reserved",
            "Available",
            "Low Stock Threshold",
            "Warehouse",
        ])
        for inv in Inventory.objects.select_related("variant", "variant__product").order_by("variant__sku"):
            writer.writerow([
                _csv_safe(inv.variant.sku),
                _csv_safe(inv.variant.product.name),
                _csv_safe(inv.variant.name),
                inv.quantity_on_hand,
                inv.quantity_reserved,
                inv.quantity_available,
                inv.low_stock_threshold,
                _csv_safe(inv.warehouse_location),
            ])
        return response


class AdminExportCustomersCSVView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="kora-customers.csv"'
        writer = csv.writer(response)
        writer.writerow(["Email", "Full Name", "Role", "Verified", "Active", "Orders", "Total Spent", "Joined"])
        qs = User.objects.annotate(
            orders_count=Count("orders"),
            total_spent=Coalesce(
                Sum("orders__total_amount"),
                Value(0),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        ).order_by("-created_at")
        for u in qs:
            writer.writerow([
                _csv_safe(u.email),
                _csv_safe(u.full_name),
                _csv_safe(u.role),
                u.email_verified,
                u.is_active,
                u.orders_count,
                str(u.total_spent),
                u.created_at.isoformat(),
            ])
        log_audit_event(
            action="admin.export_customers_csv",
            resource_type="user",
            description="Exported customers CSV",
            actor=request.user,
            request=request,
        )
        return response
