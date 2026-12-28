from uuid import uuid4

from django.test import TestCase, override_settings
from django.utils import timezone

from email_outbox.models import (
    EmailOutbox,
    EmailOutboxPriority,
    EmailOutboxType,
    Status,
)
from email_outbox.payload_codec import decrypt_payload
from email_outbox.services.email_outbox_service import EmailOutboxService
from utils.custom_errors import EmailOutBoxPayloadIsNotADictionary, MissingEmailOutboxFernetKey, UnsupportedSecurityEvent
from utils.security.encryption import Encryption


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
