import unittest
from unittest.mock import MagicMock, patch

from postgrest.types import ReturnMethod

from modules.db_supabase import save_stress_comfort_response
from modules.stress_comfort_survey import (
    NO_FRIEND_EXPERIENCE,
    unanswered_required_choices,
    validate_friend_experiences,
)
from modules.stress_comfort_dashboard import (
    build_local_analysis,
    build_survey_dataframe,
    format_open_answer,
    response_distribution,
    selected_answer_stats,
)
from modules.stress_comfort_reports import build_docx_report, build_pdf_report


class StressComfortSurveyTests(unittest.TestCase):
    def test_no_friend_experience_cannot_be_selected_with_other_experiences(self):
        self.assertTrue(validate_friend_experiences(
            [NO_FRIEND_EXPERIENCE, "Diejek atau disindir"]
        ))

    def test_friend_experience_selection_is_valid_without_no_experience_option(self):
        self.assertIsNone(validate_friend_experiences(
            ["Dikucilkan atau tidak diajak bergabung"]
        ))

    def test_no_friend_experience_option_is_valid_by_itself(self):
        self.assertIsNone(validate_friend_experiences([NO_FRIEND_EXPERIENCE]))

    def test_required_choice_placeholder_is_reported(self):
        self.assertEqual(
            unanswered_required_choices({
                "kenyamanan": "Pilih jawaban",
                "frekuensi": "Sering",
            }),
            ["kenyamanan"],
        )

    @patch("modules.db_supabase.init_supabase")
    def test_anonymous_insert_does_not_request_select_representation(self, init_supabase):
        client = MagicMock()
        init_supabase.return_value = client
        response = {"survey_type": "stress_comfort_al_buruj", "kelas": "7"}

        self.assertTrue(save_stress_comfort_response(response))

        client.table.assert_called_once_with("stress_comfort_surveys")
        client.table.return_value.insert.assert_called_once_with(
            {"data": response},
            returning=ReturnMethod.minimal,
        )


class StressComfortDashboardTests(unittest.TestCase):
    def test_multi_select_distribution_counts_responses_and_percentages(self):
        dataframe = build_survey_dataframe([
            {"data": {"kesulitan": ["Murajaah", "Setoran"]}},
            {"data": {"kesulitan": ["Murajaah"]}},
            {"data": {"kesulitan": []}},
        ])

        counts = response_distribution(dataframe, "kesulitan", multiple=True)
        results = counts.set_index("Jawaban")

        self.assertEqual(results.loc["Murajaah", "Jumlah"], 2)
        self.assertEqual(results.loc["Murajaah", "Persentase"], 66.7)
        self.assertEqual(results.loc["Setoran", "Persentase"], 33.3)

    def test_summary_stats_are_descriptive_of_all_responses(self):
        dataframe = build_survey_dataframe([
            {"data": {"frekuensi_stres": "Sering"}},
            {"data": {"frekuensi_stres": "Sangat sering"}},
            {"data": {"frekuensi_stres": "Jarang"}},
        ])

        self.assertEqual(
            selected_answer_stats(
                dataframe,
                "frekuensi_stres",
                {"Sering", "Sangat sering"},
            ),
            (2, 66.7),
        )

    def test_open_response_formats_old_multi_select_values_as_text(self):
        self.assertEqual(
            format_open_answer(["Ketentuan tidur dan bangun", "Perizinan"]),
            "Ketentuan tidur dan bangun, Perizinan",
        )
        self.assertEqual(format_open_answer("Aturan waktu luang"), "Aturan waktu luang")

    def test_analysis_exports_create_docx_and_pdf_without_open_text(self):
        dataframe = build_survey_dataframe([
            {
                "data": {
                    "frekuensi_stres": "Sering",
                    "perasaan_tahfidz": "Terbebani",
                    "hal_paling_tidak_nyaman": "Nama rahasia yang tidak boleh masuk laporan",
                }
            },
            {"data": {"frekuensi_stres": "Jarang"}},
        ])

        report = build_local_analysis(dataframe)
        docx_content = build_docx_report(report)
        pdf_content = build_pdf_report(report)

        self.assertEqual(report["total_responses"], 2)
        self.assertTrue(docx_content.startswith(b"PK"))
        self.assertTrue(pdf_content.startswith(b"%PDF-"))
        self.assertNotIn(
            "Nama rahasia yang tidak boleh masuk laporan",
            str(report),
        )


if __name__ == "__main__":
    unittest.main()
