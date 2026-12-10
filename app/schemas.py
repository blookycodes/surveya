from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

RoleType = Literal["clerk", "officer", "citizen", "admin"]
RecordStatus = Literal[
    "captured", "extracted", "validated", "needs_review", "approved", "rejected", "resurvey"
]
FieldName = Literal["owner", "survey_no", "area", "encumbrance"]
CheckType = Literal["area", "boundary", "ownership_chain", "overlap", "alteration"]
CheckResult = Literal["pass", "warn", "flag"]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: RoleType
    full_name: str | None = None


class OwnershipTransfer(BaseModel):
    date: str
    seller: str
    buyer: str
    deceased: bool = False
    mutation_pending: bool = False


class ExtractedFieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: FieldName
    value: str
    confidence: float


class ValidationCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: CheckType
    result: CheckResult
    detail: str


class LandRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    village: str
    district: str
    language: str
    scan_path: str | None = None
    confidence: float
    parcel_id: int | None = None
    status: RecordStatus
    ownership_history: list[dict] = Field(default_factory=list)
    review_comment: str | None = None
    created_at: datetime
    fields: list[ExtractedFieldOut] = Field(default_factory=list)
    checks: list[ValidationCheckOut] = Field(default_factory=list)


class PaginatedRecords(BaseModel):
    items: list[LandRecordOut]
    total: int
    page: int
    size: int


class ReviewQueueItem(BaseModel):
    id: int
    village: str
    district: str
    status: RecordStatus
    confidence: float
    risk_score: float
    flagged_types: list[str]
    fields: list[ExtractedFieldOut]
    checks: list[ValidationCheckOut]


class PaginatedReviewQueue(BaseModel):
    items: list[ReviewQueueItem]
    total: int
    page: int
    size: int


class ReviewDecisionIn(BaseModel):
    decision: Literal["approve", "resurvey", "reject"]
    comment: str | None = None

    @model_validator(mode="after")
    def require_comment_on_reject(self) -> "ReviewDecisionIn":
        if self.decision == "reject" and not (self.comment and self.comment.strip()):
            raise ValueError("Comment is required when rejecting a record")
        return self


class AuditEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    record_id: int | None = None
    actor: str
    action: str
    payload: dict
    timestamp: str
    prev_hash: str
    hash: str


class PaginatedAudit(BaseModel):
    items: list[AuditEntryOut]
    total: int
    page: int
    size: int


class AuditVerifyOut(BaseModel):
    valid: bool
    total_entries: int
    first_broken_id: int | None = None
    reason: str | None = None


class PortalSearchItem(BaseModel):
    survey_no: str
    village: str
    district: str
    status: RecordStatus
    owner: str
    area: str
    mutation_timeline: list[dict] = Field(default_factory=list)


class PaginatedPortalSearch(BaseModel):
    items: list[PortalSearchItem]
    total: int
    page: int
    size: int
