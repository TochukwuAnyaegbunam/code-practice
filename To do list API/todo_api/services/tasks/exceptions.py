class TaskServiceError(Exception):
    default_message = "Task operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)


class TaskNotFoundError(TaskServiceError):
    default_message = "Task not found"


class TaskPermissionError(TaskServiceError):
    default_message = "You do not have permission for this task operation"


class TaskAssigneeNotEligibleError(TaskServiceError):
    default_message = (
        "The assignee must be active, email-verified "
        "and eligible for this task's list or team."
    )


class TaskAssignmentConflictError(TaskServiceError):
    default_message = (
        "The task or team membership changed. Refresh and retry."
    )

class TaskScheduleError(TaskServiceError):
    default_message = "Invalid task reminder schedule"

class TaskOwnershipTransferError(TaskServiceError):
    default_message = (
        "The new owner must be an active, verified member of the task's team"
    )


class TaskOwnershipConflictError(TaskServiceError):
    default_message = (
        "The task, permissions or membership changed. Refresh and retry."
    )

class TaskListScopeError(TaskServiceError):
    default_message = (
        "The task and list must belong to the same user or team"
    )

class TaskStatusTransitionError(TaskServiceError):
    default_message = "This task status transition is not allowed"

class TaskHierarchyError(TaskServiceError):
    default_message = "Only top-level tasks can have subtasks"

class TaskOrderError(TaskServiceError):
    default_message = "Invalid task ordering request"

class TaskBulkSelectionError(TaskServiceError):
    default_message = (
        "A parent task and its subtask cannot be selected together"
    )