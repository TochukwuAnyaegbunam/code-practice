class CommentServiceError(Exception):
    default_message = "Comment operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)

class CommentNotFoundError(CommentServiceError):
    default_message = "Comment not found"

class CommentPermissionError(CommentServiceError):
    default_message = "Only the comment author can edit this comment"

class CommentConflictError(CommentServiceError):
    default_message = (
        "The comment, task or your permissions changed. "
        "Refresh and retry."
    )

class CommentMentionError(CommentServiceError):
    default_message = (
        "Every mentioned user must be active, email-verified "
        "and able to view this task."
    )