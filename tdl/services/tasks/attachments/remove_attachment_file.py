from .attachment_path import attachment_path


def remove_attachment_file(storage_key: str) -> None:
    attachment_path(storage_key).unlink(missing_ok=True)