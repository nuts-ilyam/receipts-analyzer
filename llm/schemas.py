from openai.types.shared_params import ResponseFormatJSONSchema
from openai.types.shared_params.response_format_json_schema import JSONSchema
from pydantic import BaseModel, ConfigDict, Field


class CandidateMatch(BaseModel):
    # extra="forbid" adds "additionalProperties": False to JSON-schema,
    # this is mandatory for strict=True в OpenAI / OpenRouter
    model_config = ConfigDict(extra="forbid")

    product_id: int | None = Field(
        gt=0,
        description="A positive product ID from the suggested list of candidates, or null if no duplicate"
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Degree of confidence in a match: probability from 0.0 to 1.0",
    )


response_format = ResponseFormatJSONSchema(
    type="json_schema",
    json_schema=JSONSchema(
        name="duplicate_match",
        strict=True,
        schema=CandidateMatch.model_json_schema(),
    ),
)
