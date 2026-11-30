class ListServiceError(Exception):
    default_message = "List operation failed"
    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)

class ListNotFoundError(ListServiceError):
    default_message = "List not found"

class ListPermissionError(ListServiceError):
    default_message = "You do not have permission for this list operation"

class ListArchivedError(ListServiceError):
    default_message = "Restore this list before changing its contents"

class ListConflictError(ListServiceError):
    default_message = (
        "The list or your permissions changed. Refresh and retry."
    )

class ListMemberNotEligibleError(ListServiceError):
    default_message = (
        "Choose an active, verified user. "
        "Team lists require a member of that team."
    )


class ListOwnerRoleError(ListServiceError):
    default_message = (
        "The list owner's access cannot be changed here. "
        "Use ownership transfer instead."
    )

class ListOwnerNotEligibleError(ListServiceError):
    default_message = (
        "The new owner must be active and verified, and must "
        "already have access through personal-list membership "
        "or membership of the list's team."
    )