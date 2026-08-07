"""Shared fpdf2 helpers for the AR module.

Deliberate deviation from the TiezAccountingWebApp, which renders PDFs with
reportlab; the table/section patterns are adapted to fpdf2.
"""

from datetime import datetime
from typing import Optional

from fpdf import FPDF

PAGE_WIDTH = 210  # A4 portrait in mm
MARGIN = 15
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN


class ArPDF(FPDF):
    """A4 PDF base with a document header and page-numbered footer."""

    def __init__(self, title: str, doc_number: str) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=20)
        self._doc_title = title
        self._doc_number = doc_number

    def header(self) -> None:
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 8, self._doc_title, align="C")
        self.ln(4)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 5, f"Document No.: {self._doc_number}", align="R")
        self.ln(7)
        self.set_draw_color(120, 120, 120)
        self.line(MARGIN, self.get_y(), PAGE_WIDTH - MARGIN, self.get_y())
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_draw_color(120, 120, 120)
        self.line(MARGIN, self.get_y(), PAGE_WIDTH - MARGIN, self.get_y())
        self.ln(1)
        self.set_font("Helvetica", "", 8)
        self.cell(0, 8, f"Page {self.page_no()}", align="R")

    @staticmethod
    def money(amount: float) -> str:
        """Format an amount as a currency string for display."""
        return f"PHP {amount:,.2f}"

    @staticmethod
    def format_date(value: datetime) -> str:
        """Format a datetime as YYYY-MM-DD for display."""
        return value.strftime("%Y-%m-%d")

    def section_title(self, label: str) -> None:
        self.ln(3)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(60, 60, 60)
        self.cell(0, 6, label.upper())
        self.set_text_color(0, 0, 0)
        self.ln(6)

    def meta_row(self, label: str, value: str) -> None:
        self.set_font("Helvetica", "B", 9)
        self.cell(35, 5, label)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 5, value)
        self.ln(5.5)

    def render_table(
        self,
        headers: list[str],
        rows: list[list[str]],
        widths: list[float],
        aligns: Optional[list[str]] = None,
    ) -> None:
        """Render a table with a header row and alternating row shading."""
        self.set_font("Helvetica", "B", 8.5)
        self.set_fill_color(220, 220, 220)
        for index, header in enumerate(headers):
            self.cell(widths[index], 7, header, border=1, align="C", fill=True)
        self.ln()
        self.set_font("Helvetica", "", 8.5)
        for row_index, row in enumerate(rows):
            if self.get_y() > 275:
                self.add_page()
                self.set_font("Helvetica", "B", 8.5)
                self.set_fill_color(220, 220, 220)
                for index, header in enumerate(headers):
                    self.cell(widths[index], 7, header, border=1, align="C", fill=True)
                self.ln()
                self.set_font("Helvetica", "", 8.5)
            if row_index % 2 == 1:
                self.set_fill_color(245, 245, 245)
                fill = True
            else:
                fill = False
            for index, cell_text in enumerate(row):
                align = aligns[index] if aligns else "L"
                self.cell(widths[index], 6, cell_text, border=1, align=align, fill=fill)
            self.ln()
        self.ln(2)

    def totals_row(self, label: str, value: str) -> None:
        self.set_font("Helvetica", "B", 10)
        self.cell(CONTENT_WIDTH - 60, 7, label, align="R")
        self.set_font("Helvetica", "B", 10)
        self.cell(60, 7, value, border=1, align="R")
        self.ln(9)
