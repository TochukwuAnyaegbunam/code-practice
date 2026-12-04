from dataclasses import dataclass


@dataclass(frozen=True)
class InvitationDeliveryContent:
    recipient_id: int | None
    recipient_email: str
    title: str
    message: str
    event_type: str
    data: dict[str, object]