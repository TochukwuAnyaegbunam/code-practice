from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


def get_due_date_bounds(
    due_date: date,
    timezone_name: str,
) -> tuple[datetime, datetime]:
    user_timezone = ZoneInfo(timezone_name)
    next_date = due_date + timedelta(days=1)

    start = datetime.combine(
        due_date,
        time.min,
        tzinfo=user_timezone,
    )

    end = datetime.combine(
        next_date,
        time.min,
        tzinfo=user_timezone,
    )

    return (
        start.astimezone(timezone.utc),
        end.astimezone(timezone.utc),
    )