from __future__ import annotations
from typing import Any, Optional, List, Dict
from enum import Enum
from pydantic import BaseModel, Field


class FeatureType(str, Enum):
    STANDARD = "STANDARD"
    MULTIVARIATE = "MULTIVARIATE"
    CONFIG = "CONFIG"


class MultivariateOption(BaseModel):
    id: Optional[int] = None
    value: Any
    string_value: Optional[str] = None
    integer_value: Optional[int] = None
    boolean_value: Optional[bool] = None
    percentage_allocation: float = 0.0


class FeatureFlag(BaseModel):
    id: Optional[int] = None
    name: str
    type: FeatureType = FeatureType.STANDARD
    description: Optional[str] = ""
    enabled: bool = False
    value: Optional[Any] = None
    multivariate_options: List[MultivariateOption] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    created_date: Optional[str] = None
    segment_overrides_count: int = 0


class Environment(BaseModel):
    id: Optional[int] = None
    name: str
    key: str
    server_side_key: Optional[str] = None
    project_id: Optional[int] = None


class Project(BaseModel):
    id: int
    name: str
    environments: List[Environment] = Field(default_factory=list)


class IssueSeverity(str, Enum):
    ERROR = "ERROR"      # Ghost flag (code expects flag, but Flagsmith doesn't have it)
    WARNING = "WARNING"  # Dead flag (enabled 100% everywhere, ready to clean up)
    INFO = "INFO"        # Untyped flag or single-environment only


class AuditIssue(BaseModel):
    severity: IssueSeverity
    flag_key: str
    file_path: str
    line_number: int
    message: str
    suggestion: str
