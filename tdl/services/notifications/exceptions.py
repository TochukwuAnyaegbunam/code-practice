class NotificationNotFoundError(Exception):
    def __init__(self) -> None:
        self.message = "Notification not found"
        super().__init__(self.message)
