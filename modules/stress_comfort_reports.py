from io import BytesIO
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def build_docx_report(report):
    document = Document()
    document.add_heading("Analisis Survei Stres dan Kenyamanan", 0)
    document.add_paragraph(f"Dibuat: {report['generated_at']}")
    document.add_paragraph(f"Jumlah respons: {report['total_responses']}")
    document.add_paragraph(report["method_note"])

    document.add_heading("Ringkasan Indikator", level=1)
    summary_table = document.add_table(rows=1, cols=4)
    summary_table.style = "Light Shading Accent 1"
    for cell, label in zip(
        summary_table.rows[0].cells,
        ["Indikator", "Pilihan dihitung", "Jumlah", "Persentase"],
    ):
        cell.text = label
    for item in report["indicators"]:
        cells = summary_table.add_row().cells
        cells[0].text = item["label"]
        cells[1].text = item["answers"]
        cells[2].text = f"{item['count']} dari {report['total_responses']}"
        cells[3].text = f"{item['percentage']:.1f}%"

    for section in report["sections"]:
        document.add_heading(section["title"], level=1)
        for question in section["questions"]:
            document.add_heading(question["title"], level=2)
            table = document.add_table(rows=1, cols=3)
            table.style = "Light Shading Accent 1"
            for cell, label in zip(
                table.rows[0].cells,
                ["Jawaban", "Jumlah", "Persentase"],
            ):
                cell.text = label
            for answer in question["answers"]:
                cells = table.add_row().cells
                cells[0].text = answer["answer"]
                cells[1].text = str(answer["count"])
                cells[2].text = f"{answer['percentage']:.1f}%"

    document.add_heading("Catatan", level=1)
    document.add_paragraph(report["privacy_note"])

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def _pdf_table(rows, widths, font_size=8):
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#315F91")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#A8BED8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _pdf_paragraph(value, style):
    return Paragraph(escape(str(value)), style)


def build_pdf_report(report):
    output = BytesIO()
    page_width, _ = A4
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    content_width = page_width - 32 * mm
    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    heading_style = styles["Heading2"]
    question_style = ParagraphStyle(
        "SurveyQuestion",
        parent=styles["Heading3"],
        spaceBefore=8,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        "SurveyCell",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        spaceAfter=0,
    )
    story = [
        Paragraph("Analisis Survei Stres dan Kenyamanan", title_style),
        Spacer(1, 5),
        Paragraph(escape(f"Dibuat: {report['generated_at']}"), styles["BodyText"]),
        Paragraph(
            escape(f"Jumlah respons: {report['total_responses']}"),
            styles["BodyText"],
        ),
        Paragraph(escape(report["method_note"]), styles["BodyText"]),
        Spacer(1, 10),
        Paragraph("Ringkasan Indikator", heading_style),
    ]

    summary_rows = [[
        _pdf_paragraph("Indikator", cell_style),
        _pdf_paragraph("Pilihan dihitung", cell_style),
        _pdf_paragraph("Jumlah", cell_style),
        _pdf_paragraph("Persentase", cell_style),
    ]]
    for item in report["indicators"]:
        summary_rows.append([
            _pdf_paragraph(item["label"], cell_style),
            _pdf_paragraph(item["answers"], cell_style),
            _pdf_paragraph(
                f"{item['count']} dari {report['total_responses']}",
                cell_style,
            ),
            _pdf_paragraph(f"{item['percentage']:.1f}%", cell_style),
        ])
    story.append(_pdf_table(
        summary_rows,
        [
            content_width * 0.27,
            content_width * 0.32,
            content_width * 0.20,
            content_width * 0.21,
        ],
    ))

    for section in report["sections"]:
        story.extend([
            Spacer(1, 10),
            Paragraph(escape(section["title"]), heading_style),
        ])
        for question in section["questions"]:
            story.append(Paragraph(escape(question["title"]), question_style))
            rows = [[
                _pdf_paragraph("Jawaban", cell_style),
                _pdf_paragraph("Jumlah", cell_style),
                _pdf_paragraph("Persentase", cell_style),
            ]]
            for answer in question["answers"]:
                rows.append([
                    _pdf_paragraph(answer["answer"], cell_style),
                    _pdf_paragraph(answer["count"], cell_style),
                    _pdf_paragraph(f"{answer['percentage']:.1f}%", cell_style),
                ])
            story.append(_pdf_table(rows, [
                content_width * 0.68,
                content_width * 0.16,
                content_width * 0.16,
            ]))

    story.extend([
        Spacer(1, 12),
        Paragraph("Catatan", heading_style),
        Paragraph(escape(report["privacy_note"]), styles["BodyText"]),
    ])

    def draw_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(page_width - 16 * mm, 10 * mm, str(doc.page))
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=draw_page_number,
        onLaterPages=draw_page_number,
    )
    return output.getvalue()
