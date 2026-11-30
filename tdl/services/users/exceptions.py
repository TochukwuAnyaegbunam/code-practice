class UserServiceError(Exception):
    default_message = "User operation failed"

    def __init__(self, message: str | None = None) -> None:
        self.message = (
            message if message is not None else self.default_message
        )
        super().__init__(self.message)

class DuplicateAccountError(UserServiceError):
    default_message = "Username or email already exists"

class InvalidCredentialsError(UserServiceError):
    default_message = "Invalid username or password"

class InvalidAccessTokenError(UserServiceError):
    default_message = "Invalid, missing, or expired token"

class EmailNotVerifiedError(UserServiceError):
    default_message = "Verify your email before continuing"

class EmailDeliveryError(UserServiceError):
    default_message = "The verification email could not be sent"

class InvalidVerificationTokenError(UserServiceError):
    default_message = "This verification link is invalid or has expired"

class MissingEmailError(UserServiceError):
    default_message = "This account needs an email address"

class InvalidCurrentPasswordError(UserServiceError):
    default_message = "Current password is incorrect"

class PasswordUnchangedError(UserServiceError):
    default_message = "Please choose a different password"

class CredentialConflictError(UserServiceError):
    default_message = "Account credentials changed. Please log in again."

class InvalidPasswordResetTokenError(UserServiceError):
    default_message = (
        "This reset link is invalid, expired, or already used"
    )

class InvalidAvatarError(UserServiceError):
    default_message = "Upload a valid, non-animated JPEG, PNG, or WebP image"

class AvatarTooLargeError(UserServiceError):
    default_message = "Avatar must not exceed 5 MB"

class AvatarConflictError(UserServiceError):
    default_message = "Your avatar changed during this request. Please retry."

class AvatarStorageError(UserServiceError):
    default_message = "The avatar could not be saved"

class AccountDeactivatedError(UserServiceError):
    default_message = "Your account is deactivated"

class AccountDeletionBlockedError(UserServiceError):
    default_message = (
        "Transfer team ownership and resolve shared task "
        "references before deleting your account"
    )