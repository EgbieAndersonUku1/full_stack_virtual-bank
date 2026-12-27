from io import StringIO

from cryptography.fernet import InvalidToken
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from uuid import UUID

from email_outbox.models import (
    EmailOutbox,
    EmailOutboxSupersededReason,
    EmailOutboxType,
    Status,
)
from email_outbox.payload_codec import decrypt_payload
from utils.security.encryption import Encryption


class EmailOutboxKeyRotationLifecycleTests(TransactionTestCase):
    """
    Exercise the email outbox key rotation lifecycle using
    disposable encryption keys and isolated test data.
    """

    def get_stored_payloads(self):
        return dict(
            EmailOutbox.objects.values_list("pk", "payload")
        )

    def test_successful_key_rotation_lifecycle(self):
        """
        Verify configuration transition, dry-run behaviour,
        rotation, independent verification, safe re-execution
        and removal of the previous key from active configuration.
        """
        old_key = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        old_payload = {"payload": "Original test payload"}
        new_payload = {"payload": "Current test payload"}

        old_token = Encryption(old_key).encrypt(old_payload)
        new_token = Encryption(primary_key).encrypt(new_payload)

        old_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=old_token,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        new_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload=new_token,
            status=Status.PENDING,
            scheduled_at=timezone.now(),
        )

        empty_record = EmailOutbox.objects.create(
            email_type=EmailOutboxType.NOTIFICATION,
            payload="",
            status=Status.SUPERSEDED,
            superseded_at=timezone.now(),
            superseded_reason=(
                EmailOutboxSupersededReason.CANCELLED
            ),
            scheduled_at=timezone.now(),
        )

        original_payloads = self.get_stored_payloads()
        original_updated_at = old_record.updated_at

        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            # Both keys remain usable for decryption.
            self.assertEqual(
                decrypt_payload(old_token), old_payload
            )
            self.assertEqual(
                decrypt_payload(new_token), new_payload
            )

            # Independent verification must fail before rotation.
            verification_output = StringIO()

            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    batch_size=1,
                    stdout=verification_output,
                    stderr=StringIO(),
                )

            self.assertIn(
                "examined=2, verified=1, failed=1.",
                verification_output.getvalue(),
            )
            self.assertEqual(
                self.get_stored_payloads(), original_payloads
            )

            # The dry run counts eligible records without writes.
            dry_run_output = StringIO()

            call_command(
                "rotate_email_outbox_keys",
                dry_run=True,
                batch_size=1,
                stdout=dry_run_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "Dry run: 2 email outbox payload(s) "
                "eligible for rotation.",
                dry_run_output.getvalue(),
            )
            self.assertEqual(
                self.get_stored_payloads(), original_payloads
            )

            # Rotate only the old-key payload.
            rotation_output = StringIO()

            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=rotation_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "Successfully rotated 1 email outbox payload(s).",
                rotation_output.getvalue(),
            )

            old_record.refresh_from_db()
            new_record.refresh_from_db()
            empty_record.refresh_from_db()

            self.assertNotEqual(old_record.payload, old_token)
            self.assertEqual(new_record.payload, new_token)
            self.assertEqual(empty_record.payload, "")
            self.assertEqual(old_record.status, Status.PENDING)
            self.assertEqual(old_record.attempt_count, 0)
            self.assertEqual(old_record.updated_at, original_updated_at)

            self.assertEqual(
                Encryption(primary_key).decrypt(
                    old_record.payload, to_json=True
                ),
                old_payload,
            )

            with self.assertRaises(InvalidToken):
                Encryption(old_key).decrypt(old_record.payload)

            # Verify the completed rotation independently.
            verification_output = StringIO()

            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=verification_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "examined=2, verified=2, failed=0.",
                verification_output.getvalue(),
            )

            rotated_payloads = self.get_stored_payloads()

            # Re-execution preserves already-rotated tokens.
            repeat_output = StringIO()

            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=repeat_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "Successfully rotated 0 email outbox payload(s).",
                repeat_output.getvalue(),
            )
            self.assertEqual(
                self.get_stored_payloads(), rotated_payloads
            )

        # Simulate removal of the previous key from configuration.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            verification_output = StringIO()

            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=verification_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "examined=2, verified=2, failed=0.",
                verification_output.getvalue(),
            )

            self.assertEqual(
                decrypt_payload(old_record.payload), old_payload
            )
            self.assertEqual(
                decrypt_payload(new_record.payload), new_payload
            )
            self.assertEqual(
                self.get_stored_payloads(), rotated_payloads
            )

            # Historical ciphertext still requires the old key.
            with self.assertRaises(InvalidToken):
                decrypt_payload(old_token)

    def test_partial_rotation_and_forward_recovery(self):
        """
        Verify that fail-fast rotation preserves committed
        progress and supports controlled forward recovery
        after restoration of a missing historical key.
        """
        old_key = Encryption.generate_key()
        primary_key = Encryption.generate_key()
        historical_key = Encryption.generate_key()

        fixtures = [
            (UUID(int=1), old_key, {"payload": "First"}),
            (UUID(int=2), historical_key, {"payload": "Second"}),
            (UUID(int=3), old_key, {"payload": "Third"}),
        ]

        expected_plaintexts = {}

        for record_id, key, payload in fixtures:
            EmailOutbox.objects.create(
                pk=record_id,
                email_type=EmailOutboxType.NOTIFICATION,
                payload=Encryption(key).encrypt(payload),
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

            expected_plaintexts[record_id] = payload

        original_payloads = self.get_stored_payloads()

        first_id = UUID(int=1)
        second_id = UUID(int=2)
        third_id = UUID(int=3)

        # Begin rotation without the required historical key.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[old_key],
        ):
            with self.assertRaisesMessage(
                CommandError,
                f"Aborted: Failed to rotate EmailOutbox "
                f"pk={second_id} due to InvalidToken.",
            ):
                call_command(
                    "rotate_email_outbox_keys",
                    batch_size=1,
                    fail_fast=True,
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

            partial_payloads = self.get_stored_payloads()

            # The first record's completed rotation is preserved.
            self.assertNotEqual(
                partial_payloads[first_id],
                original_payloads[first_id],
            )

            self.assertEqual(
                Encryption(primary_key).decrypt(
                    partial_payloads[first_id], to_json=True
                ),
                expected_plaintexts[first_id],
            )

            # The failed and unprocessed records remain unchanged.
            self.assertEqual(
                partial_payloads[second_id],
                original_payloads[second_id],
            )

            self.assertEqual(
                partial_payloads[third_id],
                original_payloads[third_id],
            )

            # Partial rotation must not pass independent verification.
            verification_output = StringIO()

            with self.assertRaisesMessage(
                CommandError,
                "Email outbox primary-key verification failed.",
            ):
                call_command(
                    "verify_email_outbox_keys",
                    batch_size=1,
                    stdout=verification_output,
                    stderr=StringIO(),
                )

            self.assertIn(
                "examined=3, verified=1, failed=2.",
                verification_output.getvalue(),
            )

            self.assertEqual(
                self.get_stored_payloads(), partial_payloads
            )

        # Restore the missing historical key and recover forward.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[
                old_key,
                historical_key,
            ],
        ):
            recovery_output = StringIO()

            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=recovery_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "Successfully rotated 2 email outbox payload(s).",
                recovery_output.getvalue(),
            )

            recovered_payloads = self.get_stored_payloads()

            # Previously committed progress must remain unchanged.
            self.assertEqual(
                recovered_payloads[first_id],
                partial_payloads[first_id],
            )

            verification_output = StringIO()

            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=verification_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "examined=3, verified=3, failed=0.",
                verification_output.getvalue(),
            )

            self.assertEqual(
                self.get_stored_payloads(), recovered_payloads
            )

        # Confirm all recovered payloads require only the primary key.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            for record_id, payload in recovered_payloads.items():
                with self.subTest(record_id=record_id):
                    self.assertEqual(
                        decrypt_payload(payload),
                        expected_plaintexts[record_id],
                    )

    def test_historical_key_dependency_and_recovery(self):
        """
        Verify that live payload rotation does not eliminate
        historical encryption key dependencies and that
        retained historical keys support controlled recovery.
        """
        old_key = Encryption.generate_key()
        historical_key = Encryption.generate_key()
        primary_key = Encryption.generate_key()

        fixtures = [
            (old_key, {"payload": "Former primary payload"}),
            (historical_key, {"payload": "Historical payload"}),
            (primary_key, {"payload": "Current primary payload"}),
        ]

        expected_plaintexts = {}
        historical_record_ids = []

        for key, plaintext in fixtures:
            record = EmailOutbox.objects.create(
                email_type=EmailOutboxType.NOTIFICATION,
                payload=Encryption(key).encrypt(plaintext),
                status=Status.PENDING,
                scheduled_at=timezone.now(),
            )

            expected_plaintexts[record.pk] = plaintext

            if key != primary_key:
                historical_record_ids.append(record.pk)

        # Preserve an in-memory representation of historical ciphertext.
        historical_snapshot = self.get_stored_payloads()

        # Rotate the live records while retaining all required keys.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[
                old_key,
                historical_key,
            ],
        ):
            rotation_output = StringIO()

            call_command(
                "rotate_email_outbox_keys",
                batch_size=1,
                stdout=rotation_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "Successfully rotated 2 email outbox payload(s).",
                rotation_output.getvalue(),
            )

        rotated_payloads = self.get_stored_payloads()

        # Remove historical keys from the active test configuration.
        with override_settings(
            EMAIL_OUTBOX_FERNET_KEY=primary_key,
            EMAIL_OUTBOX_OLD_FERNET_KEYS=[],
        ):
            verification_output = StringIO()

            call_command(
                "verify_email_outbox_keys",
                batch_size=1,
                stdout=verification_output,
                stderr=StringIO(),
            )

            self.assertIn(
                "examined=3, verified=3, failed=0.",
                verification_output.getvalue(),
            )

            # All live payloads remain accessible.
            for record_id, token in rotated_payloads.items():
                with self.subTest(record_id=record_id):
                    self.assertEqual(
                        decrypt_payload(token),
                        expected_plaintexts[record_id],
                    )

            # Historical ciphertext still depends on previous keys.
            for record_id in historical_record_ids:
                with self.subTest(record_id=record_id):
                    with self.assertRaises(InvalidToken):
                        decrypt_payload(
                            historical_snapshot[record_id]
                        )

            # Simulate authorised historical key recovery.
            with override_settings(
                EMAIL_OUTBOX_FERNET_KEY=primary_key,
                EMAIL_OUTBOX_OLD_FERNET_KEYS=[
                    old_key,
                    historical_key,
                ],
            ):
                for record_id, token in historical_snapshot.items():
                    with self.subTest(record_id=record_id):
                        self.assertEqual(
                            decrypt_payload(token),
                            expected_plaintexts[record_id],
                        )

                self.assertEqual(
                    self.get_stored_payloads(), rotated_payloads
                )

            # Temporary historical key access has been withdrawn.
            for record_id in historical_record_ids:
                with self.subTest(record_id=record_id):
                    with self.assertRaises(InvalidToken):
                        decrypt_payload(
                            historical_snapshot[record_id]
                        )

            self.assertEqual(
                self.get_stored_payloads(), rotated_payloads
            )
