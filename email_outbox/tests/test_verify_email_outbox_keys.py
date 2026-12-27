from datetime import timedelta
from io import StringIO
from unittest.mock import patch
from uuid import UUID

from cryptography.fernet import Fernet
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from email_outbox.management.commands.verify_email_outbox_keys import (
    Command,
)
from email_outbox.models import (
    EmailOutbox,
    EmailOutboxSupersededReason,
    EmailOutboxType,
    Status,
)
from email_outbox.payload_codec import is_encrypted_with_primary_key
from utils.security.encryption import Encryption


class EmailOutboxKeyVerificationCommandTests(TestCase):
    """
    Tests for independently verifying email outbox payloads
    using only the current primary Fernet key.
    """

    def test_command_rejects_zero_batch_size(self):
        """
        Verify that the command rejects a batch size of zero.
        """
        with self.assertRaisesMessage(
            CommandError,
            "Batch size must be a positive integer.",
        ):
            call_command(
                "verify_email_outbox_keys",
                batch_size=0,
                stdout=StringIO(),
                stderr=StringIO(),
            )

    def test_command_rejects_negative_batch_size(self):
        """
        Verify that the command rejects a negative batch size.
        """
        with self.assertRaisesMessage(
            CommandError,
            "Batch size must be a positive integer.",
        ):
            call_command(
                "verify_email_outbox_keys",
                batch_size=-1,
                stdout=StringIO(),
                stderr=StringIO(),
            )

    def test_command_rejects_missing_primary_key(self):
        """
        Verify that missing primary-key configuration causes
        command failure even when no eligible payloads exist.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=None,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "EMAIL_OUTBOX_FERNET_KEY is not configured.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

    def test_command_rejects_invalid_primary_key(self):
        """
        Verify that invalid primary-key configuration causes
        command failure even when no eligible payloads exist.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY="not-a-valid-fernet-key",
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "EMAIL_OUTBOX_FERNET_KEY is invalid.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

    def test_command_ignores_invalid_old_keys(self):
        """
        Verify that primary-key verification succeeds even
        when the old Fernet key configuration is invalid.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Primary-key verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=timezone.now(),
        )
        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[
                "not-a-valid-fernet-key"
            ],
        ):
            call_command(
                "verify_email_outbox_keys",
                stdout=stdout,
                stderr=stderr,
            )

        self.assertIn(
            "Verification summary: examined=1, verified=1, failed=0.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertEqual(stderr.getvalue(), "")
        record.refresh_from_db()

        self.assertEqual(record.payload, encrypted_payload)

    def test_command_succeeds_when_no_eligible_payloads_exist(self):
        """
        Verify that the command completes successfully when
        the primary key is valid and no eligible encrypted
        payloads exist.
        """

        stdout = StringIO()
        stderr = StringIO()

        primary_key = Encryption.generate_key()

        self.assertFalse(EmailOutbox.objects.exists())

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=stdout,
                stderr=stderr,
            )

        self.assertIn(
            "Verification summary: examined=0, verified=0, failed=0.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertEqual(stderr.getvalue(), "")

        self.assertFalse(EmailOutbox.objects.exists())

    def test_command_rejects_payload_encrypted_with_old_key(self):
        """
        Verify that the command rejects a payload encrypted
        with an old Fernet key even when that key remains
        configured.
        """
        primary_key = Encryption.generate_key()
        old_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Deprecated-key verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=old_key
        ).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=timezone.now(),
        )

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Verification summary: examined=1, verified=0, failed=1.",
            stdout.getvalue(),
        )

        self.assertNotIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Failed record IDs:",
            stderr.getvalue(),
        )

        self.assertIn(
            f"  - {record.pk}",
            stderr.getvalue(),
        )

        record.refresh_from_db()

        self.assertEqual(record.payload, encrypted_payload)

    def test_command_rejects_payload_encrypted_with_unknown_key(self):
        """
        Verify that the command rejects a payload encrypted
        with a Fernet key that is not present in the
        configured encryption keys.
        """

        primary_key = Encryption.generate_key()
        old_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        stdout = StringIO()
        stderr = StringIO()

        original_payload = {
            "recipient": "test@recipient.com",
            "subject": "test subject",
        }

        encrypted_payload = Encryption(
            encryption_key=unknown_key
        ).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):

            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    stdout=stdout,
                    stderr=stderr,
            )

        self.assertIn(
            "Verification summary: examined=1, verified=0, failed=1.",
            stdout.getvalue(),
        )

        self.assertNotIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Failed record IDs:",
            stderr.getvalue(),
        )

        self.assertIn(
            f"  - {record.pk}",
            stderr.getvalue(),
        )
        record.refresh_from_db()
        self.assertEqual(record.payload, encrypted_payload)

    def test_command_rejects_malformed_ciphertext(self):
        """
        Verify that the command rejects malformed Fernet
        ciphertext without modifying the stored payload.
        """
        primary_key = Encryption.generate_key()
        malformed_payload = "not-a-valid-fernet-token"
        stdout = StringIO()
        stderr = StringIO()

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=malformed_payload,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Verification summary: examined=1, verified=0, failed=1.",
            stdout.getvalue(),
        )

        self.assertNotIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Failed record IDs:",
            stderr.getvalue(),
        )

        self.assertIn(
            f"  - {record.pk}",
            stderr.getvalue(),
        )

        record.refresh_from_db()
        self.assertEqual(record.payload, malformed_payload)

    def test_command_accepts_non_utf8_plaintext(self):
        """
        Verify that the command accepts ciphertext encrypted
        with the primary key even when the underlying
        plaintext cannot be decoded as UTF-8.
        """
        primary_key = Encryption.generate_key()
        original_bytes = b"\xff\xfe"

        encrypted_payload = Fernet(
            primary_key.encode("utf-8")
        ).encrypt(original_bytes).decode("utf-8")

        stdout = StringIO()
        stderr = StringIO()

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            call_command(
                "verify_email_outbox_keys",
                stdout=stdout,
                stderr=stderr,
            )

        self.assertIn(
            "Verification summary: examined=1, verified=1, failed=0.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertEqual(stderr.getvalue(), "")

        record.refresh_from_db()
        self.assertEqual(record.payload, encrypted_payload)

    def test_command_continues_verification_after_record_failure(self):
        """
        Verify that the command continues examining subsequent
        batches after a record-level verification failure and
        reports accurate final verification counters.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Mixed-record verification test",
        }

        encrypted_payload_a = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        malformed_payload_b = "not-a-valid-fernet-token"

        encrypted_payload_c = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        stdout = StringIO()
        stderr = StringIO()

        record_a = EmailOutbox.objects.create(
            pk=UUID(int=1),
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload_a,
            scheduled_at=timezone.now(),
        )

        record_b = EmailOutbox.objects.create(
            pk=UUID(int=2),
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=malformed_payload_b,
            scheduled_at=timezone.now(),
        )

        record_c = EmailOutbox.objects.create(
            pk=UUID(int=3),
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload_c,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    batch_size=1,
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Verification summary: examined=3, verified=2, failed=1.",
            stdout.getvalue(),
        )

        self.assertNotIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Failed record IDs:",
            stderr.getvalue(),
        )

        self.assertIn(
            f"  - {record_b.pk}",
            stderr.getvalue(),
        )

        self.assertNotIn(
            str(record_a.pk),
            stderr.getvalue(),
        )

        self.assertNotIn(
            str(record_c.pk),
            stderr.getvalue(),
        )

        record_a.refresh_from_db()
        record_b.refresh_from_db()
        record_c.refresh_from_db()

        self.assertEqual(record_a.payload, encrypted_payload_a)
        self.assertEqual(record_b.payload, malformed_payload_b)
        self.assertEqual(record_c.payload, encrypted_payload_c)


    def test_command_verifies_only_non_empty_payloads(self):
        """
        Verify that the command examines all non-empty
        email outbox payloads regardless of record status
        and excludes records containing empty payloads.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Record eligibility verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        now = timezone.now()
        stdout = StringIO()
        stderr = StringIO()

        processing_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PROCESSING,
            payload=encrypted_payload,
            scheduled_at=now,
            processing_worker_id=UUID(int=1),
            processing_started_at=now,
            processing_lease_expires_at=now + timedelta(minutes=5),
            processing_deadline_at=now + timedelta(minutes=10),
        )

        failed_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.FAILED,
            payload=encrypted_payload,
            scheduled_at=now,
            failed_at=now,
        )

        pending_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=now,
        )

        sent_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.SENT,
            payload="",
            scheduled_at=now,
            sent_at=now,
            provider="test-provider",
            provider_accepted_at=now,
        )

        superseded_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.SUPERSEDED,
            payload="",
            scheduled_at=now,
            superseded_at=now,
            superseded_reason=EmailOutboxSupersededReason.CANCELLED,
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):

            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=stdout,
                stderr=stderr,
            )

        self.assertIn(
            "Verification summary: examined=3, verified=3, failed=0.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

        self.assertEqual(stderr.getvalue(), "")

        pending_record.refresh_from_db()
        processing_record.refresh_from_db()
        failed_record.refresh_from_db()
        sent_record.refresh_from_db()
        superseded_record.refresh_from_db()

        self.assertEqual(pending_record.payload, encrypted_payload)
        self.assertEqual(processing_record.payload, encrypted_payload)
        self.assertEqual(failed_record.payload, encrypted_payload)
        self.assertEqual(sent_record.payload, "")
        self.assertEqual(superseded_record.payload, "")

    def test_get_record_batches_respects_batch_size_and_exact_coverage(self):
        """
        Verify that keyset pagination retrieves every eligible
        email outbox record exactly once in primary-key order,
        respects the configured batch size, and excludes
        records containing empty payloads.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Bounded pagination verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        now = timezone.now()

        for record_id in (7, 3, 1, 6, 4):
            EmailOutbox.objects.create(
                pk=UUID(int=record_id),
                email_type=EmailOutboxType.NOTIFICATION,
                status=Status.PENDING,
                payload=encrypted_payload,
                scheduled_at=now,
            )

        EmailOutbox.objects.create(
            pk=UUID(int=2),
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.SENT,
            payload="",
            scheduled_at=now,
            sent_at=now,
            provider="test-provider",
            provider_accepted_at=now,
        )

        EmailOutbox.objects.create(
            pk=UUID(int=5),
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.SUPERSEDED,
            payload="",
            scheduled_at=now,
            superseded_at=now,
            superseded_reason=EmailOutboxSupersededReason.CANCELLED,
        )

        command = Command()

        batches = list(
            command.get_record_batches(batch_size=2)
        )

        self.assertEqual(
            [len(batch) for batch in batches],
            [2, 2, 1],
        )

        actual_records = [
            record
            for batch in batches
            for record in batch
        ]

        expected_records = [
            (UUID(int=record_id), encrypted_payload)
            for record_id in (1, 3, 4, 6, 7)
        ]

        self.assertEqual(actual_records, expected_records)

    def test_command_preserves_record_state_without_database_writes(self):
        """
        Verify that the primary-key verification command
        preserves all persisted email outbox record fields
        and executes no common SQL modification statements
        on the monitored database connection.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Read-only verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        now = timezone.now()

        EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=now,
        )

        EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PROCESSING,
            payload=encrypted_payload,
            scheduled_at=now,
            processing_worker_id=UUID(int=1),
            processing_started_at=now,
            processing_lease_expires_at=now + timedelta(minutes=5),
            processing_deadline_at=now + timedelta(minutes=10),
        )

        EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.SENT,
            payload="",
            scheduled_at=now,
            sent_at=now,
            provider="test-provider",
            provider_accepted_at=now,
        )

        before_state = list(
            EmailOutbox.objects.order_by("pk").values()
        )

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with CaptureQueriesContext(connection) as captured_queries:
                call_command(
                    "verify_email_outbox_keys",
                    batch_size=1,
                    stdout=stdout,
                    stderr=stderr,
                )

        after_state = list(
            EmailOutbox.objects.order_by("pk").values()
        )

        self.assertEqual(after_state, before_state)

        modification_queries = [
            query["sql"]
            for query in captured_queries
            if query["sql"].strip().upper().startswith(
                ("INSERT", "UPDATE", "DELETE", "TRUNCATE")
            )
        ]

        self.assertEqual(modification_queries, [])

    def test_command_bounds_failure_reporting(self):
        """
        Verify that the command counts every verification
        failure, reports at most twenty failed record IDs,
        and accurately reports the number of omitted IDs.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Bounded failure reporting test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        malformed_payload = "not-a-valid-fernet-token"

        now = timezone.now()

        for record_id in range(24, 29):
            EmailOutbox.objects.create(
                pk=UUID(int=record_id),
                email_type=EmailOutboxType.NOTIFICATION,
                status=Status.PENDING,
                payload=encrypted_payload,
                scheduled_at=now,
            )

        for record_id in range(1, 24):
            EmailOutbox.objects.create(
                pk=UUID(int=record_id),
                email_type=EmailOutboxType.NOTIFICATION,
                status=Status.PENDING,
                payload=malformed_payload,
                scheduled_at=now,
            )

        stdout = StringIO()
        stderr = StringIO()

        self.assertEqual(EmailOutbox.objects.count(), 28)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    batch_size=5,
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Verification summary: examined=28, verified=5, failed=23.",
            stdout.getvalue()
        )

        expected_error_lines = [
            "Failed record IDs:",
            *[
                f"  - {UUID(int=record_id)}"
                for record_id in range(1, 21)
            ],
            "Additional failed record IDs omitted: 3.",
        ]

        self.assertEqual(
            stderr.getvalue().splitlines(),
            expected_error_lines,
        )

        self.assertNotIn(
            "Email outbox primary-key verification passed.",
            stdout.getvalue(),
        )

    def test_command_propagates_operational_error_after_partial_progress(self):
        """
        Verify that an operational failure during batch
        retrieval propagates after partial verification
        without producing a final verification summary
        or a misleading success message.
        """
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Operational failure verification test",
        }

        encrypted_payload = Encryption(
            encryption_key=primary_key
        ).encrypt(original_payload)

        def failing_record_batches(batch_size):
            yield [(UUID(int=1), encrypted_payload)]

            raise OperationalError(
                "Simulated database retrieval failure."
            )

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with patch.object(
                Command,
                "get_record_batches",
                side_effect=failing_record_batches,
            ):
                with patch(
                    "email_outbox.management.commands."
                    "verify_email_outbox_keys.is_encrypted_with_primary_key",
                    wraps=is_encrypted_with_primary_key,
                ) as mock_verify:
                    with self.assertRaisesMessage(
                        OperationalError,
                        "Simulated database retrieval failure.",
                    ):
                        call_command(
                            "verify_email_outbox_keys",
                            batch_size=1,
                            stdout=stdout,
                            stderr=stderr,
                        )

                    mock_verify.assert_called_once_with(
                        encrypted_payload,
                    )

        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")

    def test_command_does_not_expose_sensitive_data_in_diagnostics(self):
        """
        Verify that primary-key verification failure diagnostics
        do not expose encryption keys, encrypted payloads,
        or sensitive plaintext values through command output
        or the controlled exception message.
        """
        primary_key = Encryption.generate_key()
        old_key = Encryption.generate_key()

        original_payload = {
            "recipient": "sensitive-recipient@example.com",
            "subject": "Confidential password reset test",
            "reset_token": "synthetic-sensitive-reset-token-12345",
        }

        encrypted_payload = Encryption(
            encryption_key=old_key
        ).encrypt(original_payload)

        now = timezone.now()

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            status=Status.PENDING,
            payload=encrypted_payload,
            scheduled_at=now,
        )

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ) as context:
                call_command(
                    "verify_email_outbox_keys",
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Verification summary: examined=1, verified=0, failed=1.",
            stdout.getvalue(),
        )

        self.assertIn(
            "Failed record IDs:",
            stderr.getvalue(),
        )

        self.assertIn(
            f"  - {record.pk}",
            stderr.getvalue(),
        )

        diagnostic_channels = {
            "stdout": stdout.getvalue(),
            "stderr": stderr.getvalue(),
            "exception": str(context.exception),
        }

        sensitive_values = {
            "primary_key": primary_key,
            "old_key": old_key,
            "encrypted_payload": encrypted_payload,
            "recipient": original_payload["recipient"],
            "subject": original_payload["subject"],
            "reset_token": original_payload["reset_token"],
        }

        for channel_name, diagnostic_output in diagnostic_channels.items():
            for value_name, sensitive_value in sensitive_values.items():
                with self.subTest(
                    channel=channel_name,
                    sensitive_field=value_name,
                ):
                    self.assertFalse(
                        sensitive_value in diagnostic_output,
                        msg=(
                            f"Sensitive field '{value_name}' "
                            f"was disclosed through {channel_name}."
                        ),
                    )
