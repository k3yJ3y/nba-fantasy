from datetime import datetime


class SeasonCalendar:
    @staticmethod
    def current_season(now: datetime | None = None) -> str:
        now = now or datetime.now().astimezone()
        start_year = now.year if now.month >= 7 else now.year - 1
        return SeasonCalendar.format_season(start_year)

    @staticmethod
    def format_season(start_year: int) -> str:
        return f"{start_year}-{(start_year + 1) % 100:02d}"

    @classmethod
    def recent_seasons(cls, count: int, now: datetime | None = None) -> list[str]:
        if count < 1:
            raise ValueError("Season count must be at least one")
        current_start_year = int(cls.current_season(now)[:4])
        return [
            cls.format_season(current_start_year - offset)
            for offset in reversed(range(count))
        ]
