from django.core.management.base import BaseCommand, CommandError

from email_outbox.models import EmailOutbox
from email_outbox.payload_codec import (
    is_encrypted_with_primary_key,
    validate_primary_fernet_configuration,
)
from utils.custom_errors import (
    InvalidEmailOutboxFernetKey,
    MissingEmailOutboxFernetKey,
)


class Command(BaseCommand):
    """
    Independently verify that all non-empty email outbox
    payloads can be authenticated and decrypted using only
    the current primary Fernet key.
    """

    help = (
        "Verify email outbox payloads using only the current "
        "primary Fernet key without modifying stored payloads."
    )

    def add_arguments(self, parser):
        """
        Define the command-line arguments supported by
        the post-rotation verification command.
        """
        parser.add_argument(
            "--batch-size",
            type=int,
            default=100,
            help=(
                "Maximum number of email outbox records "
                "retrieved per verification batch."
            ),
        )

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        verified_count = 0
        failed_count = 0
        failed_record_ids = []
        failure_report_limit = 20

        if batch_size <= 0:
            raise CommandError(
                "Batch size must be a positive integer."
            )

        try:
            validate_primary_fernet_configuration()
        except MissingEmailOutboxFernetKey:
            raise CommandError(
                "EMAIL_OUTBOX_FERNET_KEY is not configured."
            ) from None
        except InvalidEmailOutboxFernetKey:
            raise CommandError(
                "EMAIL_OUTBOX_FERNET_KEY is invalid."
            ) from None

        for records in self.get_record_batches(batch_size):
            for record_id, encrypted_payload in records:
                if is_encrypted_with_primary_key(encrypted_payload):
                    verified_count += 1
                else:
                    failed_count += 1

                    if len(failed_record_ids) < failure_report_limit:
                        failed_record_ids.append(record_id)

        omitted_failure_count = failed_count - len(failed_record_ids)
        examined_count = verified_count + failed_count

        self.stdout.write(
            f"Verification summary: "
            f"examined={examined_count}, "
            f"verified={verified_count}, "
            f"failed={failed_count}."
        )

        if failed_record_ids:
            self.stderr.write("Failed record IDs:")

            for record_id in failed_record_ids:
                self.stderr.write(f"  - {record_id}")

        if omitted_failure_count > 0:
            self.stderr.write(
                f"Additional failed record IDs omitted: "
                f"{omitted_failure_count}."
            )

        if failed_count > 0:
            raise CommandError(
                "Email outbox primary-key verification failed."
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Email outbox primary-key verification passed."
            )
        )

    def get_record_batches(self, batch_size):
        """
        Retrieve non-empty email outbox payloads and their
        record IDs in bounded batches using keyset pagination.
        """
        last_id = None

        while True:
            queryset = (
                EmailOutbox.objects
                .exclude(payload="")
                .order_by("pk")
            )

            if last_id is not None:
                queryset = queryset.filter(pk__gt=last_id)

            records = list(
                queryset.values_list("pk", "payload")[:batch_size]
            )

            if not records:
                break

            yield records
            last_id = records[-1][0]
