from sqlmodel import Field

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin


class DeveloperToken(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    name: str = Field(nullable=False, max_length=100)
    hashed_token: str = Field(nullable=False, max_length=64, unique=True)
