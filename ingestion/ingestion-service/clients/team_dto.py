from pydantic import BaseModel


class TeamDto(BaseModel):
    id: int
    full_name: str
    abbreviation: str
    nickname: str
    city: str
    state: str | None = None
    year_founded: int | None = None