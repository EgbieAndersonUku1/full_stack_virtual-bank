from datetime import timedelta
from uuid import uuid4

from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError

from authentication.models import Verification
from email_outbox.models import (
    EmailOutbox,
    EmailOutboxPriority,
    EmailOutboxSupersededReason,
    EmailOutboxType,
    Status,
)
from email_outbox.payload_codec import decrypt_payload
from email_outbox.payload_schema import EmailTypesSchemaName
from email_outbox.services.email_outbox_service import EmailOutboxService
from utils.custom_errors import MissingEmailOutboxFernetKey, UnsupportedSecurityEvent
from utils.security.encryption import Encryption
from utils.custom_errors import InvalidEmailOutBoxPayload


User = get_user_model()


class EmailOutboxServiceTests(TestCase):
    """
    Tests for transactional email outbox service operations.
    """
    def test_create_request_persists_encrypted_pending_record(self):
        """
        Verify that a valid payload is encrypted and persisted
        as a pending email outbox request.
        """

        # GIVEN: A valid notification payload and Fernet key.
        primary_key = Encryption.generate_key()
        scheduled_at = timezone.now()

        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN: A new email outbox request is created.
            result = EmailOutboxService.create_request(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=payload,
                scheduled_at=scheduled_at,
            )

            # THEN: A pending encrypted request exists.
            self.assertIsInstance(result, EmailOutbox)
            self.assertEqual(EmailOutbox.objects.count(), 1)

            record = EmailOutbox.objects.get(pk=result.pk)

            self.assertEqual(record.status, Status.PENDING)
            self.assertEqual(
                record.email_type,
                EmailOutboxType.NOTIFICATION,
            )
            self.assertEqual(
                record.priority,
                EmailOutboxPriority.NORMAL,
            )
            self.assertEqual(record.scheduled_at, scheduled_at)
            self.assertEqual(record.payload_version, 1)
            self.assertEqual(record.attempt_count, 0)
            self.assertEqual(record.claim_version, 0)

            self.assertTrue(record.payload)
            self.assertNotIn("password_changed", record.payload)

            # AND: The original payload can be recovered.
            self.assertEqual(
                decrypt_payload(record.payload),
                payload,
            )

    def test_create_request_rejects_unsupported_email_type(self):
        """
        Verify that an unsupported email type cannot create
        an email outbox record.
        """

        # GIVEN: A valid notification payload.
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        # WHEN: An unsupported email type is supplied.
        with self.assertRaisesMessage(
            ValueError,
            "Unsupported email outbox type.",
        ):
            EmailOutboxService.create_request(
                email_type="marketing",
                payload=payload,
                scheduled_at=timezone.now(),
            )

        # THEN: No outbox record has been created.
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_invalid_payload(self):
        """
        Verify that invalid payloads are rejected without
        creating an email outbox record.
        """

        # GIVEN: A payload containing an unsupported security event.
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "account_locked",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN: The service attempts to create the request.
            with self.assertRaises(UnsupportedSecurityEvent):
                EmailOutboxService.create_request(
                    email_type=EmailOutboxType.NOTIFICATION,
                    payload=payload,
                    scheduled_at=timezone.now(),
                )

        # THEN: No outbox record has been created.
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_missing_encryption_key(self):
        """
        Verify that a request cannot be persisted when its
        payload cannot be encrypted.
        """

        # GIVEN: A valid payload but no configured primary key.
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=None,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN: The request creation operation is attempted.
            with self.assertRaises(MissingEmailOutboxFernetKey):
                EmailOutboxService.create_request(
                    email_type=EmailOutboxType.NOTIFICATION,
                    payload=payload,
                    scheduled_at=timezone.now(),
                )

        # THEN: No outbox record has been created.
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_requests_have_independent_idempotency_keys(self):
        """
        Verify that separate logical requests receive distinct
        identities even when they share a correlation identifier.
        """

        # GIVEN: Two related requests with the same payload.
        correlation_id = uuid4()
        scheduled_at = timezone.now()

        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN: Two independent requests are created.
            first = EmailOutboxService.create_request(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=payload,
                scheduled_at=scheduled_at,
                correlation_id=correlation_id,
            )

            second = EmailOutboxService.create_request(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=payload,
                scheduled_at=scheduled_at,
                correlation_id=correlation_id,
            )

        # THEN: Both requests exist independently.
        self.assertEqual(EmailOutbox.objects.count(), 2)

        self.assertNotEqual(first.pk, second.pk)
        self.assertNotEqual(
            first.idempotency_key,
            second.idempotency_key,
        )

        self.assertEqual(first.correlation_id, correlation_id)
        self.assertEqual(second.correlation_id, correlation_id)

    def test_create_request_preserves_priority_and_correlation_id(self):
        """
        Verify that supplied priority and correlation metadata
        are preserved in the database.
        """

        # GIVEN
        correlation_id = uuid4()

        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN
            result = EmailOutboxService.create_request(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=payload,
                scheduled_at=timezone.now(),
                priority=EmailOutboxPriority.HIGH,
                correlation_id=correlation_id,
            )

        # THEN
        record = EmailOutbox.objects.get(pk=result.pk)

        self.assertEqual(record.priority, EmailOutboxPriority.HIGH)
        self.assertEqual(record.correlation_id, correlation_id)
        self.assertEqual(record.status, Status.PENDING)

    def test_create_request_rejects_invalid_priority(self):
        """
        Verify that unsupported priorities are rejected
        without persisting an outbox request.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        invalid_priorities = [0, 4, True, "2", 2.0, None]

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            for priority in invalid_priorities:
                with self.subTest(priority=priority):

                    # WHEN
                    with self.assertRaisesMessage(
                        TypeError,
                       f"The priority is not an instance of EmailOutboxPriority. Got type {type(priority).__name__}",
                    ):
                        EmailOutboxService.create_request(
                            email_type=EmailOutboxType.NOTIFICATION,
                            payload=payload,
                            scheduled_at=timezone.now(),
                            priority=priority,
                        )

                    # THEN
                    self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_invalid_correlation_id(self):
        """
        Verify that correlation identifiers must be UUID
        instances or None.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        invalid_correlation_ids = [
            "not-a-uuid",
            str(uuid4()),
            123,
            True,
        ]

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            for correlation_id in invalid_correlation_ids:
                with self.subTest(correlation_id=correlation_id):

                    # WHEN
                    with self.assertRaisesMessage(
                        TypeError,
                        f"Correlation id must be None or a UUID. Got type {type(correlation_id).__name__}",
                    ):
                        EmailOutboxService.create_request(
                            email_type=EmailOutboxType.NOTIFICATION,
                            payload=payload,
                            scheduled_at=timezone.now(),
                            correlation_id=correlation_id,
                        )

                    # THEN
                    self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_invalid_scheduled_at(self):
        """
        Verify that scheduling requires a timezone-aware
        datetime instance.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        invalid_scheduled_values = [
            None,
            "2030-01-01T12:00:00Z",
            timezone.now().replace(tzinfo=None),
        ]

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            for scheduled_at in invalid_scheduled_values:
                with self.subTest(scheduled_at=scheduled_at):

                    # WHEN
                    with self.assertRaisesMessage(
                        ValueError,
                        "scheduled_at must be a timezone-aware datetime.",
                    ):
                        EmailOutboxService.create_request(
                            email_type=EmailOutboxType.NOTIFICATION,
                            payload=payload,
                            scheduled_at=scheduled_at,
                        )

                    # THEN
                    self.assertFalse(EmailOutbox.objects.exists())

class EmailOutboxServiceTransactionTests(TransactionTestCase):
    """
    Tests for transaction boundaries, committed persistence
    and rollback behaviour of the email outbox service.
    """

    def test_create_request_commits_with_caller_transaction(self):
        """
        Verify that an email outbox request survives
        successful completion of the caller's transaction.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN
            with transaction.atomic():
                record = EmailOutboxService.create_request(
                    email_type=EmailOutboxType.NOTIFICATION,
                    payload=payload,
                    scheduled_at=timezone.now(),
                )

            # THEN
            persisted_record = EmailOutbox.objects.get(pk=record.pk)

            self.assertEqual(persisted_record.status, Status.PENDING)
            self.assertEqual(
                decrypt_payload(persisted_record.payload),
                payload,
            )

        self.assertEqual(EmailOutbox.objects.count(), 1)

    def test_create_request_rolls_back_with_caller_transaction(self):
        """
        Verify that successful outbox creation is rolled back
        when the caller's transaction subsequently fails.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN
            with self.assertRaisesMessage(
                RuntimeError,
                "Simulated business transaction failure.",
            ):
                with transaction.atomic():

                    record = EmailOutboxService.create_request(
                        email_type=EmailOutboxType.NOTIFICATION,
                        payload=payload,
                        scheduled_at=timezone.now(),
                    )

                    self.assertTrue(
                        EmailOutbox.objects.filter(pk=record.pk).exists()
                    )

                    raise RuntimeError(
                        "Simulated business transaction failure."
                    )

        # THEN
        self.assertFalse(
            EmailOutbox.objects.filter(pk=record.pk).exists()
        )
        self.assertEqual(EmailOutbox.objects.count(), 0)

    def test_validation_failure_rolls_back_caller_transaction(self):
        """
        Verify that a subsequent payload validation failure
        rolls back previously created requests in the same
        caller-owned transaction.
        """

        # GIVEN
        valid_payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        invalid_payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "account_locked",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN
            with self.assertRaises(UnsupportedSecurityEvent):
                with transaction.atomic():

                    record = EmailOutboxService.create_request(
                        email_type=EmailOutboxType.NOTIFICATION,
                        payload=valid_payload,
                        scheduled_at=timezone.now(),
                    )

                    self.assertTrue(
                        EmailOutbox.objects.filter(pk=record.pk).exists()
                    )

                    EmailOutboxService.create_request(
                        email_type=EmailOutboxType.NOTIFICATION,
                        payload=invalid_payload,
                        scheduled_at=timezone.now(),
                    )

        # THEN
        self.assertFalse(
            EmailOutbox.objects.filter(pk=record.pk).exists()
        )
        self.assertEqual(EmailOutbox.objects.count(), 0)

    def test_encryption_failure_rolls_back_caller_transaction(self):
        """
        Verify that a subsequent encryption configuration failure
        rolls back previously created requests in the same
        caller-owned transaction.
        """

        # GIVEN
        payload = {
            "schema_version": 1,
            "template": "security_alert",
            "context": {
                "event": "password_changed",
            },
        }

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            # WHEN
            with self.assertRaises(MissingEmailOutboxFernetKey):
                with transaction.atomic():

                    record = EmailOutboxService.create_request(
                        email_type=EmailOutboxType.NOTIFICATION,
                        payload=payload,
                        scheduled_at=timezone.now(),
                    )

                    self.assertTrue(
                        EmailOutbox.objects.filter(pk=record.pk).exists()
                    )

                    with override_settings(
                        EMAIL_OUTBOX_FERNET_KEY=None,
                    ):
                        EmailOutboxService.create_request(
                            email_type=EmailOutboxType.NOTIFICATION,
                            payload=payload,
                            scheduled_at=timezone.now(),
                        )

        # THEN
        self.assertFalse(
            EmailOutbox.objects.filter(pk=record.pk).exists()
        )
        self.assertEqual(EmailOutbox.objects.count(), 0)


class EmailOutboxServiceVerificationTests(TestCase):
    """
    Tests for verification-related email outbox requests
    and their associated business rules.
    """
    def _create_verification(self) -> Verification:
        user = User.objects.create_user(
            email="transaction-test@example.com",
            username="transaction_test",
            password="TestPassword123!",
        )

        return Verification.objects.create(
            user=user,
            verification_code="123456",
            description="Automated business transaction test",
            expiry_date=timezone.now() + timedelta(minutes=15),
            verification_type=(
                Verification.VerificationType.EMAIL_VERIFICATION
            ),
            status=Verification.Status.PENDING,
        )

    @staticmethod
    def _verification_payload(code: str) -> dict:
        return {
            "schema_version": 1,
            "template": "verify_email",
            "context": {
                "verification_url": (
                    "https://localhost/verify-registration-code/"
                    f"?code={code}"
                ),
            },
        }

    @staticmethod
    def _valid_password_reset_payload() -> dict:
        return {
            "schema_version": 1,
            "template": "reset_password",
            "context": {
                "reset_url": (
                    "https://localhost/password/reset_password/"
                    "outbox_verification_test/example-token/"
                ),
            },
        }

    @staticmethod
    def _valid_verification_payload() -> dict:
        return {
            "schema_version": 1,
            "template": "verify_email",
            "context": {
                "verification_url": (
                    "https://localhost/verify-registration-code/"
                    "?code=123456"
                ),
            },
        }

    def _create_email_verification_request(self) -> EmailOutbox:
        return EmailOutboxService.create_request(
            email_type=EmailOutboxType.EMAIL_VERIFICATION,
            payload=self._valid_verification_payload(),
            scheduled_at=timezone.now(),
            verification=self.verification,
        )

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="outbox-verification-test@example.com",
            username="outbox_verification_test",
            password="TestPassword123!",
        )

        cls.verification = Verification.objects.create(
            user=cls.user,
            verification_code="123456",
            description="Automated email outbox service test",
            expiry_date=timezone.now() + timedelta(minutes=15),
            verification_type=(
                Verification.VerificationType.EMAIL_VERIFICATION
            ),
            status=Verification.Status.PENDING,
        )

    def test_create_request_with_valid_email_verification(self):
        """
        Verify that an encrypted email verification request
        can be created with the correct Verification relationship.
        """

        # GIVEN
        payload = self._valid_verification_payload()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # WHEN
            result = EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=payload,
                scheduled_at=timezone.now(),
                priority=EmailOutboxPriority.CRITICAL,
                verification=self.verification,
            )

            # THEN
            record = EmailOutbox.objects.get(pk=result.pk)

            self.assertEqual(
                record.verification_id,
                self.verification.pk,
            )
            self.assertEqual(
                record.email_type,
                EmailOutboxType.EMAIL_VERIFICATION,
            )
            self.assertEqual(
                record.priority,
                EmailOutboxPriority.CRITICAL,
            )
            self.assertEqual(record.status, Status.PENDING)
            self.assertEqual(
                decrypt_payload(record.payload),
                payload,
            )

        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(Verification.objects.count(), 1)

    def test_email_verification_request_requires_verification(self):
        """
        Verify that an email verification request cannot be
        created without its required Verification relationship.
        """

        # GIVEN
        payload = self._valid_verification_payload()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            with self.assertRaisesMessage(
                ValueError,
                "A verification record is required for this email type."
            ):
                # WHEN no verification is added when email_type = Email Verification
                EmailOutboxService.create_request(
                    email_type=EmailOutboxType.EMAIL_VERIFICATION,
                    payload=payload,
                    scheduled_at=timezone.now(),
                    priority=EmailOutboxPriority.CRITICAL,
                )

            self.assertEqual(EmailOutbox.objects.count(), 0)

    def test_notification_request_rejects_verification_relationship(self):
        """
        Verify that a notification cannot reference
        an authentication verification record.

        In short it reject notification outbox requests
        that include a verification record.

        """
        # GIVEN

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "Notification requests must not reference a verification.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=self.verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_mismatched_verification_type(self):
        """
        Verify that an email verification request cannot reference
        a password reset verification record.
        """

        # GIVEN
        password_verification = Verification.objects.create(
            user=self.user,
            verification_code="654321",
            description="Automated password reset verification test",
            expiry_date=timezone.now() + timedelta(minutes=15),
            verification_type=Verification.VerificationType.PASSWORD_RESET,
            status=Verification.Status.PENDING,
        )

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "Verification type does not match the email outbox type.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=password_verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_invalid_verification_object(self):
        """
        Verify that the service rejects objects that are not
        instances of the Verification model.
        """

        # GIVEN
        invalid_objects = [
            self.user,
            self.verification.pk,
            "verification",
        ]

        # WHEN and invalid verification object
        with self.assertRaisesMessage(
            TypeError,
            "Verification must be an instance of Verification.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=invalid_objects,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_unsaved_verification(self):
        """
        Verify that a verification record must be persisted
        before it can be associated with an outbox request.
        """

        # GIVEN
        unsaved_verification = Verification(
            user=self.user,
            verification_code="654321",
            description="Unsaved verification test",
            expiry_date=timezone.now() + timedelta(minutes=15),
            verification_type=(
                Verification.VerificationType.EMAIL_VERIFICATION
            ),
            status=Verification.Status.PENDING,
        )

        # WHEN and invalid verification object
        with self.assertRaisesMessage(
            ValueError,
            "Verification must be saved before creating an outbox request.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=unsaved_verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_deleted_verification(self):
        """
        Verify that a previously loaded verification object
        cannot be used after its database record is deleted.
        """

        # GIVEN
        verification = self.verification

        Verification.objects.filter(
            pk=verification.pk
        ).delete()

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "Verification record does not exist.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_validates_current_database_verification_type(self):
        """
        Verify that relationship validation uses the current
        database state rather than a stale Python object.
        """

        # GIVEN
        verification = self.verification

        Verification.objects.filter(
            pk=verification.pk
        ).update(
            verification_type=Verification.VerificationType.PASSWORD_RESET
        )

        self.assertEqual(
            verification.verification_type,
            Verification.VerificationType.EMAIL_VERIFICATION,
        )

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "Verification type does not match the email outbox type.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.EMAIL_VERIFICATION,
                payload=self._valid_verification_payload(),
                scheduled_at=timezone.now(),
                verification=verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_with_valid_password_reset_verification(self):
        """
        Verify that a password reset request can be created
        with the correct Verification relationship.
        """

        # GIVEN
        verification = Verification.objects.create(
            user=self.user,
            verification_code="654321",
            description="Automated password reset service test",
            expiry_date=timezone.now() + timedelta(minutes=15),
            verification_type=Verification.VerificationType.PASSWORD_RESET,
            status=Verification.Status.PENDING,
        )

        payload = self._valid_password_reset_payload()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # WHEN
            result = EmailOutboxService.create_request(
                email_type=EmailOutboxType.PASSWORD_RESET,
                payload=payload,
                scheduled_at=timezone.now(),
                priority=EmailOutboxPriority.CRITICAL,
                verification=verification,
            )

            # THEN
            record = EmailOutbox.objects.get(pk=result.pk)

            self.assertEqual(record.verification_id, verification.pk)
            self.assertEqual(
                record.email_type,
                EmailOutboxType.PASSWORD_RESET,
            )
            self.assertEqual(record.status, Status.PENDING)
            self.assertEqual(record.payload_version, 1)
            self.assertEqual(decrypt_payload(record.payload), payload)

        self.assertEqual(EmailOutbox.objects.count(), 1)

    def test_password_reset_request_requires_verification(self):
        """
        Verify that password reset requests require a
        Verification relationship.
        """

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "A verification record is required for this email type.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.PASSWORD_RESET,
                payload=self._valid_password_reset_payload(),
                scheduled_at=timezone.now(),
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_password_reset_request_rejects_email_verification(self):
        """
        Verify that a password reset request cannot reference
        an email registration verification record.
        """

        # WHEN
        with self.assertRaisesMessage(
            ValueError,
            "Verification type does not match the email outbox type.",
        ):
            EmailOutboxService.create_request(
                email_type=EmailOutboxType.PASSWORD_RESET,
                payload=self._valid_password_reset_payload(),
                scheduled_at=timezone.now(),
                verification=self.verification,
            )

        # THEN
        self.assertFalse(EmailOutbox.objects.exists())

    def test_create_request_rejects_existing_pending_request(self):
        """
        Verify that a second active request cannot be created
        for the same verification record.
        """

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # GIVEN
            first = self._create_email_verification_request()
            original_payload = first.payload

            # WHEN
            with self.assertRaisesMessage(
                ValueError,
                "An active outbox request already exists for this verification.",
            ):
                self._create_email_verification_request()

        # THEN
        first.refresh_from_db()

        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(first.status, Status.PENDING)
        self.assertEqual(first.payload, original_payload)

    def test_create_request_rejects_existing_processing_request(self):
        """
        Verify that a new request cannot be created while an
        existing request for the same verification is processing.
        """

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # GIVEN
            first = self._create_email_verification_request()
            original_payload = first.payload
            now = timezone.now()
            worker_id = uuid4()

            EmailOutbox.objects.filter(pk=first.pk).update(
                status=Status.PROCESSING,
                claim_version=1,
                processing_worker_id=worker_id,
                processing_started_at=now,
                processing_lease_expires_at=now + timedelta(minutes=2),
                processing_deadline_at=now + timedelta(minutes=5),
            )

            # WHEN
            with self.assertRaisesMessage(
                ValueError,
                "An active outbox request already exists for this verification.",
            ):
                self._create_email_verification_request()

        # THEN
        first.refresh_from_db()

        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(first.status, Status.PROCESSING)
        self.assertEqual(first.payload, original_payload)
        self.assertEqual(first.claim_version, 1)
        self.assertEqual(first.processing_worker_id, worker_id)

    def test_create_request_allows_historical_superseded_request(self):
        """
        Verify that a historical superseded request does not
        prevent creation of a new active request.
        """

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # GIVEN
            first = self._create_email_verification_request()

            EmailOutbox.objects.filter(pk=first.pk).update(
                status=Status.SUPERSEDED,
                payload="",
                superseded_at=timezone.now(),
                superseded_reason=EmailOutboxSupersededReason.CANCELLED,
            )

            # WHEN
            second = self._create_email_verification_request()

        # THEN
        first.refresh_from_db()
        second.refresh_from_db()

        self.assertEqual(EmailOutbox.objects.count(), 2)
        self.assertEqual(first.status, Status.SUPERSEDED)
        self.assertEqual(first.payload, "")
        self.assertEqual(second.status, Status.PENDING)

        self.assertNotEqual(first.pk, second.pk)
        self.assertNotEqual(
            first.idempotency_key,
            second.idempotency_key,
        )

        self.assertEqual(first.verification_id, self.verification.pk)
        self.assertEqual(second.verification_id, self.verification.pk)

    def test_verification_update_and_outbox_creation_commit_together(self):
        """
        Verify that a verification code change and its associated
        outbox request are committed within the same transaction.
        """
        # GIVEN
        verification = self._create_verification()
        new_code = "654321"
        new_expiry = timezone.now() + timedelta(minutes=30)
        payload = self._verification_payload(new_code)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # WHEN
            with transaction.atomic():
                locked_veriication = Verification.get_locked_verification(verification.pk)
                locked_veriication.verification_code = new_code
                locked_veriication.expiry_date = new_expiry
                locked_veriication.save()

                record = EmailOutboxService.create_request(
                    email_type=EmailOutboxType.EMAIL_VERIFICATION,
                    payload=payload,
                    scheduled_at=timezone.now(),
                    verification=locked_veriication
                )


            verification.refresh_from_db()
            record.refresh_from_db()

            self.assertEqual(verification.verification_code, new_code)
            self.assertEqual(verification.expiry_date, new_expiry)
            self.assertEqual(record.verification_id, verification.pk)
            self.assertEqual(record.status, Status.PENDING)

    def test_verification_creation_rolls_back_when_outbox_payload_is_invalid(self):
        """
        Verify that creating a verification record is rolled back when its
        associated outbox request fails payload validation.
        """

        self.assertEqual(Verification.objects.count(), 1)
        self.assertFalse(EmailOutbox.objects.exists())

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=Encryption.generate_key(),
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):
            with self.assertRaisesMessage(
                InvalidEmailOutBoxPayload,
                "Email payload must contain exactly schema_version, template, and context."
            ):
                with transaction.atomic():
                    verification = self._create_verification()

                    EmailOutboxService.create_request(
                        email_type=EmailOutboxType.EMAIL_VERIFICATION,
                        payload={},
                        scheduled_at=timezone.now(),
                        verification=verification,
                )

        self.assertEqual(Verification.objects.count(), 1)
        self.assertFalse(EmailOutbox.objects.exists())

    def test_verification_update_rolls_back_when_encryption_fails(self):
        """
        Verify that a verification code rotation is rolled back
        when its associated outbox request cannot be encrypted.
        """

        # GIVEN
        verification = self._create_verification()
        original_code = verification.verification_code
        original_expiry = verification.expiry_date

        new_code = "654321"
        new_expiry = timezone.now() + timedelta(minutes=30)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=None,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            EMAIL_OUTBOX_ALLOWED_URL_HOSTS={"localhost"},
        ):

            # WHEN
            with self.assertRaises(MissingEmailOutboxFernetKey):
                with transaction.atomic():

                    locked_verification = (
                        Verification.objects
                        .select_for_update()
                        .get(pk=verification.pk)
                    )

                    locked_verification.verification_code = new_code
                    locked_verification.expiry_date = new_expiry

                    locked_verification.save(
                        update_fields=[
                            "verification_code",
                            "expiry_date",
                            "last_updated",
                        ]
                    )

                    EmailOutboxService.create_request(
                        email_type=EmailOutboxType.EMAIL_VERIFICATION,
                        payload=self._verification_payload(new_code),
                        scheduled_at=timezone.now(),
                        verification=locked_verification,
                    )

        # THEN
        verification.refresh_from_db()

        self.assertEqual(
            verification.verification_code,
            original_code,
        )
        self.assertEqual(
            verification.expiry_date,
            original_expiry,
        )
        self.assertFalse(EmailOutbox.objects.exists())
