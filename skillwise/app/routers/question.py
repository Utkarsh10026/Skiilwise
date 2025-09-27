from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.schemas.user import UserOut
from app.schemas.question import (
    QuestionCreate,
    QuestionOut,
    QuestionGenerationInput,
    AnswerFeedbackRequest,
    AnswerFeedbackResponse,
)
from app.models.question import Question
from app.models.user import User
from app.core.deps import get_db, get_current_user
from app.services.ai_service import generate_questions_from_topic, get_feedback_on_answer

router = APIRouter()



# -------------------------------
# POST: Create a question manually
# -------------------------------
@router.post("/", response_model=QuestionOut)
async def create_question(
    q: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_q = Question(**q.dict(), user_id=current_user.id)
    db.add(new_q)
    await db.commit()
    await db.refresh(new_q)
    return new_q


# -------------------------------
# GET: All questions
# -------------------------------
@router.get("/", response_model=List[QuestionOut])
async def get_questions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Question))
    return result.scalars().all()


# -------------------------------
# GET: Question by ID
# -------------------------------
@router.get("/ques_id/{question_id}", response_model=QuestionOut)
async def get_question_by_id(
    question_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalars().first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question



# -------------------------------
# GET: Questions by user_id
# -------------------------------
@router.get("/user/{user_id}", response_model=List[QuestionOut])
async def get_questions_by_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Question).filter(Question.user_id == user_id))
    questions = result.scalars().all()
    if not questions:
        raise HTTPException(status_code=404, detail="No questions found for this user")
    return questions


# -------------------------------
# GET: Questions by username
# -------------------------------
@router.get("/by-username", response_model=List[QuestionOut])
async def get_questions_by_username(
    username: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).filter(User.username == username))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await db.execute(select(Question).filter(Question.user_id == user.id))
    return result.scalars().all()


# -------------------------------
# PUT: Update a question
# -------------------------------
@router.put("/{question_id}", response_model=QuestionOut)
async def update_question(
    question_id: int,
    q: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalars().first()

    if not question or question.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to edit this question")

    for key, value in q.dict().items():
        setattr(question, key, value)

    await db.commit()
    await db.refresh(question)
    return question


# -------------------------------
# DELETE: Delete a question
# -------------------------------
@router.delete("/{question_id}")
async def delete_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalars().first()

    if not question or question.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to delete this question")

    await db.delete(question)
    await db.commit()
    return {"detail": "Deleted successfully"}


# -------------------------------
# POST: Generate AI Questions
# -------------------------------
@router.post("/generate", response_model=List[QuestionOut])
async def generate_questions(
    payload: QuestionGenerationInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        questions = await generate_questions_from_topic(
            topic=payload.topic,
            difficulty=payload.difficulty,
            company=payload.company
        )

        if not isinstance(questions, list) or not all(isinstance(q, dict) for q in questions):
            raise ValueError("Invalid response from LLM")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {e}")

    saved_questions = []
    required_keys = {"title", "body", "difficulty", "tags", "company"}

    for q in questions:
        try:
            if isinstance(q.get("tags"), list):
                q["tags"] = ", ".join(q["tags"])

            sanitized_q = {k: v for k, v in q.items() if k in required_keys}
            new_q = Question(**sanitized_q, user_id=current_user.id)
            db.add(new_q)
            saved_questions.append(new_q)
        except Exception as e:
            print("❌ Error during save:", e)

    try:
        await db.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Commit failed: {e}")

    for q in saved_questions:
        try:
            await db.refresh(q)
        except Exception as e:
            print("⚠️ Refresh failed:", e)

    return saved_questions


# -------------------------------
# POST: Get AI Feedback on Answer
# -------------------------------
@router.post("/feedback/{question_id}/", response_model=AnswerFeedbackResponse)
async def get_answer_feedback(
    question_id: int,
    payload: AnswerFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    # current_user: User = Depends(get_current_user)  # Optional: enable for auth
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalars().first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    try:
        feedback = await get_feedback_on_answer(question.body, payload.answer)

        def to_text(val):
            if isinstance(val, list):
                return "\n".join(f"- {item}" for item in val)
            return val or ""

        return {
            "strengths": to_text(feedback.get("strengths")),
            "weaknesses": to_text(feedback.get("weaknesses")),
            "suggestions": to_text(feedback.get("suggestions")),
            "better_answer": feedback.get("better_answer") or ""
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Feedback Error: {str(e)}")
