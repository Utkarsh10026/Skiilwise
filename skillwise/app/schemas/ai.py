from pydantic import BaseModel
from typing import List

class QuestionGenRequest(BaseModel):
    topic: str
    difficulty: str
    company: str

class QuestionGenOutput(BaseModel):
    title: str
    body: str
    difficulty: str
    tags: str
    company: str
