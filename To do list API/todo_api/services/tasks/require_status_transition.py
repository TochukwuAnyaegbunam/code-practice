from todo_api.enums.task_status import TaskStatus
from todo_api.services.tasks.exceptions import TaskStatusTransitionError
from todo_api.services.tasks.status_transitions import ALLOWED_STATUS_TRANSITIONS

def require_status_transition(
    current_status: str,
    new_status: TaskStatus,
) -> None:
    current = TaskStatus(current_status)

    if current == new_status:
        return

    if new_status not in ALLOWED_STATUS_TRANSITIONS[current]:
        raise TaskStatusTransitionError(
            f"Cannot change task status from "
            f"'{current.value}' to '{new_status.value}'"
        )