from pydantic import BaseModel, Field
from typing import Optional


class ProfileInput(BaseModel):
    username: Optional[str] = ""
    account_age_days: Optional[float] = 0
    followers: Optional[float] = 0
    following: Optional[float] = 0
    posts: Optional[float] = 0
    verified: Optional[bool] = False
    bio_present: Optional[bool] = False
    profile_completeness: Optional[float] = None
    profile_url: Optional[str] = ""


class AnalyzeRequest(BaseModel):
    profile: ProfileInput
    message: str = Field(..., min_length=0)
    url: str = Field(..., min_length=0)


class MessageOnlyRequest(BaseModel):
    message: str


class URLOnlyRequest(BaseModel):
    url: str


class ProfileOnlyRequest(BaseModel):
    profile: ProfileInput
