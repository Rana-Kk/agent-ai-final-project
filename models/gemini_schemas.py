
"""
Response schemas for Gemini structured output.

Gemini is forced to return JSON in exactly this shape, so field names
and allowed status values no longer depend on the model following the
prompt. Only simple types are used (strings, numbers, lists, enums,
optional values), because that is what the schema feature supports.
"""

from typing import List, Optional

from pydantic import BaseModel

from models.schemas import ChecklistStatus


class EvidenceSchema(BaseModel):
    file_path: str
    line_start: int
    line_end: int
    explanation: str


class ChecklistItemSchema(BaseModel):
    item_id: str
    item: str
    status: ChecklistStatus
    explanation: str
    evidence: List[EvidenceSchema]


class ChecklistResponseSchema(BaseModel):
    requirements_results: List[ChecklistItemSchema]
    criteria_results: List[ChecklistItemSchema]


class RequirementAnalysisSchema(BaseModel):
    requirement: str
    status: str
    evidence: str


class IssueSchema(BaseModel):
    description: str
    file: Optional[str] = None
    line: Optional[int] = None
    severity: str


class ReviewResponseSchema(BaseModel):
    overall_assessment: str
    requirements_analysis: List[RequirementAnalysisSchema]
    code_quality_analysis: str
    potential_issues: List[IssueSchema]
    strengths: List[str]
    weaknesses: List[str]
    improvement_suggestions: List[str]
