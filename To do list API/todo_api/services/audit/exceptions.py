class AuditServiceError(Exception):
    default_message = "Audit operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)


class AuditPermissionError(AuditServiceError):
    default_message = "Administrator access is required"


class AuditNotFoundError(AuditServiceError):
    default_message = "Audit record not found"