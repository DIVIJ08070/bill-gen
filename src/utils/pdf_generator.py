"""Render an invoice to a PDF file with ReportLab."""
import os
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.models.company import Company
from src.models.customer import Customer
from src.models.invoice import Invoice

ACCENT = colors.HexColor("#2563eb")
LIGHT = colors.HexColor("#f1f5f9")
MUTED = colors.HexColor("#64748b")


def _money(value: float, currency: str = "$") -> str:
    return f"{currency}{value:,.2f}"


def _address_lines(entity) -> list[str]:
    lines = []
    if getattr(entity, "address", None):
        lines.append(entity.address)
    city_state = " ".join(
        part
        for part in [
            getattr(entity, "city", None),
            getattr(entity, "state", None),
            getattr(entity, "zip_code", None),
        ]
        if part
    )
    if city_state:
        lines.append(city_state)
    if getattr(entity, "country", None):
        lines.append(entity.country)
    if getattr(entity, "phone", None):
        lines.append(f"Phone: {entity.phone}")
    if getattr(entity, "email", None):
        lines.append(entity.email)
    return lines


def generate_invoice_pdf(
    invoice: Invoice,
    customer: Customer,
    company: Optional[Company],
    output_path: str,
) -> str:
    """Write the invoice PDF to ``output_path`` and return that path."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Invoice {invoice.invoice_number}",
    )

    styles = getSampleStyleSheet()
    normal = styles["Normal"]
    normal.fontSize = 9
    small = ParagraphStyle("small", parent=normal, fontSize=8, textColor=MUTED)
    h_company = ParagraphStyle(
        "company", parent=normal, fontSize=16, leading=20, textColor=ACCENT,
        fontName="Helvetica-Bold",
    )
    h_title = ParagraphStyle(
        "title", parent=normal, fontSize=26, leading=28, alignment=2,
        textColor=colors.HexColor("#0f172a"), fontName="Helvetica-Bold",
    )
    label = ParagraphStyle("label", parent=small, fontName="Helvetica-Bold")

    elements: list = []

    # ---- Header: company (left) + INVOICE title (right) ----
    company_name = company.name if company else "Your Company"
    left_cells = [Paragraph(company_name, h_company)]
    if company:
        for line in _address_lines(company):
            left_cells.append(Paragraph(line, small))
        if company.tax_id:
            left_cells.append(Paragraph(f"Tax ID: {company.tax_id}", small))

    logo_flowable = None
    if company and company.logo_path and os.path.exists(company.logo_path):
        try:
            logo_flowable = Image(company.logo_path, width=40 * mm, height=20 * mm, kind="proportional")
        except Exception:
            logo_flowable = None

    right_cells = [Paragraph("INVOICE", h_title)]
    if logo_flowable is not None:
        left_cells.insert(0, logo_flowable)
        left_cells.insert(1, Spacer(1, 4))

    header = Table(
        [[left_cells, right_cells]],
        colWidths=[doc.width * 0.55, doc.width * 0.45],
    )
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elements.append(header)
    elements.append(Spacer(1, 16))

    # ---- Meta: Bill To + invoice details ----
    bill_to = [Paragraph("BILL TO", label), Paragraph(customer.name, normal)]
    for line in _address_lines(customer):
        bill_to.append(Paragraph(line, small))

    details_data = [
        [Paragraph("Invoice #", label), Paragraph(invoice.invoice_number, normal)],
        [Paragraph("Issue Date", label), Paragraph(str(invoice.issue_date), normal)],
        [Paragraph("Due Date", label), Paragraph(str(invoice.due_date), normal)],
        [Paragraph("Status", label), Paragraph(invoice.status.upper(), normal)],
    ]
    details = Table(details_data, colWidths=[28 * mm, None])
    details.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )

    meta = Table(
        [[bill_to, details]],
        colWidths=[doc.width * 0.55, doc.width * 0.45],
    )
    meta.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    elements.append(meta)
    elements.append(Spacer(1, 18))

    # ---- Line items ----
    item_rows = [["#", "Description", "Qty", "Unit Price", "Amount"]]
    for idx, item in enumerate(invoice.items, start=1):
        item_rows.append(
            [
                str(idx),
                Paragraph(item.description, normal),
                str(item.quantity),
                _money(item.unit_price),
                _money(item.total),
            ]
        )

    items_table = Table(
        item_rows,
        colWidths=[10 * mm, None, 18 * mm, 28 * mm, 28 * mm],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 12))

    # ---- Totals ----
    totals_rows = [
        ["Subtotal", _money(invoice.subtotal)],
    ]
    if invoice.discount:
        totals_rows.append(["Discount", f"-{_money(invoice.discount)}"])
    totals_rows.append([f"Tax ({invoice.tax_rate:g}%)", _money(invoice.tax_amount)])
    totals_rows.append(["Total", _money(invoice.total)])
    amount_paid = invoice.amount_paid
    if amount_paid:
        totals_rows.append(["Paid", f"-{_money(amount_paid)}"])
        totals_rows.append(["Balance Due", _money(invoice.balance_due)])

    totals = Table(totals_rows, colWidths=[32 * mm, 30 * mm], hAlign="RIGHT")
    total_idx = next(i for i, r in enumerate(totals_rows) if r[0] == "Total")
    totals.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEABOVE", (0, total_idx), (-1, total_idx), 0.75, colors.HexColor("#0f172a")),
                ("FONTNAME", (0, total_idx), (-1, total_idx), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, total_idx), (-1, total_idx), ACCENT),
            ]
        )
    )
    elements.append(totals)

    # ---- Notes ----
    if invoice.notes:
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("NOTES", label))
        elements.append(Paragraph(invoice.notes, small))

    elements.append(Spacer(1, 28))
    elements.append(
        Paragraph("Thank you for your business!", ParagraphStyle(
            "footer", parent=small, alignment=1))
    )

    doc.build(elements)
    return output_path
