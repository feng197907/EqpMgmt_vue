"""Unified XLSX export helper.

Produces styled workbooks matching the legacy Flask version: blue header
with white bold text, thin borders, frozen first row, auto-filter and
explicit column widths.  Filenames follow ``<prefix>_YYYYmmdd_HHMMSS.xlsx``.
"""

from datetime import datetime
from io import BytesIO
from typing import List, Sequence, Tuple

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
THIN = Side(style="thin", color="B0B0B0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def export_to_excel_bytes(
    filename_prefix: str,
    sheet_title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence],
    column_widths: Sequence[int],
) -> Tuple[bytes, str]:
    """Build a styled XLSX workbook in memory.

    Returns ``(xlsx_bytes, suggested_filename)``.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title

    ws.append(list(headers))
    for idx, width in enumerate(column_widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER

    for row in rows:
        # 空值写空串，其余保留原始类型（数字/日期在 Excel 里仍可排序汇总，
        # 全转成文本会让筛选与公式失效）
        ws.append(["" if value is None else value for value in row])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=False)

    ws.freeze_panes = "A2"
    if headers:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"

    output = BytesIO()
    wb.save(output)
    filename = f"{filename_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return output.getvalue(), filename
