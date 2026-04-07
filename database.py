from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./hostel_food.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String) # "admin" or "manager"
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=True)
    
    institution = relationship("Institution", back_populates="users")

class Institution(Base):
    __tablename__ = "institutions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    is_approved = Column(Boolean, default=False)
    
    users = relationship("User", back_populates="institution")
    hostels = relationship("Hostel", back_populates="institution")

class Hostel(Base):
    __tablename__ = "hostels"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"))
    hostel_id_str = Column(String, unique=True) # e.g., "H1", "H2"
    
    institution = relationship("Institution", back_populates="hostels")
    meal_logs = relationship("MealLog", back_populates="hostel")

class MealLog(Base):
    __tablename__ = "meal_logs"
    id = Column(Integer, primary_key=True, index=True)
    hostel_id = Column(Integer, ForeignKey("hostels.id"))
    date = Column(DateTime)
    meal_type = Column(String)
    event_type = Column(String)
    predicted_veg = Column(Integer)
    predicted_nonveg = Column(Integer)
    actual_veg = Column(Integer, nullable=True)
    actual_nonveg = Column(Integer, nullable=True)
    
    hostel = relationship("Hostel", back_populates="meal_logs")

Base.metadata.create_all(bind=engine)
