from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel


class ViolationCategory(str, Enum):
    MISLEAD = "MISLEAD"
    PRESSURE = "PRESSURE"
    UNSUITABLE = "UNSUITABLE"
    PRIVACY = "PRIVACY"
    FALSE_AUTH = "FALSE_AUTH"
    GIFT_BRIBE = "GIFT_BRIBE"
    UNAUTH_PROD = "UNAUTH_PROD"


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Violation(BaseModel):
    category: ViolationCategory
    severity: Severity
    quote: str
    reason: str


class ComplianceResult(BaseModel):
    violations: list[Violation] = []
    clean: bool = True


# --- WebSocket message types ---

Mode = Literal["stt", "speech"]


class StatusMessage(BaseModel):
    type: Literal["status"] = "status"
    state: Literal["listening", "processing", "idle"]
    mode: Mode


class TranscriptDelta(BaseModel):
    type: Literal["transcript_delta"] = "transcript_delta"
    text: str
    mode: Mode


class TranscriptCompleted(BaseModel):
    type: Literal["transcript_completed"] = "transcript_completed"
    text: str
    mode: Mode


class ComplianceAlert(BaseModel):
    type: Literal["compliance_alert"] = "compliance_alert"
    mode: Mode
    transcript: str
    violations: list[Violation]


class ComplianceClear(BaseModel):
    type: Literal["compliance_clear"] = "compliance_clear"
    transcript: str
    mode: Mode


class KeywordHint(BaseModel):
    type: Literal["keyword_hint"] = "keyword_hint"
    mode: Mode
    transcript: str
    keywords: list[str]


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    code: str
    message: str
