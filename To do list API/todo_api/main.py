#import from libraries
from contextlib import asynccontextmanager
from asyncio import to_thread
from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

#import from project files
from todo_api.routers import trash
from todo_api.services.trash.exceptions import (
    TrashConflictError,
    TrashNotFoundError,
    TrashPermissionError,
    TrashRetentionExpiredError,
    TrashServiceError,
)

from todo_api.database import async_engine
from todo_api.config import settings
from todo_api.routers import users,tasks,teams,notifications,lists,labels
from todo_api.services.notifications.exceptions import NotificationNotFoundError
from todo_api.services.tasks.exceptions import (
    TaskNotFoundError,
    TaskAssigneeNotEligibleError,
    TaskAssignmentConflictError,
    TaskPermissionError,
    TaskServiceError,
    TaskScheduleError,
    TaskOwnershipConflictError,
    TaskOwnershipTransferError,
    TaskListScopeError,
    TaskStatusTransitionError,
    TaskHierarchyError,
    TaskOrderError,
    TaskBulkSelectionError,
)
from todo_api.services.users.exceptions import (
    DuplicateAccountError,
    EmailDeliveryError,
    UserServiceError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidVerificationTokenError,
    MissingEmailError,
    InvalidAccessTokenError,
    CredentialConflictError,
    InvalidCurrentPasswordError,
    PasswordUnchangedError,
    InvalidPasswordResetTokenError,
    AvatarConflictError,
    AvatarStorageError,
    AvatarTooLargeError,
    InvalidAvatarError,
    AccountDeactivatedError,
    AccountDeletionBlockedError
    )
from todo_api.services.teams.exceptions import(
    MemberAccountNotFoundError,
    TeamCreatorRemovalError,
    TeamMemberAlreadyExistsError,
    TeamNotFoundError,
    TeamPermissionError,
    TeamServiceError,
    TeamOwnerNotEligibleError,
    TeamOwnershipConflictError,
    TeamListOwnershipError
)

from todo_api.services.lists.exceptions import (
    ListArchivedError,
    ListConflictError,
    ListNotFoundError,
    ListPermissionError,
    ListServiceError,
    ListMemberNotEligibleError,
    ListOwnerRoleError,
    ListOwnerNotEligibleError
)

from todo_api.services.tasks.comments.exceptions import (
    CommentConflictError,
    CommentMentionError,
    CommentNotFoundError,
    CommentPermissionError,
    CommentServiceError,
)

from todo_api.services.tasks.attachments.exceptions import (
    AttachmentConflictError,
    AttachmentLimitError,
    AttachmentNotFoundError,
    AttachmentPermissionError,
    AttachmentServiceError,
    AttachmentStorageError,
    AttachmentTooLargeError,
    InvalidAttachmentError,
    UnsupportedAttachmentTypeError,
)

from todo_api.services.labels.exceptions import (
    LabelConflictError,
    LabelNotFoundError,
    LabelPermissionError,
    LabelScopeError,
    LabelServiceError,
)

from todo_api.services.invitations.exceptions import (
    InvalidInvitationTokenError,
    InvitationConflictError,
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationPermissionError,
    InvitationRecipientNotEligibleError,
    InvitationScopeError,
    InvitationServiceError,
)
from todo_api.routers import invitations
from todo_api.routers import audit

from todo_api.services.audit.exceptions import (
    AuditNotFoundError,
    AuditPermissionError,
    AuditServiceError,
)


@asynccontextmanager
async def lifespan(tdlapp: FastAPI):
    try:
        attachment_directory = settings.attachment_upload_dir.resolve()
        avatar_directory = settings.avatar_upload_dir.resolve()

        if attachment_directory.is_relative_to(avatar_directory):
            raise RuntimeError(
                "Attachment storage must be outside the public avatar directory"
            )

        for directory in (
            settings.avatar_upload_dir,
            settings.attachment_upload_dir,
        ):
            await to_thread(
                directory.mkdir,
                parents=True,
                exist_ok=True,
            )

        yield

    finally:
        await async_engine.dispose()


