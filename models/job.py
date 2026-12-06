from datetime import datetime, timezone
from typing import Optional, List, Any

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


class Job(BaseModel):

    model_config = ConfigDict(extra="allow")

    # ==========================================
    # COMMON FIELDS
    # ==========================================

    job_id: str
    source: str
    source_job_id: str

    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None

    detected_language: Optional[str] = None
    date_posted: Optional[str] = None
    url: Optional[str] = None

    # ==========================================
    # REMOTE WORK
    # ==========================================

    remote: Optional[bool] = None

    # ==========================================
    # ARBEITNOW FIELDS
    # ==========================================

    tags: List[Any] = Field(default_factory=list)
    job_types: List[Any] = Field(default_factory=list)

    # ==========================================
    # BUNDESAGENTUR FIELDS
    # ==========================================

    occupation: Optional[str] = None

    countries: List[str] = Field(default_factory=list)
    locations: List[dict] = Field(default_factory=list)

    description_raw: Optional[str] = None
    description_clean: Optional[str] = None

    publication_date: Optional[str] = None
    last_modified: Optional[str] = None

    home_office_possible: Optional[bool] = None
    home_office_type: Optional[str] = None

    contract_duration: Optional[str] = None
    salary_information: Optional[str] = None

    work_schedules: List[str] = Field(default_factory=list)
    occupations: List[Any] = Field(default_factory=list)
    employment_category: Optional[Any] = None

    # ==========================================
    # DATE NORMALIZATION
    # ==========================================

    @classmethod
    def normalize_date(cls, value):

        if value is None:
            return None

        # Convert Unix timestamps to UTC dates
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(
                value,
                timezone.utc
            ).date().isoformat()

        # Convert datetime objects to ISO dates
        if isinstance(value, datetime):
            return value.date().isoformat()

        # Keep existing date strings
        return str(value)

    @field_validator(
        "date_posted",
        "publication_date",
        "last_modified",
        mode="before"
    )
    @classmethod
    def validate_dates(cls, value):

        return cls.normalize_date(value)