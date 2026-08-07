"""fpdf2 renderer for the aging of accounts receivable report."""

from src.reports.aging import BUCKETS, AgingReport
from src.reports.base import CONTENT_WIDTH, ArPDF


def render_aging_pdf(report: AgingReport) -> bytes:
    """Render the aging report as a per-customer summary PDF."""
    pdf = ArPDF(title="AGING OF ACCOUNTS RECEIVABLE", doc_number=f"As of {report.as_of}")
    pdf.add_page()

    bucket_keys = list(BUCKETS)
    labels = [BUCKETS[key][0] for key in bucket_keys]

    headers = ["Customer", "Code", *labels, "Total"]
    base_width = CONTENT_WIDTH - 40
    name_width = base_width * 0.32
    code_width = base_width * 0.08
    amount_width = base_width * 0.12
    widths = [name_width, code_width, *[amount_width] * len(bucket_keys), amount_width]
    aligns = ["L", "C", *["R"] * (len(bucket_keys) + 1)]

    rows = []
    for summary in report.customer_summaries:
        rows.append(
            [
                summary.name[:40],
                summary.code,
                *[pdf.money(summary.buckets.get(key, 0.0)) for key in bucket_keys],
                pdf.money(summary.total),
            ]
        )
    pdf.render_table(headers, rows, widths, aligns)

    pdf.totals_row("GRAND TOTAL", pdf.money(sum(report.totals.values())))

    pdf.section_title("Notes")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.multi_cell(
        0,
        5,
        "Aging is computed from the invoice due date. Overdue balances are "
        "derived at query time and not persisted.",
    )
    return bytes(pdf.output())
