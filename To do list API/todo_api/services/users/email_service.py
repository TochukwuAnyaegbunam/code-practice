import smtplib
import ssl
from email.message import EmailMessage
from todo_api.config import settings
from asyncio import to_thread

def _send_message(message: EmailMessage) -> None:
    with smtplib.SMTP_SSL(
        settings.smtp_host,
        settings.smtp_port,
        timeout=30,
        context=ssl.create_default_context(),
    ) as server:
        server.ehlo()
        server.user = settings.smtp_username
        server.password = settings.smtp_password

        server.auth(
            "LOGIN",
            server.auth_login,
            initial_response_ok=False,
        )

        server.send_message(message)

async def send_verification_email(email:str,verification_link:str)->None:
    message=EmailMessage()
    message["subject"]="You need to veirfy your email to continue"
    message["From"]=settings.smtp_username
    message["To"]=email

    message.set_content(
        "Click the link below to verify your email to continue:\n"
        f"{verification_link}\n\n"
        "If you did not create an account, you can ignore this email."
    )

    await to_thread(_send_message,message)


async def send_password_reset_email(email: str, reset_link: str) -> None:
    message = EmailMessage()
    message["Subject"] = "Reset your password"
    message["From"] = settings.smtp_username
    message["To"] = email

    message.set_content(
        "A password reset was requested for your account.\n\n"
        f"Reset your password here:\n{reset_link}\n\n"
        "This link expires in 30 minutes.\n"
        "If you didn't request this, you can ignore this email."
    )

    await to_thread(_send_message,message)

async def send_notification_email(
    email: str,
    title: str,
    body: str,
) -> None:
    message = EmailMessage()
    message["Subject"] = title
    message["From"] = settings.smtp_username
    message["To"] = email
    message.set_content(body)

    await to_thread(_send_message, message)