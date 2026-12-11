from enum import Enum


class TrashResourceType(str, Enum):
    TASK = "task"
    LIST = "list"
    TEAM = "team"
    COMMENT = "comment"
    ATTACHMENT = "attachment"
