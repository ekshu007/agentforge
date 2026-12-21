from typing import TypedDict, NotRequired
from pydantic import BaseModel, Field


class FileSpec(BaseModel):
    path: str = Field(description="Relative file path, e.g. main.py")
    purpose: str = Field(description="One line: what this file does")


class Plan(BaseModel):
    files: list[FileSpec] = Field(description="Files to create, in order")


class AgentState(TypedDict):
    spec: str
    iteration: int
    plan: NotRequired[Plan]
    files: NotRequired[list[str]]
    test_results: NotRequired[str]
    tests_passed: NotRequired[bool]
    review_notes: NotRequired[str]
    review_approved: NotRequired[bool]
    human_approved: NotRequired[bool]
