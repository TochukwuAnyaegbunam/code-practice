class AttachmentServiceError(Exception):
    default_message = "Attachment operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)


class InvalidAttachmentError(AttachmentServiceError):
    default_message = "The attachment is empty, damaged or invalid"


class UnsupportedAttachmentTypeError(AttachmentServiceError):
    default_message = "This attachment file type is not supported"


class AttachmentTooLargeError(AttachmentServiceError):
    default_message = "Attachments must not exceed 10 MB"

class AttachmentLimitError(AttachmentServiceError):
    default_message = "This task already has the maximum of 10 attachments"


class AttachmentConflictError(AttachmentServiceError):
    default_message = (
        "The task, permissions or upload reservation changed. "
        "Refresh and retry."
    )

class AttachmentStorageError(AttachmentServiceError):
    default_message = "Attachment storage is temporarily unavailable"


class AttachmentNotFoundError(AttachmentServiceError):
    default_message = "Attachment not found"


class AttachmentPermissionError(AttachmentServiceError):
    default_message = "You do not have permission to delete this attachment"
