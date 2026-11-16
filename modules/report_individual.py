import io
import re
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

from modules.memory_tests import ARABIC_MEMORY_WORDS
from modules.survey_questions import (
    DASS_OPTIONS,
    DASS_QUESTIONS,
    GRIT_OPTIONS,
    GRIT_QUESTIONS,
    RB_OPTIONS,
    RB_QUESTIONS,
    RESILIENCE_OPTIONS,
    RESILIENCE_QUESTIONS,
)

RADAR_MINIMUM_THRESHOLD = 70
REPORT_BLUE = "315F91"
REPORT_RULE_BLUE = "A8BED8"


def get_col(row, keys, default=0.0):
    if isinstance(row, pd.Series):
        row = row.to_dict()
    if not isinstance(row, dict):
        return default

    clean_row = {str(key).strip().lower(): value for key, value in row.items()}
    for key in keys:
        value = clean_row.get(str(key).strip().lower())
        if value is None or pd.isna(value):
            continue
        if isinstance(default, float):
            try:
                return float(value)
            except (TypeError, ValueError):
                continue
        if isinstance(default, int):
            try:
                return int(float(value))
            except (TypeError, ValueError):
                continue
        return str(value)
    return default


def _readiness_dimensions(row):
    dep = get_col(row, ["DASS_Depresi"], 0.0)
    anxiety = get_col(row, ["DASS_Anxiety"], 0.0)
    stress = get_col(row, ["DASS_Stress"], 0.0)
    grit = get_col(row, ["Grit_Score"], 0.0)
    resilience = get_col(row, ["CDRISC_Score"], 0.0)
    memory = get_col(row, ["Memori_Score"], 0.0)
    behavior = get_col(row, ["RB_Score"], 0.0)
    return {
        "Kesejahteraan\n(berdasarkan DASS)": max(0, 100 - ((dep + anxiety + stress) / 126 * 100)),
        "Ketekunan\n(Grit)": max(0, min(100, grit / 5 * 100)),
        "Resiliensi": max(0, min(100, resilience)),
        "Memori": max(0, min(100, memory / 10 * 100)),
        "Perilaku\n(non-RB)": max(0, min(100, 100 - behavior * 20)),
    }


def plot_radar_profile(row):
    dimensions = _readiness_dimensions(row)
    categories = list(dimensions)
    values = list(dimensions.values())
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values + [values[0]],
        theta=categories + [categories[0]],
        name="Profil asesmen",
        fill="toself",
        line=dict(color="#1b5e20", width=3),
        fillcolor="rgba(27, 94, 32, 0.25)"
    ))
    fig.add_trace(go.Scatterpolar(
        r=[RADAR_MINIMUM_THRESHOLD] * (len(categories) + 1),
        theta=categories + [categories[0]],
        name=f"Batas minimal referensi ({RADAR_MINIMUM_THRESHOLD})",
        mode="lines+markers",
        line=dict(color="#d00000", width=4, dash="dash"),
        marker=dict(color="#d00000", size=8, symbol="diamond"),
        hovertemplate="Batas minimal referensi: %{r:.0f}/100<extra></extra>"
    ))
    fig.update_layout(
        title="Profil Dimensi Asesmen (Skala 0-100)",
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        margin=dict(l=40, r=40, t=55, b=35),
        height=380
    )
    return fig


def plot_dass_bar(row):
    categories = ["Depresi", "Kecemasan", "Stres"]
    scores = [
        get_col(row, ["DASS_Depresi"], 0.0),
        get_col(row, ["DASS_Anxiety"], 0.0),
        get_col(row, ["DASS_Stress"], 0.0)
    ]
    fig = go.Figure(go.Bar(
        x=categories,
        y=scores,
        marker_color=["#4c956c", "#e9c46a", "#e76f51"],
        text=[f"{score:.0f}" for score in scores],
        textposition="auto"
    ))
    fig.update_layout(
        title="Skor DASS-21 per Dimensi (0-42)",
        yaxis=dict(title="Skor", range=[0, 42]),
        height=320,
        margin=dict(l=30, r=30, t=55, b=35),
        showlegend=False
    )
    return fig


