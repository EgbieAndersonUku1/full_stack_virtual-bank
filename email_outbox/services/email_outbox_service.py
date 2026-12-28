from datetime import datetime
from uuid import UUID

from django.db import transaction
from django.utils import timezone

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
}


class EmailOutboxService:
    """
    Coordinates the creation and lifecycle management
    of transactional email outbox requests.
    """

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

    @classmethod
    def create_request(
        cls,
        *,
        email_type: EmailOutboxType,
        payload: dict,
        scheduled_at: datetime,
        priority: EmailOutboxPriority = EmailOutboxPriority.NORMAL,
        correlation_id: UUID = None,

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

        encrypted_payload = encrypt_payload(
            email_type=schema_email_type,
            payload=payload,
        )

        with transaction.atomic():
            return EmailOutbox.objects.create(
                email_type=email_type,
                priority=priority,
                correlation_id=correlation_id,
                payload=encrypted_payload,
                payload_version=payload["schema_version"],
                status=Status.PENDING,
                scheduled_at=scheduled_at,
        )
