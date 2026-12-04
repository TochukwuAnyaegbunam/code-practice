class InvitationServiceError(Exception):
    default_message = "Invitation operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)


class InvitationNotFoundError(InvitationServiceError):
    default_message = "Invitation not found"


class InvitationPermissionError(InvitationServiceError):
    default_message = "You do not have permission for this invitation"


class InvitationConflictError(InvitationServiceError):
    default_message = (
        "The invitation or your permissions changed. Refresh and retry."
    )


class InvitationExpiredError(InvitationServiceError):
    default_message = "This invitation has expired"


class InvalidInvitationTokenError(InvitationServiceError):
    default_message = "The invitation token is invalid"


class InvitationRecipientNotEligibleError(InvitationServiceError):
    default_message = (
        "The recipient must be an active, verified member "
        "of the list's team"
    )


class InvitationScopeError(InvitationServiceError):
    default_message = "Choose exactly one invitation destination"


class InvitationDeliveryCancelled(Exception):
    pass