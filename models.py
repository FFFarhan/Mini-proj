from sqlalchemy import Column, String, Boolean, DateTime, Integer, Text, ForeignKey  
from sqlalchemy.ext.declarative import declarative_base  
from sqlalchemy.orm import relationship  
from sqlalchemy.sql import func  
  
Base = declarative_base()  
  
class User(Base):  
    __tablename__ = "users"  
      
    id = Column(String, primary_key=True)  
    email = Column(String, unique=True, nullable=False)  
    display_name = Column(String, nullable=False)  
    hashed_password = Column(String, nullable=False)  
    created_at = Column(DateTime, default=func.now())  
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())  
      
    study_sets = relationship("StudySet", back_populates="user")  
  
class StudySet(Base):  
    __tablename__ = "study_sets"  
      
    id = Column(String, primary_key=True)  
    user_id = Column(String, ForeignKey("users.id"), nullable=False)  
    title = Column(String, nullable=False)  
    description = Column(Text)  
    is_public = Column(Boolean, default=False)  
    created_at = Column(DateTime, default=func.now())  
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())  
      
    user = relationship("User", back_populates="study_sets")  
    flashcards = relationship("Flashcard", back_populates="study_set")  
  
class Flashcard(Base):  
    __tablename__ = "flashcards"  
      
    id = Column(String, primary_key=True)  
    study_set_id = Column(String, ForeignKey("study_sets.id"), nullable=False)  
    front_text = Column(Text, nullable=False)  
    back_text = Column(Text, nullable=False)  
    created_at = Column(DateTime, default=func.now())  
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())  
      
    study_set = relationship("StudySet", back_populates="flashcards")  
  
class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_url = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    content = Column(Text, nullable=True)  # NEW: store actual file content