from re import fullmatch

import jwt

from todo_api.config import settings
from todo_api.services.invitations.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
)


def decode_invitation_token(token: str) -> tuple[str, int]:
    try:
        payload = jwt.decode(
            token,
            settings.key,
            algorithms=["HS256"],
            audience="invitation",
            options={
                "require": [
                    "sub",
                    "aud",
                    "purpose",
                    "invitation_version",
                    "exp",
                ],
                "strict_aud": True,
            },
        )

    except jwt.ExpiredSignatureError as error:
        raise InvitationExpiredError() from error

    except (jwt.InvalidTokenError, TypeError, ValueError) as error:
        raise InvalidInvitationTokenError() from error

    invitation_id = payload.get("sub")
    version = payload.get("invitation_version")

    if payload.get("purpose") != "invitation":
        raise InvalidInvitationTokenError()

    if (
        not isinstance(invitation_id, str)
        or fullmatch(r"[0-9a-f]{32}", invitation_id) is None
    ):
        raise InvalidInvitationTokenError()

    if type(version) is not int or version < 0:
        raise InvalidInvitationTokenError()

    return invitation_id, version