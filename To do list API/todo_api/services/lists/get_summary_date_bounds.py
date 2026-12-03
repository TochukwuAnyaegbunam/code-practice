from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


def get_summary_date_bounds(
    date_from: date,
    date_to: date,
    timezone_name: str,
) -> tuple[datetime, datetime]:
    user_timezone = ZoneInfo(timezone_name)

    start = datetime.combine(
        date_from,
        time.min,
        tzinfo=user_timezone,
    )

    end = datetime.combine(
        date_to + timedelta(days=1),
        time.min,
        tzinfo=user_timezone,
    )

    return (
        start.astimezone(timezone.utc),
        end.astimezone(timezone.utc),
    )