def _chart_image(row, chart_type):
    import matplotlib.pyplot as plt

    image = io.BytesIO()
    if chart_type == "radar":
        labels = list(_readiness_dimensions(row))
        values = list(_readiness_dimensions(row).values())
        angles = [index / float(len(labels)) * 2 * 3.14159 for index in range(len(labels))]
        values += values[:1]
        angles += angles[:1]

        figure, axis = plt.subplots(figsize=(7, 5), subplot_kw={"polar": True})
        axis.plot(angles, values, color="#1b5e20", linewidth=2)
        axis.fill(angles, values, color="#2e7d32", alpha=0.2)
        axis.set_xticks(angles[:-1])
        axis.set_xticklabels(labels, fontsize=8)
        axis.set_ylim(0, 100)
        axis.plot(
            angles,
            [RADAR_MINIMUM_THRESHOLD] * len(angles),
            color="#c62828",
            linewidth=1.5,
            linestyle="--",
            label=f"Batas minimal referensi ({RADAR_MINIMUM_THRESHOLD})"
        )
        axis.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), fontsize=8)
        axis.set_title("Profil Dimensi Asesmen (Skala 0-100)", pad=20)
    elif chart_type == "progress":
        labels = ["Hafalan\ndikuasai", "Hafalan\nterjaga", "Hafalan baru\n(3 bulan)"]
        values = [
            get_col(row, ["juz_dikuasai"], 0.0),
            get_col(row, ["juz_terjaga"], 0.0),
            get_col(row, ["juz_baru_3_bulan"], 0.0)
        ]
        figure, axis = plt.subplots(figsize=(7, 3.5))
        axis.bar(labels, values, color=["#2e7d32", "#52b788", "#95d5b2"])
        axis.set_ylabel("Perkiraan jumlah juz")
        axis.set_ylim(0, 30)
        axis.set_title("Ringkasan Progres Hafalan (data yang dilaporkan)")
        axis.grid(axis="y", alpha=0.2)
    elif chart_type == "dass":
        labels = ["Depresi", "Kecemasan", "Stres"]
        values = [
            get_col(row, ["DASS_Depresi"], 0.0),
            get_col(row, ["DASS_Anxiety"], 0.0),
            get_col(row, ["DASS_Stress"], 0.0)
        ]
        figure, axis = plt.subplots(figsize=(7, 3.5))
        axis.bar(labels, values, color=["#4c956c", "#e9c46a", "#e76f51"])
        axis.set_ylabel("Skor (0-42)")
        axis.set_ylim(0, 42)
        axis.set_title("Skor DASS-21 per Dimensi")
        axis.grid(axis="y", alpha=0.2)
    else:
        labels = ["Grit", "Resiliensi", "Memori", "Kesejahteraan"]
        dimensions = _readiness_dimensions(row)
        values = [
            dimensions["Ketekunan\n(Grit)"],
            dimensions["Resiliensi"],
            dimensions["Memori"],
            dimensions["Kesejahteraan\n(berdasarkan DASS)"]
        ]
        figure, axis = plt.subplots(figsize=(7, 3.5))
        axis.bar(labels, values, color=["#2e7d32", "#40916c", "#74c69d", "#95d5b2"])
        axis.set_ylabel("Skala 0-100")
        axis.set_ylim(0, 100)
        axis.set_title("Ringkasan Skor Tes (skala dinormalisasi)")
        axis.grid(axis="y", alpha=0.2)

    figure.tight_layout()
    figure.savefig(image, format="png", dpi=160, bbox_inches="tight")
    plt.close(figure)
    image.seek(0)
    return image


def _add_ai_text(document, text):
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        heading = re.match(r"^#{1,3}\s+(.+)$", line)
        if heading:
            document.add_heading(heading.group(1).replace("**", ""), level=min(line.count("#"), 3))
        elif line.startswith(("- ", "* ")):
            document.add_paragraph(line[2:].replace("**", ""), style="List Bullet")
        else:
            document.add_paragraph(line.replace("**", "").replace("__", ""))


def _saved_response(row, key):
    value = row.get(key) if isinstance(row, dict) else None
    if value is None:
        return "Tidak tercatat"
    if isinstance(value, (list, tuple)):
        return " → ".join(str(item) for item in value) if value else "Tidak diisi"
    if pd.isna(value):
        return "Tidak tercatat"
    if isinstance(value, str):
        return value.strip() or "Tidak diisi"
    return str(value)


def _choice_response(row, key, options):
    value = row.get(key) if isinstance(row, dict) else None
    if value is None or (not isinstance(value, (list, tuple)) and pd.isna(value)):
        return "Tidak tercatat"
    try:
        numeric_value = int(float(value))
    except (TypeError, ValueError):
        return str(value)
    return next(
        (label for label, score in options.items() if score == numeric_value),
        str(value)
    )


