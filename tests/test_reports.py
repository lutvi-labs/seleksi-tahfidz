import unittest
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Mm

from modules.report_individual import (
    RADAR_MINIMUM_THRESHOLD,
    build_individual_docx,
    plot_radar_profile,
)
from modules.scoring import score_all


class IndividualReportTests(unittest.TestCase):
    def scored_answers(self, kind):
        answers = {
            "nama": "Contoh Santri",
            "usia": 12,
            "jenis_kelamin": "Perempuan",
            "jenis_santri": kind,
            "memori_jawaban": "Alquran masjid hafalan",
            "memory_arabic_answer": "buku\npena\ncahaya\npintu\nair\nrumah\nmasjid\nalquran",
            "memory_ayah_answer": "إِنَّ اللَّهَ مَعَ الصَّابِرِينَ",
            "memory_color_answer": "Merah, Biru, Hijau",
            "memory_sound_answer": ["Pendek", "Sedang", "Panjang", "Pendek"],
            "motivasi": "Ingin terus belajar",
            "harapan_belajar": "Menambah hafalan"
        }
        for index in range(1, 8):
            answers[f"dass_d{index}"] = 1
            answers[f"dass_a{index}"] = 1
            answers[f"dass_s{index}"] = 1
        for index in range(1, 9):
            answers[f"gs{index}"] = 4
        for index in range(1, 26):
            answers[f"cdrisc{index}"] = 3
        for index in range(1, 6):
            answers[f"rb{index}"] = 0
        if kind == "santri_aktif":
            answers.update({
                "kelas_saat_ini": "2 SMP",
                "lama_mondok_bulan": 18,
                "juz_dikuasai": 5,
                "juz_terjaga": 4,
                "juz_baru_3_bulan": 1,
                "murajaah_menit_per_hari": 45,
                "perasaan_belajar": "Cukup bersemangat",
                "kendala_belajar": "Mengatur waktu"
            })
        return score_all(answers)

    def test_new_student_report_has_readiness_note_and_assessment_charts(self):
        row = self.scored_answers("santri_baru")
        radar = plot_radar_profile(row)
        content = build_individual_docx(row)
        document = Document(BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]

        section = document.sections[0]
        self.assertAlmostEqual(section.page_width / Mm(1), 210, places=1)
        self.assertAlmostEqual(section.page_height / Mm(1), 297, places=1)
        self.assertEqual(section.top_margin, Inches(0.75))
        self.assertEqual(section.bottom_margin, Inches(0.5))
        self.assertEqual(section.left_margin, Inches(0.75))
        self.assertEqual(section.right_margin, Inches(0.5))
        self.assertEqual(
            document.styles["Normal"].paragraph_format.alignment,
            WD_ALIGN_PARAGRAPH.JUSTIFY
        )
        self.assertFalse(document.tables[0].autofit)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    shading = cell._tc.get_or_add_tcPr().find(qn("w:shd"))
                    self.assertIsNotNone(shading)
                    self.assertEqual(shading.get(qn("w:fill")), "FFFFFF")

        self.assertIn("Skor Kesiapan Target 30 Juz", paragraphs)
        self.assertEqual(len(document.inline_shapes), 3)
        self.assertTrue(any("bukan probabilitas" in paragraph for paragraph in paragraphs))
        self.assertEqual(len(radar.data), 2)
        self.assertEqual(radar.data[1].mode, "lines+markers")
        self.assertEqual(radar.data[1].line.dash, "dash")
        self.assertEqual(radar.data[1].line.width, 4)
        self.assertEqual(radar.data[1].marker.size, 8)
        self.assertEqual(set(radar.data[1].r), {RADAR_MINIMUM_THRESHOLD})
        self.assertTrue(any("batas minimal referensi" in paragraph for paragraph in paragraphs))
        self.assertIn("Jawaban per Butir Kuesioner dan Tes Memori", paragraphs)
        report_cells = " ".join(
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        )
        self.assertIn("Kadang-kadang", report_cells)
        self.assertIn("Setuju", report_cells)
        self.assertIn("Tidak Pernah", report_cells)
        self.assertIn("Saya merasa masa depan saya", report_cells)
        self.assertIn("Alquran masjid hafalan", report_cells)
        self.assertIn("Merah, Biru, Hijau", report_cells)
        self.assertIn("Maksud Tes dan Panduan Membaca Skor", paragraphs)
        self.assertIn("DASS-21 (Depresi, Kecemasan, Stres)", report_cells)
        self.assertIn("Grit-8 (Ketekunan)", report_cells)
        self.assertIn("CR-25 (Resiliensi)", report_cells)
        self.assertIn("RB-5 (Respons perilaku)", report_cells)
        self.assertIn("Kategori skor santri: Depresi Sedang, Kecemasan Sedang, Stres Normal", report_cells)
        self.assertIn("Kategori skor santri: Sedang", report_cells)
        self.assertIn("Kategori skor santri: Tinggi", report_cells)
        self.assertIn("bukan tingkat keparahan, diagnosis", report_cells)

    def test_current_student_report_includes_progress_and_extra_chart(self):
        content = build_individual_docx(self.scored_answers("santri_aktif"))
        document = Document(BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]

        self.assertIn("Perkembangan Belajar di Pondok", paragraphs)
        self.assertEqual(len(document.inline_shapes), 4)
        self.assertFalse(any("Skor Kesiapan Target 30 Juz" in paragraph for paragraph in paragraphs))


if __name__ == "__main__":
    unittest.main()
