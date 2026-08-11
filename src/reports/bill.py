"""fpdf2 renderer for the sales invoice (bill) document."""

from src.models import Invoice
from src.reports.base import ArPDF


def render_bill_pdf(invoice: Invoice) -> bytes:
    """Render a sales invoice as a PDF document."""
    pdf = ArPDF(title="SALES INVOICE", doc_number=invoice.invoice_number)
    pdf.add_page()

    customer = invoice.customer
    if customer is not None:
        pdf.section_title("Bill To")
        pdf.meta_row("Customer:", customer.name)
        if customer.tin:
            pdf.meta_row("TIN:", customer.tin)
        if customer.address:
            pdf.meta_row("Address:", customer.address)

    pdf.section_title("Invoice Details")
    pdf.meta_row("Invoice Date:", pdf.format_date(invoice.invoice_date))
    pdf.meta_row("Due Date:", pdf.format_date(invoice.due_date))
    pdf.meta_row("Status:", invoice.status.value)
    pdf.meta_row("Remarks:", invoice.remarks or "-")

    pdf.section_title("Line Items")
    headers = ["No.", "Description", "Qty", "Unit Price", "Amount"]
    widths = [10.0, 95.0, 20.0, 32.0, 33.0]
    aligns = ["C", "L", "R", "R", "R"]
    rows = [
        [
            str(index),
            line.description[:60],
            f"{line.quantity:g}",
            pdf.money(line.unit_price),
            pdf.money(line.amount),
        ]
        for index, line in enumerate(invoice.lines, start=1)
    ]
    pdf.render_table(headers, rows, widths, aligns)

    pdf.totals_row("TOTAL AMOUNT", pdf.money(invoice.total_amount))
    pdf.totals_row("BALANCE", pdf.money(invoice.balance))

    return bytes(pdf.output())
