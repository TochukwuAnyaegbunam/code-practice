from typing import Literal

from .invitation_email_request import InvitationEmailRequest


class ListInvitationCreate(InvitationEmailRequest):
    list_role: Literal["editor", "viewer"] = "viewer"