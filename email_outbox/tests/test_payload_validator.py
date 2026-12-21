from django.test import TestCase

from email_outbox.payload_schema import PayloadValidator


class PayloadValidatorTest(TestCase):

    def setUp(self) -> None:
        return super().setUp()

    def test_validate_email_type_raise_error_when_incorrect_type_is_used(self):

        with self.assertRaisesMessage(
            ValueError,
            "Unsupported email type."
        ):

            PayloadValidator._validate_email_type("incorrect_email_type")

    def test_validate_email_type_does_not_raise_an_error_with_correct_email_types(self):

        EMAIL_TYPES = ["notification", "password_reset", "email_verification"]

        for email_type in EMAIL_TYPES:
            with self.subTest(email_type=email_type):
                try:
                    PayloadValidator._validate_email_type(email_type)
                except ValueError as exc:
                    self.fail(f"PayloadValidator._validate_email_type({email_type}) raised ValidationError unexpectedly: {exc}")
