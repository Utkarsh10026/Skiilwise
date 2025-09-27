from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_async_session
from app.models.question import Question
from app.models.user import User
from app.services.ai_service import generate_questions_from_topic
from app.schemas.question import QuestionGenerationInput, QuestionOut
from typing import List
from sqlalchemy.future import select

router = APIRouter()

# Dummy current user
def get_dummy_user():
    return User(id=2, username="utkarsh")

@router.post("/generate", response_model=List[QuestionOut])
async def generate_and_save_questions(
    payload: QuestionGenerationInput,  # Use schema instead of individual parameters
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_dummy_user)
):
    # Extract values from the schema
    questions_data = await generate_questions_from_topic(
        topic=payload.topic,
        difficulty=payload.difficulty, 
        company=payload.company
    )

    saved_questions = []
    
    for q in questions_data:
        # Handle tags conversion if needed
        if isinstance(q.get("tags"), list):
            q["tags"] = ", ".join(q["tags"])
            
        question = Question(
            title=q["title"],
            body=q["body"],
            difficulty=q["difficulty"],
            tags=q["tags"],
            company=q["company"],
            user_id=current_user.id
        )
        db.add(question)
        saved_questions.append(question)
    
    await db.commit()
    
    # Refresh all questions to get their IDs
    for question in saved_questions:
        await db.refresh(question)
    
    return saved_questions