from collections.abc import Sequence

from todo_api.models.task import Tasks
from todo_api.services.tasks.exceptions import TaskBulkSelectionError

def reject_bulk_overlap(tasks: Sequence[Tasks]) -> None:
    selected_ids = {task.id for task in tasks}

    if any(
        task.parent_task_id in selected_ids
        for task in tasks
    ):
        raise TaskBulkSelectionError()