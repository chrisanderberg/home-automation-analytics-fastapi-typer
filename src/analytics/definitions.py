from pydantic import BaseModel, ConfigDict, Field

DEFINITION_TABLES = ('controls', 'models', 'conditions', 'variants')


class Definition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]*$')
    name: str | None = None
    description: str | None = None


