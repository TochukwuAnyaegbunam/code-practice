class TeamServiceError(Exception):
    default_message = "Team operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)


class TeamNotFoundError(TeamServiceError):
    default_message = "Team not found"


class TeamPermissionError(TeamServiceError):
    default_message = "Only the team owner or an admin can perform this operation"


class MemberAccountNotFoundError(TeamServiceError):
    default_message = "No verified account exists for this email"


class TeamMemberAlreadyExistsError(TeamServiceError):
    default_message = "This user already belongs to the team"


class TeamCreatorRemovalError(TeamServiceError):
    default_message = "The team creator cannot be removed"

class TeamOwnerNotEligibleError(TeamServiceError):
    default_message = "The new owner must be an active, verified team member"


class TeamOwnershipConflictError(TeamServiceError):
    default_message = (
        "Team ownership, permissions or membership changed. Refresh and retry."
    )

class TeamListOwnershipError(TeamServiceError):
    default_message = (
        "Transfer this member's team-list ownership "
        "before removing them from the team."
    )