from datetime import datetime
from zoneinfo import ZoneInfo


def format_export_timestamp(
    timestamp: int | None,
    export_timezone: ZoneInfo,
) -> str:
    if timestamp is None:
        return ""

    return datetime.fromtimestamp(
        timestamp,
        tz=export_timezone,
    ).isoformat(timespec="seconds")