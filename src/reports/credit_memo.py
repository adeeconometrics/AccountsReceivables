"""fpdf2 renderer for the credit memo document."""

from src.models import CreditMemo
from src.reports.base import ArPDF


def render_credit_memo_pdf(memo: CreditMemo) -> bytes:
    """Render a credit memo as a PDF document."""
    pdf = ArPDF(title="CREDIT MEMO", doc_number=memo.credit_memo_number)
    pdf.add_page()

    customer = memo.customer
    if customer is not None:
        pdf.section_title("Customer")
        pdf.meta_row("Customer:", customer.name)
        if customer.tin:
            pdf.meta_row("TIN:", customer.tin)

    pdf.section_title("Credit Memo Details")
    pdf.meta_row("Credit Date:", pdf.format_date(memo.credit_date))
    pdf.meta_row("Reference Invoice:", memo.invoice.invoice_number if memo.invoice else "-")
    pdf.meta_row("Status:", memo.status.value)
    pdf.meta_row("Reason:", memo.reason or "-")

    pdf.section_title("Amount")
    pdf.totals_row("CREDIT AMOUNT", pdf.money(memo.amount))

    return bytes(pdf.output())
