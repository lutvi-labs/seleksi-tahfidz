import unittest

from modules.stress_comfort_survey import (
    NO_FRIEND_EXPERIENCE,
    unanswered_required_choices,
    validate_friend_experiences,
)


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


if __name__ == "__main__":
    unittest.main()
