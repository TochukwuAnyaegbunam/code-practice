class TrashServiceError(Exception):
    default_message = "Trash operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = message if message is not None else self.default_message
        super().__init__(self.message)


class TrashNotFoundError(TrashServiceError):
    default_message = "Deleted resource not found"


class TrashPermissionError(TrashServiceError):
    default_message = "You no longer have permission to perform this operation"


class TrashConflictError(TrashServiceError):
    default_message = "The resource or its dependencies changed. Refresh and retry."


class TrashRetentionExpiredError(TrashServiceError):
    default_message = "The retention period has expired"