def _score_rows(row):
    return [
        ("DASS-21 Depresi", get_col(row, ["DASS_Depresi"], 0.0), "0-42", get_col(row, ["DASS_Kategori_Depresi"], "-")),
        ("DASS-21 Kecemasan", get_col(row, ["DASS_Anxiety"], 0.0), "0-42", get_col(row, ["DASS_Kategori_Anxiety"], "-")),
        ("DASS-21 Stres", get_col(row, ["DASS_Stress"], 0.0), "0-42", get_col(row, ["DASS_Kategori_Stress"], "-")),
        ("Grit-8", get_col(row, ["Grit_Score"], 0.0), "1-5", get_col(row, ["Grit_Kategori"], "-")),
        ("Resiliensi (CR-25)", get_col(row, ["CDRISC_Score"], 0.0), "0-100", get_col(row, ["CDRISC_Kategori"], "-")),
        ("Tes memori kata", get_col(row, ["Memori_Score"], 0.0), "0-10 kata", "-"),
        ("Arti kosakata Arab (eksploratif)", get_col(row, ["Memori_Arab_Score"], 0), "0-8 arti", "-"),
        ("Urutan potongan Al-Baqarah (eksploratif)", get_col(row, ["Memori_Ayat_Score"], 0), "0-1 benar", "-"),
        ("Urutan warna benda (eksploratif)", get_col(row, ["Memori_Warna_Score"], 0), "0-5 posisi", "-"),
        ("Urutan bunyi (eksploratif)", get_col(row, ["Memori_Suara_Score"], 0), "0-4 posisi", "-"),
        ("Indikator respons perilaku (RB-5)", get_col(row, ["RB_Score"], 0.0), "0-5 respons", "-")
    ]


