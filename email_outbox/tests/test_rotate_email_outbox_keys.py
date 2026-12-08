import uuid
import traceback
import time
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from unittest.mock import patch, call
from django.test import TestCase, TransactionTestCase
from cryptography.fernet import Fernet, InvalidToken
from django.test import override_settings
from django.utils import timezone
from io import StringIO
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection, transaction
from django.db.models import QuerySet

from email_outbox.management.commands.rotate_email_outbox_keys import Command
from email_outbox.models import EmailOutboxSupersededReason, EmailOutboxType, Status
from email_outbox.models import EmailOutbox
from utils.custom_errors import InvalidEmailOutboxFernetKey, MissingEmailOutboxFernetKey
from utils.security.encryption import Encryption


class EmailOutboxKeyRotationCommandTests(TestCase):
    """
    Tests for safely rotating encrypted email outbox
    payloads stored in the database.
    """

    def test_rotate_record_reencrypts_payload_with_primary_key(self):
        """Verify `Command.rotate_record` re-encrypts an outbox payload using the primary key.

        Ensures that when rotating a record encrypted with a deprecated key:
            - The payload is decrypted and re-encrypted under `EMAIL_OUTBOX_FERNET_KEY`.
            - The original plaintext data remains intact, and the old key can no longer decrypt it.
            - Record metadata (`status`, `attempt_count`, `updated_at`) is left unchanged.
        """

        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        payload = {
            "payload": "test payload"
        }

        old_token = Encryption(old_key).encrypt(payload)

        email = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=old_token,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        original_updated_at = email.updated_at

        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(email.email_type, EmailOutboxType.NOTIFICATION)
        self.assertEqual(email.status, Status.PENDING)
        self.assertEqual(email.payload, old_token)

        # now we test the rotation
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            result = Command().rotate_record(email.pk)


        email.refresh_from_db()

        self.assertTrue(result)
        self.assertNotEqual(email.payload, old_token)
        self.assertEqual(email.status, Status.PENDING)
        self.assertEqual(email.attempt_count, 0)
        self.assertEqual(email.updated_at, original_updated_at)


        # test that the old key can no longer decrypt
        with self.assertRaises(InvalidToken):
            Encryption(old_key).decrypt(email.payload)

    def test_rotate_record_skips_empty_payload(self):

        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        email = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload="",
            status=Status.SUPERSEDED,
            superseded_at=timezone.now(),
            superseded_reason=EmailOutboxSupersededReason.CANCELLED,
            scheduled_at=timezone.now(),
        )

        original_updated_at = email.updated_at

        email.refresh_from_db()
        self.assertFalse(email.payload)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
            ):

            result = Command().rotate_record(email.pk)

        self.assertFalse(result)

        # assert that the payload is still an emtpy string and it wasn't updated
        self.assertEqual(email.payload, "")
        self.assertEqual(email.status, Status.SUPERSEDED)
        self.assertEqual(email.updated_at, original_updated_at)

    def test_rotate_record_skips_candidate_superseded_after_discovery(self):
        """
        Verify that a previously eligible rotation candidate
        is skipped when its payload is cleared through a valid
        supersession transition after candidate discovery.
        """

        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Stale rotation candidate test",
        }

        original_token = Encryption(old_key).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=original_token,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        command = Command()

        candidate_batches = list(
            command.get_record_batches(batch_size=1)
        )

        self.assertEqual(
            candidate_batches,
            [[record.pk]],
        )

        candidate_id = candidate_batches[0][0]

        superseded_at = timezone.now()
        updated_count = EmailOutbox.objects.filter(pk=candidate_id).update(
            status=Status.SUPERSEDED,
            payload="",
            superseded_at=superseded_at,
            superseded_reason=EmailOutboxSupersededReason.CANCELLED,
        )

        self.assertEqual(updated_count, 1)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            result = Command().rotate_record(candidate_id)

        self.assertFalse(result)

        record.refresh_from_db()

        self.assertEqual(record.status, Status.SUPERSEDED)
        self.assertEqual(record.payload, "")
        self.assertEqual(record.superseded_at, superseded_at)

        self.assertEqual(
            record.superseded_reason,
            EmailOutboxSupersededReason.CANCELLED,
        )

        self.assertIsNone(record.superseded_by_id)

    def test_rotate_record_preserves_payload_when_decryption_fails(self):

        primary_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        undecryptable_payload = Encryption(unknown_key).encrypt({"message": "Undecryptable payload"})

        email = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=undecryptable_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
                )

        original_updated_at = email.updated_at
        email.refresh_from_db()

        self.assertTrue(email.payload)

        # check the configured keys cannot decrypt a stored token, the rotation command must not overwrite or erase that token.
        # This test verifies that the original database record remains unchanged when rotate_payload() raises InvalidToken.
        with override_settings(
                EMAIL_OUTBOX_FERNET_KEY=primary_key,
                EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            ):
            with self.assertRaises(InvalidToken):
                Command().rotate_record(email.pk)


        self.assertEqual(email.payload, undecryptable_payload)
        self.assertEqual(email.status, Status.PENDING)
        self.assertEqual(email.updated_at, original_updated_at)

    def test_get_record_batches_returns_all_eligible_records(self):

        emails = []

        for index in range(5):
            email = EmailOutbox.objects.create(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=f"encrypted_payload_{index}",
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )
            emails.append(email)

        batches = list(Command().get_record_batches(batch_size=2))

        self.assertEqual(
            [len(batch) for batch in batches],
            [2, 2, 1],
        )

        returned_ids = [
            record_id
            for batch in batches
            for record_id in batch
        ]

        expected_ids = [email.pk for email in emails]

        self.assertCountEqual(returned_ids, expected_ids)
        self.assertEqual(len(returned_ids), len(set(returned_ids)))

    def test_get_record_batches_skips_empty_payloads(self):
        eligible_email = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload="encrypted_payload",
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload="",
            status=Status.SUPERSEDED,
            superseded_at=timezone.now(),
            superseded_reason=EmailOutboxSupersededReason.CANCELLED,
            scheduled_at=timezone.now(),
        )

        batches = list(Command().get_record_batches(batch_size=2))

        self.assertEqual(batches, [[eligible_email.pk]])

    def test_command_rejects_invalid_batch_size(self):
        with self.assertRaisesMessage(
            CommandError,
            "--batch-size must be a positive integer.",
        ):
            call_command(
                "rotate_email_outbox_keys",
                batch_size=0,

                dry_run=True,
            )

    def test_dry_run_does_not_modify_encrypted_payloads(self):
        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Test notification",
        }

        encrypted_payload = Encryption(old_key).encrypt(original_payload)

        email = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=encrypted_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            call_command(
                "rotate_email_outbox_keys",
                dry_run=True,

                batch_size=1,
            )

        email.refresh_from_db()

        self.assertEqual(email.payload, encrypted_payload)
        self.assertEqual(email.status, Status.PENDING)

    def test_command_rotates_records_across_multiple_batches(self):

        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Test notification",
        }

        records = []

        for _ in range(3):
            encrypted_payload = Encryption(old_key).encrypt(original_payload)
            record = EmailOutbox.objects.create(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )
            records.append(record)

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            call_command(
                "rotate_email_outbox_keys",

                batch_size=2,
            )

            for record in records:
                record.refresh_from_db()

                decrypted_payload = Encryption(primary_key).decrypt(record.payload, to_json=True)

                self.assertEqual(
                    decrypted_payload,
                    original_payload,
                )

    def test_command_preserves_payload_when_rotation_fails(self):

        primary_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        encrypted_payload = Encryption(unknown_key).encrypt(
            {"recipient": "test@example.com"}
        )

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=encrypted_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=1,
                )

        record.refresh_from_db()

        self.assertEqual(record.payload, encrypted_payload)
        self.assertEqual(record.status, Status.PENDING)

    def test_rotate_record_skips_payload_already_using_primary_key(self):
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Already encrypted with primary key",
        }

        encrypted_payload = Encryption(primary_key).encrypt(original_payload)

        record  = EmailOutbox.objects.create(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
                )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            ):

            result = Command().rotate_record(record.pk)

        record.refresh_from_db()

        self.assertFalse(result)
        self.assertEqual(record.payload, encrypted_payload)

    def test_command_skips_records_already_using_primary_key(self):
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Already using primary key",
        }

        encrypted_payload = Encryption(primary_key).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=encrypted_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
            )

        record.refresh_from_db()

        self.assertEqual(record.payload, encrypted_payload)
        self.assertEqual(record.status, Status.PENDING)

    def test_command_skips_invalid_token_by_default_and_raises_at_end(self):
        primary_key = Encryption.generate_key()
        old_key     = Encryption.generate_key()
        unknown_key = Encryption.generate_key()
        payload     = {"test": "temporary payload"}

        record_before = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(old_key).encrypt(payload),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )
        unknown_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(unknown_key).encrypt({"test": "unknown key"}),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )
        record_after = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(old_key).encrypt(payload),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[primary_key, old_key],
        ):
            with self.assertRaises(CommandError):
                call_command("rotate_email_outbox_keys", batch_size=2)

        record_before.refresh_from_db()
        unknown_record.refresh_from_db()
        record_after.refresh_from_db()

        # Both valid records before and after the bad record should be rotated
        self.assertEqual(Encryption(primary_key).decrypt(record_before.payload, to_json=True), payload)
        self.assertEqual(Encryption(primary_key).decrypt(record_after.payload, to_json=True), payload)

        # Bad record remains untouched with its original key
        self.assertEqual(
            Encryption(unknown_key).decrypt(unknown_record.payload, to_json=True),
            {"test": "unknown key"},
        )

    def test_command_reports_all_errors_at_display_limit(self):
        primary_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        stderr = StringIO()
        stdout = StringIO()

        encrypted_payload = Encryption(unknown_key).encrypt(
            {"test": "unknown key"}
        )

        for index in range(1, 21):
            EmailOutbox.objects.create(
                id=uuid.UUID(int=index),
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError) as context:
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=5,
                    stdout=stdout,
                    stderr=stderr,
                )

        error_output = stderr.getvalue()

        self.assertEqual(
            error_output.count("Failed to rotate EmailOutbox pk="),
            20,
        )

        self.assertNotIn(
            "suppressing further individual error logs.",
            error_output,
        )

        exception_message = str(context.exception)

        self.assertIn(
            "Failed to rotate 20 record(s) due to InvalidToken",
            exception_message,
        )

        for index in range(1, 21):
            self.assertIn(
                str(uuid.UUID(int=index)),
                exception_message,
            )

        self.assertNotIn(
            "(showing first 20)",
            exception_message,
        )

    def test_command_fail_fast_stops_immediately_on_invalid_token(self):

        primary_key = Encryption.generate_key()
        old_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()
        payload = {"test": "temporary payload"}

        record_before = EmailOutbox.objects.create(
            pk=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(old_key).encrypt(payload),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )
        unknown_record = EmailOutbox.objects.create(
            pk=uuid.UUID("00000000-0000-0000-0000-000000000002"),
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(unknown_key).encrypt({"test": "unknown key"}),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )
        record_after = EmailOutbox.objects.create(
            pk=uuid.UUID("00000000-0000-0000-0000-000000000003"),
            email_type=EmailOutboxType.NOTIFICATION,
            payload=Encryption(old_key).encrypt(payload),
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[primary_key, old_key],
        ):
            with self.assertRaises(CommandError):
                call_command("rotate_email_outbox_keys", batch_size=2, fail_fast=True)

        record_before.refresh_from_db()
        unknown_record.refresh_from_db()
        record_after.refresh_from_db()

        # Record before failure was committed
        self.assertEqual(Encryption(primary_key).decrypt(record_before.payload, to_json=True), payload)

        # Bad record and subsequent record were NOT rotated
        self.assertEqual(
            Encryption(unknown_key).decrypt(unknown_record.payload, to_json=True),
            {"test": "unknown key"},
        )
        self.assertEqual(Encryption(old_key).decrypt(record_after.payload, to_json=True), payload)

    def test_command_recovers_from_interrupted_rotation(self):
        """
        Verify that an interrupted email outbox key rotation can be
        safely resumed without modifying previously rotated payloads.

        This test covers three consecutive command executions:

        1. Initial rotation:

        - Successfully rotates the first record to the primary key.
        - Fails when the second record's encryption key is unavailable.
        - Preserves the successful rotation and the unrotated payload.

        2. Recovery:

        - Restores the missing key to the configured old keys.
        - Skips the previously rotated record.
        - Successfully rotates the remaining record.
        - Preserves the original plaintext.
        - Reports exactly one successful rotation.

        3. Idempotency:

        - Skips both records because they already use the primary key.
        - Preserves both encrypted tokens without modification.
        - Reports zero successful rotations.

        This will ensure that any interrupted key rotation operations are
        recoverable and repeatable without unnecessary re-encryption
        or loss of previously completed work.
        """
        primary_key = Encryption.generate_key()
        old_key     = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        original_payload = {"recipient": "test@example.com"}
        valid_payload   = Encryption(old_key).encrypt(original_payload)
        invalid_payload = Encryption(unknown_key).encrypt(original_payload)

        first_record = EmailOutbox.objects.create(
            pk=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            email_type=EmailOutboxType.NOTIFICATION,
            payload=valid_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        second_record = EmailOutbox.objects.create(
            pk=uuid.UUID("00000000-0000-0000-0000-000000000002"),
            email_type=EmailOutboxType.NOTIFICATION,
            payload=invalid_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        # Simulate our first error, we delibrately remove the invalid key from the chain
        # so, MultiFernet can't find it, so throws an error when trying to re-encrypting
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key]
            ):
            with self.assertRaises(CommandError):
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=1,
                )

        first_record.refresh_from_db()

        first_rotated_token  = first_record.payload

        self.assertNotEqual(first_rotated_token, valid_payload)
        self.assertEqual(Encryption(primary_key).decrypt(first_rotated_token, to_json=True), original_payload)
        self.assertEqual(second_record.payload, invalid_payload)

        output = StringIO()

        # We simulate recovering attempt by adding the unknown_key to chain so that MultiFernet can use it
        # It will decrypt it with the unknown key and encrypt with the primary_key
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key, unknown_key],
            ):

            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=output,
            )

        first_record.refresh_from_db()
        second_record.refresh_from_db()

        self.assertEqual(first_record.payload, first_rotated_token)
        self.assertNotEqual(second_record.payload, invalid_payload,)

        self.assertEqual(
            Encryption(primary_key).decrypt(second_record.payload, to_json=True),
            original_payload,
        )

        self.assertIn(
            "Successfully rotated 1 email outbox payload(s).",
            output.getvalue(),
        )
        second_rotated_token = second_record.payload

        output = StringIO()

        # rotate again but they should be no rotation
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key, unknown_key],
        ):
            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=output,
            )

        first_record.refresh_from_db()
        second_record.refresh_from_db()

        self.assertEqual(
            first_record.payload,
            first_rotated_token,
        )

        self.assertEqual(second_record.payload, second_rotated_token)

        self.assertIn(
            "Successfully rotated 0 email outbox payload(s).",
            output.getvalue(),
        )

    def test_rotate_record_rejects_invalid_old_key(self):
        """
        Ensure `rotate_record` validates old Fernet keys before short-circuiting
        on records already encrypted with the primary key, leaving the record's
        payload and status untouched if any configured key is invalid.
        """
        primary_key = Encryption.generate_key()

        encrypted_payload = Encryption(primary_key).encrypt(
           {"recipient": "test@example.com"}
        )

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=encrypted_payload,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=["invalid-old-key"]
        ):
            with self.assertRaises(InvalidEmailOutboxFernetKey):
                Command().rotate_record(record.pk)


        record.refresh_from_db()

        self.assertEqual(record.payload, encrypted_payload)
        self.assertEqual(record.status, Status.PENDING)

    def test_command_suppression_warning_is_emitted_only_once(self):

        primary_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        stderr = StringIO()
        stdout = StringIO()

        encrypted_payload = Encryption(unknown_key).encrypt(
            {"test": "unknown key"}
        )

        for index in range(1, 26):
            EmailOutbox.objects.create(
                id=uuid.UUID(int=index),
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError) as context:
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=5,
                    stdout=stdout,
                    stderr=stderr,
                )

        error_output = stderr.getvalue()

        self.assertEqual(
            error_output.count("Failed to rotate EmailOutbox pk="),
            20,
        )

        self.assertEqual(
            error_output.count("suppressing further individual error logs."),
            1,
        )

        exception_message = str(context.exception)

        self.assertIn(
            "Failed to rotate 25 record(s) due to InvalidToken",
            exception_message,
        )

        self.assertIn(
            "(showing first 20)",
            exception_message,
        )

        for index in range(1, 21):
            self.assertIn(
                str(uuid.UUID(int=index)),
                exception_message,
            )

        for index in range(21, 26):
            self.assertNotIn(
                str(uuid.UUID(int=index)),
                exception_message,
            )

    def test_command_truncates_errors_above_display_limit(self):
        primary_key = Encryption.generate_key()
        unknown_key = Encryption.generate_key()

        stderr = StringIO()
        stdout = StringIO()

        encrypted_payload = Encryption(unknown_key).encrypt(
            {"test": "unknown key"}
        )

        for index in range(1, 22):
            EmailOutbox.objects.create(
                id=uuid.UUID(int=index),
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError) as context:
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=5,
                    stdout=stdout,
                    stderr=stderr,
                )

        error_output = stderr.getvalue()

        self.assertEqual(
            error_output.count("Failed to rotate EmailOutbox pk="),
            20,
        )

        self.assertEqual(
            error_output.count("suppressing further individual error logs."),
            1,
        )

        exception_message = str(context.exception)

        self.assertIn(
            "Failed to rotate 21 record(s) due to InvalidToken",
            exception_message,
        )

        self.assertIn(
            "(showing first 20)",
            exception_message,
        )

        for index in range(1, 21):
            self.assertIn(
                str(uuid.UUID(int=index)),
                exception_message,
            )

        self.assertNotIn(
            str(uuid.UUID(int=21)),
            exception_message,
        )

    def test_command_rejects_invalid_old_key_when_no_records_exist(self):
        """
        Ensure the command rejects invalid Fernet configuration
        even when no eligible email outbox records exist.
        """
        primary_key = Fernet.generate_key()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=["invalid-old-key"],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Invalid email outbox Fernet key configuration.",
            ):
                call_command("rotate_email_outbox_keys")

    def test_command_rejects_invalid_old_key_during_dry_run(self):
        """
        Ensure dry-run execution rejects invalid Fernet configuration
        even when no eligible email outbox records exist.
        """
        primary_key = Fernet.generate_key()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=["invalid-old-key"],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Invalid email outbox Fernet key configuration.",
            ):
                call_command(
                    "rotate_email_outbox_keys",
                    dry_run=True,
                )

    def test_command_rejects_missing_primary_key(self):
        """
        Ensure command-level preflight validation translates
        a missing primary Fernet key into a safe CommandError.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=None,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary Fernet key is not configured.",
            ):
                call_command("rotate_email_outbox_keys")

    def test_invalid_batch_size_takes_precedence_over_invalid_fernet_configuration(self):
        """
        Ensure invalid command arguments are rejected before
        Fernet configuration validation is performed.
        """
        primary_key = Fernet.generate_key()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=["invalid-old-key"],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "--batch-size must be a positive integer.",
            ):
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=0,
                )

    def test_command_suppresses_invalid_configuration_exception_chain(self):
        """
        Ensure command-level exception translation suppresses
        the underlying Fernet configuration exception chain.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY="invalid-primary-key",
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError) as context:
                call_command("rotate_email_outbox_keys")

        self.assertIsNone(context.exception.__cause__)
        self.assertTrue(context.exception.__suppress_context__)

    def test_command_suppresses_missing_key_exception_chain(self):
        """
        Ensure command-level exception translation suppresses
        the underlying missing Fernet key exception chain.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=None,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaises(CommandError) as context:
                call_command("rotate_email_outbox_keys")

        self.assertIsNone(context.exception.__cause__)
        self.assertTrue(context.exception.__suppress_context__)

    def test_command_does_not_expose_sensitive_configuration_in_traceback(self):
        """
        Ensure command-level exception translation prevents
        simulated sensitive information from appearing in
        the formatted traceback.
        """
        sensitive_value = "TEST_SECRET_DO_NOT_EXPOSE"

        with patch.object(
            Command,
            "validate_fernet_configuration",
            side_effect=InvalidEmailOutboxFernetKey(
                f"Sensitive configuration: {sensitive_value}"
            ),
        ):
            try:
                call_command("rotate_email_outbox_keys")
            except CommandError as exc:
                formatted_traceback = "".join(
                    traceback.format_exception(exc)
                )
            else:
                self.fail("Expected CommandError was not raised.")

        self.assertIn(
            "Invalid email outbox Fernet key configuration.",
            formatted_traceback,
        )
        self.assertNotIn(sensitive_value, formatted_traceback)
        self.assertNotIn(
            "InvalidEmailOutboxFernetKey",
            formatted_traceback,
        )

    def test_command_does_not_expose_sensitive_missing_key_details_in_traceback(self):
        """
        Ensure missing key exception translation prevents
        simulated sensitive information from appearing in
        the formatted traceback.
        """
        sensitive_value = "TEST_SECRET_DO_NOT_EXPOSE"

        with patch.object(
            Command,
            "validate_fernet_configuration",
            side_effect=MissingEmailOutboxFernetKey(
                f"Sensitive configuration: {sensitive_value}"
            ),
        ):
            try:
                call_command("rotate_email_outbox_keys")
            except CommandError as exc:
                formatted_traceback = "".join(
                    traceback.format_exception(exc)
                )
            else:
                self.fail("Expected CommandError was not raised.")

        self.assertIn(
            "Email outbox primary Fernet key is not configured.",
            formatted_traceback,
        )
        self.assertNotIn(sensitive_value, formatted_traceback)
        self.assertNotIn(
            "MissingEmailOutboxFernetKey",
            formatted_traceback,
        )

    def test_command_rejects_invalid_primary_key(self):
        """
        Ensure command-level preflight validation translates
        a malformed primary Fernet key into a safe CommandError.
        """
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY="invalid-primary-key",
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with self.assertRaisesMessage(
                CommandError,
                "Invalid email outbox Fernet key configuration.",
            ):
                call_command("rotate_email_outbox_keys")

    def test_rotate_record_skips_missing_record(self):
        """
        Ensure that a missing outbox record is skipped
        without raising an exception.
        """
        primary_key = Encryption.generate_key()
        record_id = uuid.uuid4()

        self.assertFalse(
            EmailOutbox.objects.filter(pk=record_id).exists()
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
            ):
            result = Command().rotate_record(record_id)

            self.assertFalse(result)

    def test_command_continues_rotation_after_missing_record(self):
        """
        Ensure that a missing record does not interrupt
        the rotation of other eligible outbox records.
        """
        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Test notification",
        }

        records = []

        for _ in range(2):
            encrypted_payload = Encryption(old_key).encrypt(
                original_payload
            )

            record = EmailOutbox.objects.create(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=encrypted_payload,
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

            records.append(record)

        original_tokens = [record.payload for record in records]
        missing_record_id = uuid.uuid4()

        self.assertFalse(
            EmailOutbox.objects.filter(pk=missing_record_id).exists()
        )

        record_ids = [
            records[0].pk,
            missing_record_id,
            records[1].pk,
        ]

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            with patch.object(
                Command,
                "get_record_batches",
                return_value=[record_ids],
            ):
                call_command(
                    "rotate_email_outbox_keys",
                    stdout=stdout,
                    stderr=stderr,
                )

        self.assertIn(
            "Successfully rotated 2 email outbox payload(s).",
            stdout.getvalue(),
        )

        self.assertEqual(stderr.getvalue(), "")

        for record, original_token in zip(records, original_tokens):
            record.refresh_from_db()

            self.assertNotEqual(record.payload, original_token)

            decrypted_payload = Encryption(primary_key).decrypt(
                record.payload,
                to_json=True,
            )

            self.assertEqual(decrypted_payload, original_payload)

        self.assertFalse(
            EmailOutbox.objects.filter(pk=missing_record_id).exists()
        )

        self.assertEqual(EmailOutbox.objects.count(), 2)

    def test_rotate_record_propagates_operational_error(self):
        """
        Ensure that a database retrieval failure propagates
        rather than being treated as a legitimate skip.
        """
        primary_key = Encryption.generate_key()
        record_id = uuid.uuid4()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            with patch.object(
                QuerySet,
                "get",
                side_effect=OperationalError(
                    "Simulated database failure."
                ),
            ) as mocked_get:
                with self.assertRaises(OperationalError):
                    Command().rotate_record(record_id)

                mocked_get.assert_called_once_with(pk=record_id)

    def test_command_stops_on_operational_error(self):
        """
        Ensure that an operational database failure terminates
        the command without processing subsequent records.
        """
        primary_key = Encryption.generate_key()
        record_ids  = [uuid.uuid4() for _ in range(3)]

        stdout = StringIO()
        stderr = StringIO()

        with override_settings(EMAIL_OUTBOX_FERNET_KEY=primary_key, EMAIL_OUTBOX_OLD_FERNET_KEYS=[]):

            with patch.object(EmailOutbox.objects, "exclude") as mocked_exclude:

                mocked_exclude.return_value.count.return_value = 3

                with patch.object(Command, "get_record_batches", return_value=[record_ids]):

                    with patch.object(Command, "rotate_record",
                        side_effect=[True, OperationalError("Simulated database failure."), True],
                    ) as mocked_rotate:

                        with self.assertRaises(OperationalError):
                            call_command(
                                "rotate_email_outbox_keys",
                                stdout=stdout,
                                stderr=stderr,
                            )

                        self.assertEqual(
                            mocked_rotate.call_args_list,
                            [
                                call(record_ids[0]),
                                call(record_ids[1]),
                            ],
                        )

        self.assertNotIn("Successfully rotated", stdout.getvalue())


class EmailOutboxKeyRotationTransactionTests(TransactionTestCase):
    """
    Tests for independently verifying transaction commitment
    and preservation of committed progress during email outbox
    key rotation failures.
    """

    def test_fail_fast_preserves_committed_rotation(self):
        """
        Verify that a successful rotation remains committed
        and independently visible after a subsequent
        InvalidToken failure terminates the command.
        """

        old_key = Encryption.generate_key()
        primary_key = Encryption.generate_key()
        unrelated_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Transaction durability test",
        }

        record_a_id = uuid.UUID(int=1)
        record_b_id = uuid.UUID(int=2)
        record_c_id = uuid.UUID(int=3)

        original_token_a = Encryption(old_key).encrypt(original_payload)
        original_token_b = Encryption(unrelated_key).encrypt(original_payload)
        original_token_c = Encryption(old_key).encrypt(original_payload)

        record_a = EmailOutbox.objects.create(
            pk=record_a_id,
            email_type=EmailOutboxType.NOTIFICATION,
            payload=original_token_a,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        record_b = EmailOutbox.objects.create(
            pk=record_b_id,
            email_type=EmailOutboxType.NOTIFICATION,
            payload=original_token_b,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        record_c = EmailOutbox.objects.create(
            pk=record_c_id,
            email_type=EmailOutboxType.NOTIFICATION,
            payload=original_token_c,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            with self.assertRaisesMessage(
                CommandError,
                f"Aborted: Failed to rotate EmailOutbox pk={record_b_id} due to InvalidToken.",
            ):
                call_command(
                    "rotate_email_outbox_keys",
                    fail_fast=True,
                    batch_size=1,
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

        observer_connection = connection.copy()

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()") # returns the process identifier of the server backend handling the current database session.
                original_backend_pid = cursor.fetchone()[0]

            with observer_connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                observer_backend_pid = cursor.fetchone()[0]

            self.assertNotEqual(original_backend_pid, observer_backend_pid)

            table_name = observer_connection.ops.quote_name(
                EmailOutbox._meta.db_table
            )

            pk_column = observer_connection.ops.quote_name(
                EmailOutbox._meta.pk.column
            )

            payload_column = observer_connection.ops.quote_name(
                EmailOutbox._meta.get_field("payload").column
            )

            with observer_connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT {pk_column}, {payload_column}
                    FROM {table_name}
                    WHERE {pk_column} IN (%s, %s, %s)
                    """,
                    [record_a_id, record_b_id, record_c_id],
                )

                observed_payloads = dict(cursor.fetchall())

            self.assertEqual(
                set(observed_payloads.keys()),
                {record_a_id, record_b_id, record_c_id},
            )

            self.assertNotEqual(
                observed_payloads[record_a_id],
                original_token_a,
            )

            decrypted_payload_a = Encryption(primary_key).decrypt(
                observed_payloads[record_a_id],
                to_json=True,
            )

            self.assertEqual(decrypted_payload_a, original_payload)

            self.assertEqual(
                observed_payloads[record_b_id],
                original_token_b,
            )

            self.assertEqual(
                observed_payloads[record_c_id],
                original_token_c,
            )

        finally:
            observer_connection.close()

    def test_concurrent_rotation_preserves_primary_key_token(self):
        """
        Verify that competing rotations of the same record
        experience genuine PostgreSQL lock contention and
        preserve the exact token produced by the first rotation.
        """

        old_key     = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        original_payload = {
            "recipient": "test@example.com",
            "subject": "Concurrent rotation test",
        }

        original_token = Encryption(old_key).encrypt(original_payload)

        record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=original_token,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        backend_pid_queue = Queue(maxsize=1)

        def run_competing_rotation():
            try:

                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout= '15s'")
                    cursor.execute("SET statement_timeout = '20s'")

                    cursor.execute('SELECT pg_backend_pid()')
                    backend_pid = cursor.fetchone()[0]

                backend_pid_queue.put(backend_pid)
                return Command().rotate_record(record.pk)

            finally:
                connection.close()

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key]
        ):

            with ThreadPoolExecutor(max_workers=1) as executor:
                with transaction.atomic():

                    result_a = Command().rotate_record(record.pk)

                    self.assertTrue(result_a)

                    record.refresh_from_db()
                    rotated_token_a = record.payload

                    self.assertNotEqual(
                        rotated_token_a,
                        original_token
                    )

                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_backend_pid()")
                        backend_pid_a = cursor.fetchone()[0]

                    rotation_b_future = executor.submit(
                        run_competing_rotation
                    )

                    backend_pid_b = backend_pid_queue.get(timeout=5)

                    self.assertNotEqual(
                        backend_pid_a,
                        backend_pid_b
                    )

                    deadline = time.monotonic() + 5
                    contention_observed = False

                    while time.monotonic() < deadline:
                        with connection.cursor() as cursor:
                            cursor.execute(
                                "SELECT pg_blocking_pids(%s)",
                                [backend_pid_b],
                            )

                            blocking_pids = cursor.fetchone()[0]

                        if backend_pid_a in blocking_pids:
                            contention_observed = True
                            break

                        time.sleep(0.1)

                    self.assertTrue(
                        contention_observed,
                        "Rotation B was not observed waiting "
                        "for Transaction A's lock.",
                    )

                result_b = rotation_b_future.result(timeout=5)
                self.assertFalse(result_b)

                record.refresh_from_db()

                self.assertEqual(
                    record.payload,
                    rotated_token_a,
                    "Rotation B modified the encrypted token "
                    "produced by Rotation A.",
                )

                decrypted_payload = Encryption(
                    encryption_key=primary_key
                ).decrypt(record.payload, to_json=True)

                self.assertEqual(
                    decrypted_payload,
                    original_payload,
                )
