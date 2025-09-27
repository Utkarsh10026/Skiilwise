from typing import Optional,List,Union
from pydantic import BaseModel
 

class AnswerFeedbackRequest(BaseModel):
    answer: str

class AnswerFeedbackResponse(BaseModel):
    strengths: Union[str, List[str]]
    weaknesses: Union[str, List[str]]
    suggestions: Union[str, List[str]]
    better_answer: str


class QuestionGenerationInput(BaseModel):
    topic: str
    difficulty: str
    company: str

class QuestionBase(BaseModel):
    title: str
    body: str
    difficulty: str
    tags: Optional[str] = None
    company: Optional[str] = None

class QuestionCreate(QuestionBase):
    pass

class QuestionOut(QuestionBase):
    id: int
    user_id: int

    class Config:
        orm_mode = True