def _assessment_guidance(row):
    categories = {
        "Depresi": get_col(row, ["DASS_Kategori_Depresi"], "Tidak tersedia"),
        "Kecemasan": get_col(row, ["DASS_Kategori_Anxiety"], "Tidak tersedia"),
        "Stres": get_col(row, ["DASS_Kategori_Stress"], "Tidak tersedia"),
    }
    grit_category = get_col(row, ["Grit_Kategori"], "Tidak tersedia")
    resilience_category = get_col(row, ["CDRISC_Kategori"], "Tidak tersedia")
    return [
        (
            "DASS-21 (Depresi, Kecemasan, Stres)",
            "Menggambarkan frekuensi pengalaman perasaan terkait depresi, kecemasan, dan stres selama satu minggu terakhir. Tujuannya sebagai bahan mengenali kebutuhan dukungan, bukan untuk mendiagnosis.",
            (
                "Setiap dimensi terdiri dari 7 butir. Skor dihitung pada rentang 0–42; semakin tinggi skor, semakin sering pengalaman yang ditanyakan dilaporkan. "
                f"Kategori skor santri: Depresi {categories['Depresi']}, Kecemasan {categories['Kecemasan']}, Stres {categories['Stres']}. "
                "Batas kategori aplikasi — Depresi: Normal 0–9, Ringan 10–13, Sedang 14–20, Berat 21–27, Sangat Berat ≥28; "
                "Kecemasan: Normal 0–7, Ringan 8–9, Sedang 10–14, Berat 15–19, Sangat Berat ≥20; "
                "Stres: Normal 0–14, Ringan 15–18, Sedang 19–25, Berat 26–33, Sangat Berat ≥34."
            ),
        ),
        (
            "Grit-8 (Ketekunan)",
            "Menggambarkan ketekunan, usaha untuk tetap menyelesaikan tugas, dan konsistensi minat saat menghadapi kesulitan atau kegiatan yang berulang. Tujuannya membantu memahami pola belajar dan kebutuhan pendampingan.",
            (
                "Skor adalah rata-rata pada rentang 1–5 setelah butir tertentu dibalik skornya; semakin tinggi, semakin kuat kecenderungan ketekunan yang dilaporkan. "
                f"Kategori skor santri: {grit_category}. Aturan aplikasi: Rendah <2,5; Sedang 2,5–<3,5; Tinggi 3,5–<4,5; Sangat Tinggi ≥4,5."
            ),
        ),
        (
            "CR-25 (Resiliensi)",
            "Menggambarkan kemampuan yang dirasakan untuk menyesuaikan diri, bangkit setelah kesulitan, mengelola emosi, mencari dukungan, dan tetap berusaha. Tujuannya mengenali kekuatan serta dukungan yang mungkin dibutuhkan santri.",
            (
                "Skor total berada pada rentang 0–100; semakin tinggi, semakin banyak kemampuan resiliensi yang disetujui dalam jawaban. "
                f"Kategori skor santri: {resilience_category}. Aturan aplikasi: Rendah <50; Sedang 50–<65; Tinggi 65–<80; Sangat Tinggi ≥80."
            ),
        ),
        (
            "Tes memori kata (MV-10)",
            "Melihat kemampuan mengingat kembali kata-kata yang disajikan sebelumnya. Hasilnya merupakan gambaran singkat performa pada tugas tersebut.",
            "Skor 0–10 adalah jumlah kata target yang berhasil diingat; skor lebih tinggi berarti lebih banyak kata target yang diingat pada tes ini.",
        ),
        (
            "Tes arti kosakata Arab",
            "Melihat kemampuan mengingat arti kosakata Arab yang ditanyakan.",
            "Skor 0–8 adalah jumlah arti yang cocok dengan kunci jawaban. Ini merupakan tugas eksploratif, bukan ukuran tunggal kemampuan bahasa atau hafalan.",
        ),
        (
            "Tes urutan potongan ayat",
            "Melihat kemampuan mengingat susunan potongan ayat yang telah dipelajari.",
            "Skor 0 atau 1 menunjukkan apakah urutan yang dipilih sesuai kunci. Ini merupakan tugas eksploratif.",
        ),
        (
            "Tes urutan warna dan bunyi",
            "Melihat kemampuan mengingat urutan rangsangan visual (warna) dan bunyi yang disajikan.",
            "Skor adalah jumlah posisi yang tepat (warna 0–5; bunyi 0–4). Skor lebih tinggi berarti lebih banyak posisi yang cocok pada tugas tersebut; hasilnya eksploratif.",
        ),
        (
            "RB-5 (Respons perilaku)",
            "Mengidentifikasi jawaban pada lima pertanyaan perilaku sensitif sebagai bahan klarifikasi dan percakapan pendampingan yang aman.",
            "Skor 0–5 adalah jumlah jawaban “Pernah”. Skor lebih tinggi berarti lebih banyak butir yang perlu diklarifikasi, bukan tingkat keparahan, diagnosis, atau dasar hukuman/keputusan otomatis. Tinjau jawaban per butir secara bijak dan rahasia.",
        ),
    ]


def _style_report_table(table, column_widths, has_header=True, label_column=False):
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False

    layout = table._tbl.tblPr.first_child_found_in("w:tblLayout")
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        table._tbl.tblPr.append(layout)
    layout.set(qn("w:type"), "fixed")

    table_look = table._tbl.tblPr.first_child_found_in("w:tblLook")
    if table_look is None:
        table_look = OxmlElement("w:tblLook")
        table._tbl.tblPr.append(table_look)
    table_look.set(qn("w:firstRow"), "1" if has_header else "0")
    table_look.set(qn("w:lastRow"), "0")
    table_look.set(qn("w:firstColumn"), "0")
    table_look.set(qn("w:lastColumn"), "0")
    table_look.set(qn("w:noHBand"), "1")
    table_look.set(qn("w:noVBand"), "1")

    borders = table._tbl.tblPr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        table._tbl.tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = borders.find(qn(f"w:{edge}"))
        if border is None:
            border = OxmlElement(f"w:{edge}")
            borders.append(border)
        if edge in ("top", "bottom"):
            border.set(qn("w:val"), "single")
            border.set(qn("w:sz"), "8")
            border.set(qn("w:color"), REPORT_BLUE)
        elif edge == "insideH":
            border.set(qn("w:val"), "single")
            border.set(qn("w:sz"), "4")
            border.set(qn("w:color"), REPORT_RULE_BLUE)
        else:
            border.set(qn("w:val"), "nil")

    for column, width in zip(table.columns, column_widths):
        column.width = Inches(width)

    for row_index, row in enumerate(table.rows):
        row_properties = row._tr.get_or_add_trPr()
        if has_header and row_index == 0:
            repeat_header = OxmlElement("w:tblHeader")
            repeat_header.set(qn("w:val"), "true")
            row_properties.append(repeat_header)
        row_properties.append(OxmlElement("w:cantSplit"))

        for cell_index, cell in enumerate(row.cells):
            cell.width = Inches(column_widths[cell_index])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell_properties = cell._tc.get_or_add_tcPr()
            margins = cell_properties.first_child_found_in("w:tcMar")
            if margins is None:
                margins = OxmlElement("w:tcMar")
                cell_properties.append(margins)
            for side, value in (("top", 70), ("start", 90), ("bottom", 70), ("end", 90)):
                margin = margins.find(qn(f"w:{side}"))
                if margin is None:
                    margin = OxmlElement(f"w:{side}")
                    margins.append(margin)
                margin.set(qn("w:w"), str(value))
                margin.set(qn("w:type"), "dxa")

            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
                for run in paragraph.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(9)
                    if has_header and row_index == 0:
                        run.bold = True
                        run.font.color.rgb = RGBColor.from_string(REPORT_BLUE)
                    elif label_column and cell_index == 0:
                        run.bold = True
                        run.font.color.rgb = RGBColor.from_string(REPORT_BLUE)

            shading = cell_properties.find(qn("w:shd"))
            if shading is None:
                shading = OxmlElement("w:shd")
                cell_properties.append(shading)
            shading.set(qn("w:val"), "clear")
            shading.set(qn("w:color"), "auto")
            shading.set(qn("w:fill"), "FFFFFF")


