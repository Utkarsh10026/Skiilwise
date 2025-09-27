from sqlalchemy import Column, Integer, String, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.db.database import Base
 
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    body = Column(Text)
    difficulty = Column(String)  # Easy, Medium, Hard
    tags = Column(String)        # e.g. "array, dp, graph"
    company = Column(String)     # e.g. Amazon, Google

    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User")
    
