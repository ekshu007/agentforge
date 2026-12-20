from typing import TypedDict, NotRequired
from pydantic import BaseModel, Field


class FileSpec(BaseModel):
    path: str = Field(description="Relative file path, e.g. main.py")
    purpose: str = Field(description="One line: what this file does")


class Plan(BaseModel):
    files: list[FileSpec] = Field(description="Files to create, in order")


class AgentState(TypedDict):
    spec: str                          # required: the task
    iteration: int                     # retry counter
    plan: NotRequired[Plan]            # set by Planner
    files: NotRequired[list[str]]      # set by Coder
    test_results: NotRequired[str]     # Day 2: Tester
    review_notes: NotRequired[str]     # Day 2: Reviewer