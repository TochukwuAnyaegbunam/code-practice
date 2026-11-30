def build_event_key(
    task_id: int,
    event_type: str,
    event_id: str,
    recipient_id: int,
) -> str:
    return (
        f"task:{task_id}"
        f":event:{event_type}"
        f":id:{event_id}"
        f":user:{recipient_id}"
    )