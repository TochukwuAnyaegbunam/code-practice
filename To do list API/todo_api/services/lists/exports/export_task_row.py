from dataclasses import dataclass


@dataclass(frozen=True)
class ExportTaskRow:
    id: int
    parent_task_id: int | None
    title: str
    description: str | None
    status: str
    priority: str
    assignee_id: int
    assignee: str | None
    creator_id: int | None
    creator: str | None
    due_at: int | None
    created_at: int
    updated_at: int
    labels: tuple[str, ...] = ()