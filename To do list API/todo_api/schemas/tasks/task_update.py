from todo_api.enums.task_status import TaskStatus

from .task_fields import TaskFields

class TaskUpdate(TaskFields):
    Status: TaskStatus