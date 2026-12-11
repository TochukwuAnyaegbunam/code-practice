from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team


RESOURCE_MODELS = {
    TrashResourceType.TEAM: Team,
    TrashResourceType.LIST: TaskList,
    TrashResourceType.TASK: Tasks,
    TrashResourceType.COMMENT: TaskComment,
    TrashResourceType.ATTACHMENT: TaskAttachment,
}
