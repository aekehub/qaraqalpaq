"""Builds the sample documents in tests/samples (run once; output is committed)."""
from pathlib import Path
import docx, openpyxl, pptx
from docx.shared import Pt

S = Path(__file__).parent / "samples" / "Ҳүжжетлер"

d = docx.Document()
d.add_heading("Қарақалпақстан Республикасы", 1)
p = d.add_paragraph("Нөкис қаласы — ")
r = p.add_run("пайтахт"); r.bold = True
p.add_run(". Байланыс: info@example.uz, https://example.uz/Нөкис & <тест>")
t = d.add_table(rows=2, cols=2)
t.cell(0, 0).text = "Ат"; t.cell(0, 1).text = "Шымбай"
t.cell(1, 0).text = "Халқы"; t.cell(1, 1).text = "ЧАЙХАНА"
d.sections[0].header.paragraphs[0].text = "Әжинияз атындағы НМПИ"
d.save(S / "Ҳисобот.docx")

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Sheet1"
ws.append(["Қала", "Халқы"]); ws.append(["Нөкис", 330000]); ws.append(["Шымбай", 120000])
ws["D1"] = "=B2+B3"
wb.save(S / "Кесте.xlsx")

pr = pptx.Presentation()
s = pr.slides.add_slide(pr.slide_layouts[1])
s.shapes.title.text = "Жаңа жоба"
s.placeholders[1].text = "Әдеттегиден басқаша идея"
s.notes_slide.notes_text_frame.text = "Үлкен рахмет"
pr.save(S / "Ишки" / "Презентация.pptx")

(S / "хат.txt").write_text("Сәлем! Ертең Нөкиске бараман.\nwww.example.uz", encoding="utf-8")
(S / "Ишки" / "бет.html").write_text(
    '<html><head><style>body{color:red}</style></head><body class="main">'
    '<h1>Қарақалпақ тили</h1><p>Ғарезсизлик&nbsp;күни</p></body></html>', encoding="utf-8")
(S / "сурет.png").write_bytes(b"\x89PNG\r\n\x1a\n")
print("ok")
