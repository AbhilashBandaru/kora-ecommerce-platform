from decimal import Decimal
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from apps.promotions.models import StoreConfig


def generate_invoice_pdf(order) -> bytes:
    """Generate a clean GST-ready PDF tax invoice for an order."""
    store = StoreConfig.get_solo()
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "InvoiceTitle", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#141413")
    )
    muted_style = ParagraphStyle(
        "Muted", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#6B6862")
    )
    normal = styles["Normal"]

    elements = [
        Paragraph(f"{store.store_name} — Tax Invoice", title_style),
        Paragraph(f"GSTIN: {store.gst_number} | {store.support_email} | {store.support_phone}", muted_style),
        Spacer(1, 10),
    ]

    meta_data = [
        ["Invoice Number:", order.invoice_number or f"INV-{order.order_number}", "Order Number:", order.order_number],
        ["Order Date:", order.placed_at.strftime("%d %b %Y"), "Payment Status:", order.get_payment_status_display()],
        ["Payment Method:", order.get_payment_method_display(), "Order Status:", order.get_status_display()],
    ]
    meta_table = Table(meta_data, colWidths=[32 * mm, 55 * mm, 32 * mm, 55 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#141413")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F4F0")),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E2DC")),
            ]
        )
    )
    elements.extend([meta_table, Spacer(1, 12)])

    addr = order.shipping_address or {}
    addr_lines = "<br/>".join(
        filter(
            None,
            [
                f"<b>Ship To:</b> {addr.get('recipient_name', '')}",
                addr.get("line1", ""),
                addr.get("line2", ""),
                f"{addr.get('city', '')}, {addr.get('state', '')} - {addr.get('postal_code', '')}",
                f"{addr.get('country', 'India')} | Phone: {addr.get('phone', '')}",
            ],
        )
    )
    elements.extend([Paragraph(addr_lines, normal), Spacer(1, 12)])

    rows = [["Item", "SKU", "HSN", "Qty", "Unit Price", "GST", "Total (INR)"]]
    for item in order.items.all():
        rows.append(
            [
                f"{item.product_name}\n({item.variant_name})",
                item.sku,
                item.hsn_code or "-",
                str(item.quantity),
                f"{item.unit_price:,.2f}",
                f"{item.tax_rate:.0f}%\n({item.tax_amount:,.2f})",
                f"{item.line_total:,.2f}",
            ]
        )

    items_table = Table(rows, colWidths=[56 * mm, 26 * mm, 16 * mm, 12 * mm, 22 * mm, 22 * mm, 24 * mm])
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#141413")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E5E2DC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.extend([items_table, Spacer(1, 12)])

    totals = [
        ["Subtotal (incl. tax base):", f"INR {order.subtotal:,.2f}"],
        ["Discount:", f"- INR {order.discount_amount:,.2f}"],
        ["CGST:", f"INR {order.cgst_amount:,.2f}"],
        ["SGST:", f"INR {order.sgst_amount:,.2f}"],
        ["Shipping:", f"INR {order.shipping_fee:,.2f}"],
    ]
    if order.cod_fee > Decimal("0.00"):
        totals.append(["COD Fee:", f"INR {order.cod_fee:,.2f}"])
    totals.append(["Grand Total:", f"INR {order.total_amount:,.2f}"])

    totals_table = Table(totals, colWidths=[128 * mm, 50 * mm])
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -2), 9),
                ("FONTSIZE", (0, -1), (-1, -1), 11),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#141413")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.extend([totals_table, Spacer(1, 18)])
    elements.append(
        Paragraph(
            "This is a computer-generated invoice for demonstration purposes and does not constitute reviewed tax/legal advice.",
            muted_style,
        )
    )

    doc.build(elements)
    return buffer.getvalue()
