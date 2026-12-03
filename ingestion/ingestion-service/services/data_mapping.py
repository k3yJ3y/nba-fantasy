from datetime import date, datetime, timezone


def as_date(value: str | date | datetime) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def as_datetime(value: str | datetime | None) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)
    return result.astimezone(timezone.utc)


def minutes_as_float(value: float | int | str | None) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, str) and ":" in value:
        minutes, seconds = value.split(":", maxsplit=1)
        return round(int(minutes) + int(seconds) / 60, 2)
    return round(float(value), 2)


def season_years(season_id: str) -> tuple[int, int]:
    try:
        start_year = int(season_id[:4])
        end_part = int(season_id[-2:])
    except ValueError as exc:
        raise ValueError(f"Invalid NBA season format: {season_id!r}") from exc
    expected_end = (start_year + 1) % 100
    if len(season_id) != 7 or season_id[4] != "-" or end_part != expected_end:
        raise ValueError(f"Invalid NBA season format: {season_id!r}")
    return start_year, start_year + 1
