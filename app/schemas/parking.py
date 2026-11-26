from datetime import datetime

from pydantic import AwareDatetime, ConfigDict, Field, model_validator

from app.schemas.common import APIModel


class ParkingReservationCreate(APIModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_id: str
    hub_id: str
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, strict=True)

    @model_validator(mode="after")
    def validate_interval(self):
        if self.duration_minutes is not None:
            if self.starts_at is not None or self.ends_at is not None:
                raise ValueError("Send a duration or a start and end time.")
        elif self.starts_at is None or self.ends_at is None:
            raise ValueError("Choose a start and end time or send a duration.")
        return self


class ParkingReservationOut(APIModel):
    reservation_id: str
    session_id: str | None = None
    vehicle_id: str
    hub_id: str
    parking_space_id: str
    starts_at: datetime
    ends_at: datetime
    status: str
