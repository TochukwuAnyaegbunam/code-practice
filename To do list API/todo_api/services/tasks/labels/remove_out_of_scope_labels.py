from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.services.labels.permissions import task_label_scope_filter

async def remove_out_of_scope_labels(
    database: AsyncSession,
    task: Tasks,
) -> None:
    matching_label = (
        select(Label.id).where(
            Label.id == TaskLabel.label_id,
            task_label_scope_filter(task),
        ).correlate(TaskLabel).exists()
    )

    await database.execute(
        delete(TaskLabel).where(
            TaskLabel.task_id == task.id,
            ~matching_label,
        ),
        execution_options={"synchronize_session": False},
    )