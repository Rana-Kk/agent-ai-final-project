
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class ChecklistStatus(str, Enum):
    MET = "Met"
    PARTIALLY_MET = "Partially Met"
    NOT_MET = "Not Met"
    UNCLEAR = "Unclear"


@dataclass
class CodeEvidence:
    """
    Represents code evidence supporting a checklist result.
    """

    file_path: str
    line_start: int
    line_end: int
    explanation: str



@dataclass
class ChecklistItemResult:
    """
    Represents the result of checking one requirement
    or evaluation criterion.
    """
    item_id: str
    category: Literal["requirement", "evaluation_criterion"]
    item: str
    status: ChecklistStatus
    explanation: str
    evidence: list[CodeEvidence] = field(default_factory=list)





@dataclass
class AssignmentRequirement:
    """
    Represents a mandatory feature or functionality
    required by the assignment.
    """

    requirement_id: str
    description: str


@dataclass
class EvaluationCriterion:
    """
    Represents a criterion used by the instructor
    to evaluate code quality or project implementation.
    """

    criterion_id: str
    description: str
    weight: float = 1.0



@dataclass
class EvaluationChecklist:
    """
    Stores assignment requirements and evaluation criteria
    separately for a repository review.
    """

    requirements: list[AssignmentRequirement] = field(default_factory=list)
    evaluation_criteria: list[EvaluationCriterion] = field(default_factory=list)
