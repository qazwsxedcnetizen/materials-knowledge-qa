"""Rebuild the small XLSX fixture from public numeric packaging data, not a price list."""
from pathlib import Path
from openpyxl import Workbook

if __name__ == "__main__":
    book = Workbook()
    sheet = book.active
    sheet.title = "Gris Fleury20"
    sheet.append(["型号", "品名", "尺寸", "每箱片数", "每箱面积", "每箱重量", "每托箱数", "厚度"])
    for code, color in [("MHE1", "米色"), ("MLD5", "白色"), ("MM53", "灰色"),
                        ("MM54", "黑色"), ("MLF2", "灰褐色")]:
        sheet.append([code, color+"瓷砖", "60×60 cm", 2, "0.72 m²", "33.41 kg", 32, "20 mm"])
    sheet.freeze_panes = "C2"
    for c in "ABCDEFGH":
        sheet.column_dimensions[c].width = 17
    book.save(Path(__file__).with_name("specs.xlsx"))
