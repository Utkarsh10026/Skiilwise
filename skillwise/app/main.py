from fastapi import FastAPI,Depends
from app.routers import auth
from app.db.database import create_db_and_tables

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    await create_db_and_tables()

app.include_router(auth.router, prefix="/auth", tags=["Auth"])

@app.get("/")
async def root():
    return {"message": "Welcome to SkillWise"}

from app.core.deps import get_current_user
from app.models.user import User

@app.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "username": current_user.username}

from app.routers import question
app.include_router(question.router, prefix="/questions", tags=["Questions"])

from app.routers import ai
app.include_router(ai.router, prefix="/questions", tags=["AI Generator"])



