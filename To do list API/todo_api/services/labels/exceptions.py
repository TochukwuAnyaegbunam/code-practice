class LabelServiceError(Exception):
    default_message = "Label operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)

class LabelNotFoundError(LabelServiceError):
    default_message = "Label not found"

class LabelPermissionError(LabelServiceError):
    default_message = "You do not have permission to manage this label"

class LabelConflictError(LabelServiceError):
    default_message = (
        "The label or your permissions changed. Refresh and retry."
    )

class LabelScopeError(LabelServiceError):
    default_message = (
        "The label must belong to the task's personal owner or team"
    )