tdlapp = FastAPI(
    title="Task Management System",
    lifespan=lifespan,
)

tdlapp.mount(
    "/media/avatars",
    StaticFiles(
        directory=str(settings.avatar_upload_dir),
        check_dir=False,
    ),
    name="avatars",
)

#This is the task exception handler
@tdlapp.exception_handler(TaskNotFoundError)
async def handle_task_not_found(
    request: Request,
    exception: TaskNotFoundError,
):
    return JSONResponse(
        status_code=404,
        content={"detail": "Task not found"},
    )

#This is the registration exception handler
@tdlapp.exception_handler(DuplicateAccountError)
@tdlapp.exception_handler(EmailDeliveryError)
async def handle_registration_error(
    request: Request,
    exception: UserServiceError,
):
    status_code = (
        409 if isinstance(exception, DuplicateAccountError) else 503
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(InvalidCredentialsError)
@tdlapp.exception_handler(EmailNotVerifiedError)
@tdlapp.exception_handler(AccountDeactivatedError)
async def handle_login_error(
    request: Request,
    exception: UserServiceError,
):
    invalid_credentials = isinstance(
        exception,
        InvalidCredentialsError,
    )

    return JSONResponse(
        status_code=401 if invalid_credentials else 403,
        content={"detail": exception.message},
        headers=(
            {"WWW-Authenticate": "Bearer"}
            if invalid_credentials
            else None
        ),
    )

#this is the verification exception handler
@tdlapp.exception_handler(InvalidVerificationTokenError)
@tdlapp.exception_handler(MissingEmailError)
async def handle_verification_error(
    request: Request,
    exception: UserServiceError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

#this is the access token exception handler
@tdlapp.exception_handler(InvalidAccessTokenError)
async def handle_invalid_access_token(
    request: Request,
    exception: InvalidAccessTokenError,
):
    return JSONResponse(
        status_code=401,
        content={"detail": exception.message},
        headers={"WWW-Authenticate": "Bearer"},
    )

#This is the password change exception handler
@tdlapp.exception_handler(InvalidCurrentPasswordError)
@tdlapp.exception_handler(PasswordUnchangedError)
@tdlapp.exception_handler(CredentialConflictError)
async def handle_password_change_error(
    request: Request,
    exception: UserServiceError,
):
    status_code = (
        409 if isinstance(exception, CredentialConflictError) else 400
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": exception.message},
    )

#This is the password reset exception handler
@tdlapp.exception_handler(InvalidPasswordResetTokenError)
async def handle_invalid_password_reset_token(
    request: Request,
    exception: InvalidPasswordResetTokenError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

#These are the profile picture exception handlers
@tdlapp.exception_handler(InvalidAvatarError)
@tdlapp.exception_handler(AvatarTooLargeError)
@tdlapp.exception_handler(AvatarConflictError)
@tdlapp.exception_handler(AvatarStorageError)
async def handle_avatar_error(
    request: Request,
    exception: UserServiceError,
):
    status_codes = {
        InvalidAvatarError: 400,
        AvatarTooLargeError: 413,
        AvatarConflictError: 409,
        AvatarStorageError: 503,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

#These are the teams exception handlers
@tdlapp.exception_handler(TeamNotFoundError)
@tdlapp.exception_handler(TeamPermissionError)
@tdlapp.exception_handler(MemberAccountNotFoundError)
@tdlapp.exception_handler(TeamMemberAlreadyExistsError)
@tdlapp.exception_handler(TeamCreatorRemovalError)
@tdlapp.exception_handler(TeamListOwnershipError)
async def handle_team_error(
    request: Request,
    exception: TeamServiceError,
):
    status_codes = {
        TeamNotFoundError: 404,
        TeamPermissionError: 403,
        MemberAccountNotFoundError: 404,
        TeamMemberAlreadyExistsError: 409,
        TeamCreatorRemovalError: 409,
        TeamListOwnershipError:409,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

#These are the task permissions exception handlers
@tdlapp.exception_handler(TaskPermissionError)
@tdlapp.exception_handler(TaskAssigneeNotEligibleError)
@tdlapp.exception_handler(TaskAssignmentConflictError)
async def handle_task_operation_error(
    request: Request,
    exception: TaskServiceError,
):
    status_codes = {
        TaskPermissionError: 403,
        TaskAssigneeNotEligibleError: 400,
        TaskAssignmentConflictError: 409,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(TaskScheduleError)
async def handle_task_schedule_error(
    request: Request,
    exception: TaskScheduleError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(NotificationNotFoundError)
async def handle_notification_not_found(
    request: Request,
    exception: NotificationNotFoundError,
):
    return JSONResponse(
        status_code=404,
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(AccountDeletionBlockedError)
async def handle_account_deletion_blocked(
    request: Request,
    exception: AccountDeletionBlockedError,
):
    return JSONResponse(
        status_code=409,
        content={"detail": exception.message},
    )


@tdlapp.exception_handler(TeamOwnerNotEligibleError)
@tdlapp.exception_handler(TeamOwnershipConflictError)
@tdlapp.exception_handler(TaskOwnershipTransferError)
@tdlapp.exception_handler(TaskOwnershipConflictError)
async def handle_ownership_transfer_error(
    request: Request,
    exception: TeamServiceError | TaskServiceError,
):
    conflict = isinstance(
        exception,
        (TeamOwnershipConflictError, TaskOwnershipConflictError),
    )

    return JSONResponse(
        status_code=409 if conflict else 400,
        content={"detail": exception.message},
    )

#These are the lists exception handlers
@tdlapp.exception_handler(ListNotFoundError)
@tdlapp.exception_handler(ListPermissionError)
@tdlapp.exception_handler(ListArchivedError)
@tdlapp.exception_handler(ListConflictError)
@tdlapp.exception_handler(ListMemberNotEligibleError)
@tdlapp.exception_handler(ListOwnerRoleError)
@tdlapp.exception_handler(ListOwnerNotEligibleError)
async def handle_list_error(
    request: Request,
    exception: ListServiceError,
):
    status_codes = {
        ListNotFoundError: 404,
        ListPermissionError: 403,
        ListArchivedError: 409,
        ListConflictError: 409,
        ListMemberNotEligibleError: 400,
        ListOwnerRoleError: 409,
        ListOwnerNotEligibleError: 400
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(TaskListScopeError)
async def handle_task_list_scope_error(
    request: Request,
    exception: TaskListScopeError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(TaskStatusTransitionError)
async def handle_task_status_transition_error(
    request: Request,
    exception: TaskStatusTransitionError,
):
    return JSONResponse(
        status_code=409,
        content={"detail": exception.message},
    )

#These are the comments exception handlers
@tdlapp.exception_handler(CommentNotFoundError)
@tdlapp.exception_handler(CommentPermissionError)
@tdlapp.exception_handler(CommentConflictError)
@tdlapp.exception_handler(CommentMentionError)
async def handle_comment_error(
    request: Request,
    exception: CommentServiceError,
):
    status_codes = {
        CommentNotFoundError: 404,
        CommentPermissionError: 403,
        CommentConflictError: 409,
        CommentMentionError: 400,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

#These are the attachment exception handlers
@tdlapp.exception_handler(AttachmentNotFoundError)
@tdlapp.exception_handler(AttachmentPermissionError)
@tdlapp.exception_handler(AttachmentTooLargeError)
@tdlapp.exception_handler(InvalidAttachmentError)
@tdlapp.exception_handler(UnsupportedAttachmentTypeError)
@tdlapp.exception_handler(AttachmentConflictError)
@tdlapp.exception_handler(AttachmentLimitError)
@tdlapp.exception_handler(AttachmentStorageError)
async def handle_attachment_validation_error(
    request: Request,
    exception: AttachmentServiceError,
):
    status_codes = {
        AttachmentNotFoundError: 404,
        AttachmentPermissionError: 403,
        AttachmentTooLargeError: 413,
        InvalidAttachmentError: 400,
        UnsupportedAttachmentTypeError: 415,
        AttachmentConflictError: 409,
        AttachmentLimitError: 409,
        AttachmentStorageError: 503,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )



@tdlapp.exception_handler(TaskHierarchyError)
async def handle_task_hierarchy_error(
    request: Request,
    exception: TaskHierarchyError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

#This are the label exception handlers
@tdlapp.exception_handler(LabelNotFoundError)
@tdlapp.exception_handler(LabelPermissionError)
@tdlapp.exception_handler(LabelConflictError)
@tdlapp.exception_handler(LabelScopeError)
async def handle_label_error(
    request: Request,
    exception: LabelServiceError,
):
    status_codes = {
        LabelNotFoundError: 404,
        LabelPermissionError: 403,
        LabelConflictError: 409,
        LabelScopeError: 400,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(TaskOrderError)
async def handle_task_order_error(
    request: Request,
    exception: TaskOrderError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

@tdlapp.exception_handler(TaskBulkSelectionError)
async def handle_task_bulk_selection_error(
    request: Request,
    exception: TaskBulkSelectionError,
):
    return JSONResponse(
        status_code=400,
        content={"detail": exception.message},
    )

#These are the invitaion exception handlers
@tdlapp.exception_handler(InvitationNotFoundError)
@tdlapp.exception_handler(InvitationPermissionError)
@tdlapp.exception_handler(InvitationConflictError)
@tdlapp.exception_handler(InvitationExpiredError)
@tdlapp.exception_handler(InvalidInvitationTokenError)
@tdlapp.exception_handler(InvitationRecipientNotEligibleError)
@tdlapp.exception_handler(InvitationScopeError)
async def handle_invitation_error(
    request: Request,
    exception: InvitationServiceError,
):
    status_codes = {
        InvitationNotFoundError: 404,
        InvitationPermissionError: 403,
        InvitationConflictError: 409,
        InvitationExpiredError: 410,
        InvalidInvitationTokenError: 400,
        InvitationRecipientNotEligibleError: 400,
        InvitationScopeError: 400,
    }

    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )


#These are the audit exception handlers
@tdlapp.exception_handler(AuditPermissionError)
@tdlapp.exception_handler(AuditNotFoundError)
async def handle_audit_error(
    request: Request,
    exception: AuditServiceError,
):
    return JSONResponse(
        status_code=(
            403
            if isinstance(exception, AuditPermissionError)
            else 404
        ),
        content={"detail": exception.message},
    )




@tdlapp.exception_handler(TrashNotFoundError)
@tdlapp.exception_handler(TrashPermissionError)
@tdlapp.exception_handler(TrashConflictError)
@tdlapp.exception_handler(TrashRetentionExpiredError)
async def handle_trash_error(
    request: Request,
    exception: TrashServiceError,
):
    status_codes = {
        TrashNotFoundError: 404,
        TrashPermissionError: 403,
        TrashConflictError: 409,
        TrashRetentionExpiredError: 410,
    }
    return JSONResponse(
        status_code=status_codes[type(exception)],
        content={"detail": exception.message},
    )


tdlapp.include_router(notifications.router)
tdlapp.include_router(users.router)
tdlapp.include_router(tasks.router)
tdlapp.include_router(teams.router)
tdlapp.include_router(lists.router)
tdlapp.include_router(labels.router)
tdlapp.include_router(invitations.router)
tdlapp.include_router(audit.router)
tdlapp.include_router(trash.router)


@tdlapp.get("/")
async def root():
    return {"message":"To Do List Management System is Running"}