def _style_report_document(document):
    section = document.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.5)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.08

    for style_name, size, before, after in (
        ("Heading 1", 12, 12, 4),
        ("Heading 2", 10.5, 8, 3),
    ):
        style = document.styles[style_name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(REPORT_BLUE)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    title_style = document.styles["Title"]
    title_style.font.name = "Arial"
    title_style.font.size = Pt(19)
    title_style.font.bold = False
    title_style.font.color.rgb = RGBColor.from_string("1F3B62")
    title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_style.paragraph_format.space_after = Pt(8)


def _add_questionnaire_responses(document, row):
    document.add_heading("Jawaban per Butir Kuesioner dan Tes Memori", level=1)
    document.add_paragraph(
        "Bagian ini merangkum respons yang diberikan peserta untuk membantu persiapan wawancara. "
        "Jawaban psikologis dan perilaku bersifat sensitif, hanya untuk panitia berwenang, dan "
        "bukan diagnosis atau dasar keputusan otomatis."
    )

    questionnaires = [
        ("DASS-21 — Perasaan dalam 1 minggu terakhir", DASS_QUESTIONS, DASS_OPTIONS),
        ("Grit-8 — Ketekunan", GRIT_QUESTIONS, GRIT_OPTIONS),
        ("CR-25 — Resiliensi", RESILIENCE_QUESTIONS, RESILIENCE_OPTIONS),
        ("RB-5 — Respons perilaku", RB_QUESTIONS, RB_OPTIONS),
    ]
    for title, questions, options in questionnaires:
        document.add_heading(title, level=2)
        table = document.add_table(rows=1, cols=2)
        table.style = "Light Shading Accent 1"
        table.rows[0].cells[0].text = "Pertanyaan"
        table.rows[0].cells[1].text = "Jawaban peserta"
        for key, question in questions.items():
            cells = table.add_row().cells
            cells[0].text = question
            cells[1].text = _choice_response(row, key, options)
        _style_report_table(table, [5.1, 1.9])

    memory_rows = [
        ("Tes memori kata (MV-10)", _saved_response(row, "memori_jawaban")),
        (
            f"Arti kosakata Arab (urutan soal: {'; '.join(ARABIC_MEMORY_WORDS)})",
            _saved_response(row, "memory_arabic_answer")
        ),
        (
            "Susunan kata nukilan Al-Baqarah 2:153",
            _saved_response(row, "memory_ayah_answer")
        ),
        ("Urutan warna benda, dari kiri ke kanan", _saved_response(row, "memory_color_answer")),
        ("Urutan bunyi yang dipilih", _saved_response(row, "memory_sound_answer")),
    ]
    document.add_heading("Tes Memori", level=2)
    memory_table = document.add_table(rows=1, cols=2)
    memory_table.style = "Light Shading Accent 1"
    memory_table.rows[0].cells[0].text = "Pertanyaan / tugas"
    memory_table.rows[0].cells[1].text = "Jawaban peserta"
    for prompt, answer in memory_rows:
        cells = memory_table.add_row().cells
        cells[0].text = prompt
        cells[1].text = answer
    _style_report_table(memory_table, [5.1, 1.9])


def build_individual_docx(row, ai_text=""):
    document = Document()
    _style_report_document(document)

    kind = get_col(row, ["Jenis_Santri", "jenis_santri"], "santri_baru")
    is_current = kind == "santri_aktif"
    title = "LAPORAN ASESMEN SANTRI AKTIF" if is_current else "LAPORAN ASESMEN SANTRI BARU"
    heading = document.add_paragraph(style="Title")
    heading.add_run(title)
    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_border = OxmlElement("w:pBdr")
    title_rule = OxmlElement("w:bottom")
    title_rule.set(qn("w:val"), "single")
    title_rule.set(qn("w:sz"), "6")
    title_rule.set(qn("w:space"), "5")
    title_rule.set(qn("w:color"), REPORT_BLUE)
    title_border.append(title_rule)
    heading._p.get_or_add_pPr().append(title_border)
    document.add_paragraph("Target program tahfidz: 30 juz dalam waktu kurang dari 3 tahun")

    name = get_col(row, ["nama", "nama_lengkap", "username"], "-")
    identity = document.add_table(rows=0, cols=2)
    identity.style = "Light Shading Accent 1"
    identity_rows = [
        ("Nama", name),
        ("Usia", f"{get_col(row, ['usia'], '-') } tahun"),
        ("Jenis kelamin", get_col(row, ["jenis_kelamin"], "-")),
        ("Asal sekolah", get_col(row, ["asal_sekolah"], "-")),
        ("Tanggal laporan", datetime.now().strftime("%d-%m-%Y")),
    ]
    if is_current:
        identity_rows.extend([
            ("Kelas saat ini", get_col(row, ["kelas_saat_ini"], "-")),
            ("Lama belajar di pondok", f"{get_col(row, ['lama_mondok_bulan'], 0)} bulan")
        ])
    for label, value in identity_rows:
        cells = identity.add_row().cells
        cells[0].text = label
        cells[1].text = str(value)
    _style_report_table(identity, [1.75, 5.25], has_header=False, label_column=True)

    if not is_current:
        readiness = get_col(row, ["Skor_Kesiapan_30Juz"], 0.0)
        document.add_heading("Skor Kesiapan Target 30 Juz", level=1)
        paragraph = document.add_paragraph()
        run = paragraph.add_run(f"{readiness:.1f}%")
        run.bold = True
        run.font.size = Pt(18)
        run.font.color.rgb = RGBColor(27, 94, 32)
        document.add_paragraph(
            "Skor ini adalah indeks ringkasan berbobot: indikator kondisi psikologis berbasis DASS (25%), "
            "ketekunan (25%), resiliensi (30%), dan memori (20%). Indeks bukan probabilitas "
            "keberhasilan dan bukan keputusan penerimaan, serta belum divalidasi terhadap data "
            "capaian hafalan dari waktu ke waktu. Respons perilaku ditampilkan terpisah sebagai "
            "bahan pendampingan dan tidak mengurangi skor. Keputusan PSB tetap menjadi pertimbangan panitia."
        )

    document.add_heading("Ringkasan Hasil Tes", level=1)
    score_rows = _score_rows(row)
    scores = document.add_table(rows=1, cols=4)
    for cell, label in zip(scores.rows[0].cells, ["Dimensi", "Skor", "Rentang", "Kategori"]):
        cell.text = label
    for label, value, scale, category in score_rows:
        cells = scores.add_row().cells
        cells[0].text = label
        cells[1].text = f"{value:.2f}" if isinstance(value, float) else str(value)
        cells[2].text = scale
        cells[3].text = category
    _style_report_table(scores, [2.4, 0.9, 1.0, 2.7])

    document.add_heading("Maksud Tes dan Panduan Membaca Skor", level=1)
    document.add_paragraph(
        "Instrumen psikologis di aplikasi menggunakan pertanyaan yang disesuaikan untuk konteks peserta. "
        "Kategori berikut mengikuti aturan pengolahan aplikasi, bukan norma diagnosis. Baca hasil bersama "
        "jawaban per butir, kondisi peserta, wawancara, dan observasi."
    )
    guidance_table = document.add_table(rows=1, cols=3)
    guidance_table.style = "Light Shading Accent 1"
    for cell, label in zip(
        guidance_table.rows[0].cells,
        ["Jenis tes", "Maksud dan tujuan", "Cara membaca skor santri"]
    ):
        cell.text = label
    for name, purpose, interpretation in _assessment_guidance(row):
        cells = guidance_table.add_row().cells
        cells[0].text = name
        cells[1].text = purpose
        cells[2].text = interpretation
    _style_report_table(guidance_table, [1.45, 2.35, 3.2])

    document.add_heading("Visualisasi Hasil Asesmen", level=1)
    document.add_paragraph(
        "Grafik menggambarkan skor asesmen dan bukan ambang kelulusan. Variasi tes memori "
        "bersifat eksploratif dan belum menjadi bagian dari skor kesiapan. Garis putus-putus "
        f"pada radar adalah batas minimal referensi {RADAR_MINIMUM_THRESHOLD}/100, bukan ambang kelulusan."
    )
    document.add_picture(_chart_image(row, "radar"), width=Inches(6.1))
    document.add_picture(_chart_image(row, "scores"), width=Inches(6.1))
    document.add_picture(_chart_image(row, "dass"), width=Inches(6.1))

    if is_current:
        document.add_heading("Perkembangan Belajar di Pondok", level=1)
        for label, keys in [
            ("Perkiraan hafalan dikuasai", ["juz_dikuasai"]),
            ("Perkiraan hafalan yang terjaga", ["juz_terjaga"]),
            ("Tambahan hafalan 3 bulan terakhir", ["juz_baru_3_bulan"])
        ]:
            document.add_paragraph(f"{label}: {get_col(row, keys, '-') } juz")
        document.add_paragraph(
            f"Rata-rata murajaah harian: {get_col(row, ['murajaah_menit_per_hari'], '-')} menit"
        )
        document.add_picture(_chart_image(row, "progress"), width=Inches(6.1))

        document.add_heading("Kondisi dan Kebutuhan Dukungan", level=1)
        for label, keys in [
            ("Perasaan saat belajar", ["perasaan_belajar"]),
            ("Kendala yang dirasakan", ["kendala_belajar"]),
            ("Hal yang membuat tetap bersemangat", ["motivasi"]),
            ("Harapan belajar", ["harapan_belajar"])
        ]:
            document.add_paragraph(f"{label}: {get_col(row, keys, '-')}")
    else:
        document.add_heading("Motivasi dan Harapan", level=1)
        document.add_paragraph(f"Motivasi: {get_col(row, ['motivasi'], '-')}")
        document.add_paragraph(f"Harapan belajar: {get_col(row, ['harapan_belajar'], '-')}")

    _add_questionnaire_responses(document, row)

    document.add_heading("Catatan Interpretasi", level=1)
    document.add_paragraph(
        "Instrumen dan indeks dalam laporan ini merupakan bahan pertimbangan pendampingan. "
        "Hasil bukan diagnosis psikologis. Skor perlu ditafsirkan bersama asesmen langsung, "
        "observasi pembimbing, serta data capaian hafalan yang terukur."
    )
    if ai_text.strip():
        document.add_heading("Analisis AI dan Rekomendasi Pendampingan", level=1)
        _add_ai_text(document, ai_text)
        document.add_paragraph(
            "Catatan: keluaran AI merupakan dukungan penyusunan rekomendasi dan perlu ditinjau "
            "oleh panitia atau pembimbing."
        )

    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


def show_individual_report(df_responses):
    st.title("📋 Laporan Individual Santri")
    st.markdown("Laporan hasil asesmen, visualisasi, dan rekomendasi pendampingan. Unduhan tersedia dalam format DOCX yang dapat diedit.")

    if df_responses is None or (isinstance(df_responses, pd.DataFrame) and df_responses.empty):
        st.warning("⚠️ Belum ada data respons peserta yang tersimpan di database Supabase.")
        return

    df = df_responses.copy()
    if "Jenis_Santri" not in df.columns:
        df["Jenis_Santri"] = df.get("jenis_santri", "santri_baru")
    df["Jenis_Santri"] = df["Jenis_Santri"].fillna("santri_baru")
    type_labels = {"santri_baru": "Santri baru", "santri_aktif": "Santri aktif"}
    selected_type = st.selectbox("Jenis laporan", list(type_labels), format_func=type_labels.get)
    df = df[df["Jenis_Santri"] == selected_type]
    if df.empty:
        st.info("Belum ada hasil asesmen untuk jenis santri ini.")
        return

    name_col = next((column for column in ["nama", "nama_lengkap", "username", "Nama_Lengkap"] if column in df.columns), None)
    if not name_col:
        st.error("⚠️ Kolom identifier peserta tidak ditemukan.")
        return

    participants = df[name_col].dropna().astype(str).unique().tolist()
    if not participants:
        st.warning("⚠️ Belum ada santri yang menyelesaikan survei.")
        return
    selected_name = st.selectbox("Pilih nama santri", participants)
    row_data = df[df[name_col].astype(str) == selected_name].iloc[0].to_dict()

    st.markdown("---")
    col_identity, col_score = st.columns(2)
    with col_identity:
        st.subheader("Identitas Santri")
        st.write(f"**Nama:** {get_col(row_data, ['nama', 'nama_lengkap', 'username'], '-')}")
        st.write(f"**Usia:** {get_col(row_data, ['usia'], '-')}")
        if selected_type == "santri_aktif":
            st.write(f"**Kelas:** {get_col(row_data, ['kelas_saat_ini'], '-')}")
            st.write(f"**Lama di pondok:** {get_col(row_data, ['lama_mondok_bulan'], '-') } bulan")
    with col_score:
        if selected_type == "santri_baru":
            readiness = get_col(row_data, ["Skor_Kesiapan_30Juz"], 0.0)
            st.metric("Skor Kesiapan Target 30 Juz", f"{readiness:.1f}%")
            st.caption("Indeks asesmen, bukan probabilitas keberhasilan atau keputusan PSB.")
        else:
            st.metric("Hafalan dikuasai", f"{get_col(row_data, ['juz_dikuasai'], 0.0):g} juz")
            st.metric("Hafalan terjaga", f"{get_col(row_data, ['juz_terjaga'], 0.0):g} juz")

    chart1, chart2 = st.columns(2)
    with chart1:
        st.plotly_chart(plot_radar_profile(row_data), use_container_width=True)
        st.caption(
            f"Garis putus-putus menunjukkan batas minimal referensi {RADAR_MINIMUM_THRESHOLD}/100, "
            "bukan ambang kelulusan."
        )
    with chart2:
        st.plotly_chart(plot_dass_bar(row_data), use_container_width=True)
    st.markdown("#### Rincian Hasil Tes")
    st.dataframe(pd.DataFrame([
        {"Tes": label, "Skor": value, "Rentang": scale, "Kategori": category}
        for label, value, scale, category in _score_rows(row_data)
    ]), hide_index=True, use_container_width=True)
    with st.expander("Maksud tes dan panduan membaca skor"):
        for name, purpose, interpretation in _assessment_guidance(row_data):
            st.markdown(f"**{name}**")
            st.write(purpose)
            st.caption(interpretation)

    if selected_type == "santri_aktif":
        st.markdown("#### Progres dan Refleksi Santri")
        progress_cols = [
            column for column in [
                "juz_dikuasai", "juz_terjaga", "juz_baru_3_bulan",
                "murajaah_menit_per_hari", "perasaan_belajar", "kendala_belajar", "motivasi"
            ] if column in row_data
        ]
        st.dataframe(pd.DataFrame([row_data])[progress_cols], hide_index=True, use_container_width=True)

    st.markdown("---")
    st.subheader("Analisis AI Individual")
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", selected_name).strip("_") or "santri"
    ai_session_key = f"ai_report_{selected_type}_{safe_name}"
    if ai_session_key not in st.session_state:
        st.session_state[ai_session_key] = ""
    if st.button("✨ Buat Analisis dan Rekomendasi AI", type="primary"):
        with st.spinner("AI sedang menyusun rekomendasi pendampingan..."):
            from modules.ai_engine import analyze_individual
            st.session_state[ai_session_key] = analyze_individual(row_data)
    if st.session_state[ai_session_key]:
        st.markdown(st.session_state[ai_session_key])
    else:
        st.caption("Buat analisis AI untuk menambahkan rekomendasi ke laporan.")

    st.markdown("---")
    st.subheader("Unduh Laporan")
    try:
        report_bytes = build_individual_docx(row_data, st.session_state[ai_session_key])
    except Exception as error:
        st.error(f"Gagal membuat dokumen DOCX: {error}")
        return
    st.download_button(
        label="📝 Unduh Laporan Editable (DOCX)",
        data=report_bytes,
        file_name=f"Laporan_Asesmen_{selected_type}_{safe_name}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
