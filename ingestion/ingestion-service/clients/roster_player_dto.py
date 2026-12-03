from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RosterPlayerDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    team_id: int = Field(alias="TeamID")
    season: str = Field(alias="SEASON")
    league_id: str = Field(alias="LeagueID")
    player: str = Field(alias="PLAYER")
    player_slug: str | None = Field(default=None, alias="PLAYER_SLUG")
    number: str | None = Field(default=None, alias="NUM")
    position: str | None = Field(default=None, alias="POSITION")
    height: str | None = Field(default=None, alias="HEIGHT")
    weight: str | None = Field(default=None, alias="WEIGHT")
    birth_date: date | None = Field(default=None, alias="BIRTH_DATE")
    age: float | None = Field(default=None, alias="AGE")
    experience: str | None = Field(default=None, alias="EXP")
    school: str | None = Field(default=None, alias="SCHOOL")
    player_id: int = Field(alias="PLAYER_ID")

    @field_validator("birth_date", mode="before")
    @classmethod
    def parse_birth_date(cls, value: object) -> date | None:
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if not isinstance(value, str):
            raise ValueError(f"Unsupported birth-date value: {value!r}")
        value = value.strip()
        try:
            return date.fromisoformat(value)
        except ValueError:
            return datetime.strptime(value, "%b %d, %Y").date()