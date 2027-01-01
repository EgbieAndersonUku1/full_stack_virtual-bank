from datetime import datetime
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from authentication.models import Verification
from email_outbox.models import (
    EmailOutbox,
    EmailOutboxPriority,
    EmailOutboxType,
    Status,
)
from email_outbox.payload_codec import encrypt_payload
from email_outbox.payload_schema import EmailTypesSchemaName


EMAIL_TYPE_SCHEMA_MAP = {
    EmailOutboxType.NOTIFICATION: EmailTypesSchemaName.NOTIFICATION,
    EmailOutboxType.EMAIL_VERIFICATION: EmailTypesSchemaName.EMAIL_VERIFICATION,
    EmailOutboxType.PASSWORD_RESET: EmailTypesSchemaName.PASSWORD_RESET,
}

EMAIL_TYPE_VERIFICATION_MAP = {
    EmailOutboxType.EMAIL_VERIFICATION: (
        Verification.VerificationType.EMAIL_VERIFICATION
    ),

    EmailOutboxType.PASSWORD_RESET: (
        Verification.VerificationType.PASSWORD_RESET
    )
}

class EmailOutboxService:
    """
    Coordinates the creation and lifecycle management
    of transactional email outbox requests.
    """
    @staticmethod
    def _resolve_verification(
        email_type: EmailOutboxType,
        verification: Verification | None,
    ) -> Verification | None:
        """
        Validate the verification relationship and return
        the corresponding locked database record.

        Must be called inside an active database transaction.
        """

        if email_type == EmailOutboxType.NOTIFICATION:
            if verification is not None:
                raise ValueError(
                    "Notification requests must not reference a verification."
                )

            return None

        if verification is None:
            raise ValueError(
                "A verification record is required for this email type."
            )

        if not isinstance(verification, Verification):
            raise TypeError(
                "Verification must be an instance of Verification."
            )

        if verification.pk is None or verification._state.adding:
            raise ValueError(
                "Verification must be saved before creating an outbox request."
            )

        try:

            locked_verification = Verification.get_locked_verification(verification.pk)
        except Verification.DoesNotExist:
            raise ValueError(
                "Verification record does not exist."
            ) from None

        expected_type = EMAIL_TYPE_VERIFICATION_MAP[email_type]

        if locked_verification.verification_type != expected_type:
            raise ValueError(
                "Verification type does not match the email outbox type."
            )

        return locked_verification

    @staticmethod
    def _validate_priority(priority: EmailOutboxPriority) -> None:
        """
        Ensure that the supplied priority is an approved
        EmailOutboxPriority enum member.
        """
        if not isinstance(priority, EmailOutboxPriority):
            raise TypeError(
                "The priority is not an instance of EmailOutboxPriority. "
                f"Got type {type(priority).__name__}"
            )

    @staticmethod
    def _validate_correlation_id(correlation_id: UUID | None) -> None:
        """
        Ensure that the correlation identifier is either
        a UUID instance or None.
        """
        if correlation_id is not None and not isinstance(correlation_id, UUID):
            raise TypeError(
                "Correlation id must be None or a UUID. "
                f"Got type {type(correlation_id).__name__}"
            )

    @staticmethod
    def _validate_scheduled_at(scheduled_at: datetime) -> None:
        """
        Ensure that the scheduling timestamp is a timezone-aware
        datetime instance.
        """
        if (
            not isinstance(scheduled_at, datetime)
            or timezone.is_naive(scheduled_at)
        ):
            raise ValueError(
                "scheduled_at must be a timezone-aware datetime."
            )

    @staticmethod
    def _validate_no_active_request(verification: Verification | None) -> None:
        """
        Ensure that no active email outbox request already
        exists for the supplied verification record.

        Must be called inside a transaction after acquiring
        the verification row lock.
        """

        if verification is None:
            return

        active_request_exists = EmailOutbox.objects.filter(
            verification_id=verification.pk,
            status__in=[
                Status.PENDING,
                Status.PROCESSING,
            ],
        ).exists()

        if active_request_exists:
            raise ValueError(
                "An active outbox request already exists for this verification."
            )

    @classmethod
    def create_request(
        cls,
        *,
        email_type: EmailOutboxType,
        payload: dict,
        scheduled_at: datetime,
        priority: EmailOutboxPriority = EmailOutboxPriority.NORMAL,
        correlation_id: UUID = None,
        verification: Verification | None = None,
    ) -> EmailOutbox:
        """
        Create a validated, encrypted email outbox request.
        """

        schema_email_type = EMAIL_TYPE_SCHEMA_MAP.get(email_type)

        if schema_email_type is None:
            raise ValueError("Unsupported email outbox type.")

        cls._validate_priority(priority)
        cls._validate_correlation_id(correlation_id)
        cls._validate_scheduled_at(scheduled_at)
        locked_verification = cls._resolve_verification(email_type, verification)

        cls._validate_no_active_request(locked_verification)

        encrypted_payload = encrypt_payload(
            email_type=schema_email_type,
            payload=payload,
        )

        with transaction.atomic():
            return EmailOutbox.objects.create(
                email_type=email_type,
                priority=priority,
                correlation_id=correlation_id,
                verification=locked_verification,
                payload=encrypted_payload,
                payload_version=payload["schema_version"],
                status=Status.PENDING,
                scheduled_at=scheduled_at,
            )
