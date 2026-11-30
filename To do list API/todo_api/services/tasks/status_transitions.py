from todo_api.enums.task_status import TaskStatus

ALLOWED_STATUS_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.PENDING: frozenset({
        TaskStatus.IN_PROGRESS,
        TaskStatus.POSTPONED,
    }),
    TaskStatus.IN_PROGRESS: frozenset({
        TaskStatus.RESOLVED,
        TaskStatus.POSTPONED,
    }),
    TaskStatus.RESOLVED: frozenset({
        TaskStatus.PENDING,
    }),
    TaskStatus.POSTPONED: frozenset({
        TaskStatus.PENDING,
        TaskStatus.IN_PROGRESS,
    }),
}