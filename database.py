from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey, DateTime, Float, text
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
    approval_status = Column(String, default="APPROVED")
    name = Column(String, nullable=True)
    organization_type = Column(String, nullable=True)
    location_address = Column(String, nullable=True)
    location_lat = Column(Float, nullable=True)
    location_long = Column(Float, nullable=True)
    contact_email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    capacity = Column(Integer, nullable=True)
    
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
    status = Column(String, default="PREDICTED")
    error_veg = Column(Integer, nullable=True)
    error_nonveg = Column(Integer, nullable=True)
    model_version = Column(Integer, nullable=True)
    retrain_triggered_at = Column(DateTime, nullable=True)
    retrain_completed_at = Column(DateTime, nullable=True)
    cooking_start_time = Column(DateTime, nullable=True)
    cooking_end_time = Column(DateTime, nullable=True)
    predicted_time = Column(DateTime, nullable=True)
    meal_serving_end_time = Column(DateTime, nullable=True)
    leftover_quantity = Column(Integer, nullable=True)
    
    hostel = relationship("Hostel", back_populates="meal_logs")

class HostelModelVersion(Base):
    __tablename__ = "hostel_model_versions"
    id = Column(Integer, primary_key=True, index=True)
    hostel_id = Column(Integer, ForeignKey("hostels.id"), unique=True, index=True)
    current_version = Column(Integer, default=1)
    updated_at = Column(DateTime, default=datetime.utcnow)

class RedistributionEntry(Base):
    __tablename__ = "redistribution_entries"
    id = Column(Integer, primary_key=True, index=True)
    hostel_id = Column(Integer, ForeignKey("hostels.id"), index=True)
    date = Column(DateTime)
    meal_type = Column(String)
    leftover_quantity = Column(Integer)
    cooking_start_time = Column(DateTime, nullable=True)
    cooking_end_time = Column(DateTime)
    meal_serving_end_time = Column(DateTime)
    created_time = Column(DateTime, default=datetime.utcnow)
    predicted_time = Column(DateTime, nullable=True)
    contamination_flag = Column(Boolean, default=False)
    edibility_status = Column(String, default="PENDING_CHECK")
    approval_status = Column(String, default="NOT_REQUIRED")
    final_route = Column(String, nullable=True)
    status = Column(String, default="PENDING")
    claimed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    claimed_at = Column(DateTime, nullable=True)

class WastePool(Base):
    __tablename__ = "waste_pool"
    id = Column(Integer, primary_key=True, index=True)
    redistribution_entry_id = Column(Integer, ForeignKey("redistribution_entries.id"), unique=True, index=True)
    hostel_id = Column(Integer, ForeignKey("hostels.id"), index=True)
    quantity = Column(Integer)
    created_time = Column(DateTime, default=datetime.utcnow)
    batch_status = Column(String, default="PENDING")
    batch_week = Column(String, nullable=True)
    batch_marked_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, nullable=True)
    collected_by = Column(Integer, ForeignKey("users.id"), nullable=True)

Base.metadata.create_all(bind=engine)

def ensure_meal_log_columns():
    with engine.begin() as conn:
        result = conn.execute(text("PRAGMA table_info(meal_logs)"))
        columns = {row[1] for row in result.fetchall()}
        if "status" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN status VARCHAR"))
            conn.execute(
                text(
                    "UPDATE meal_logs "
                    "SET status = CASE WHEN actual_veg IS NULL THEN 'PREDICTED' ELSE 'COMPLETED' END "
                    "WHERE status IS NULL"
                )
            )
        if "error_veg" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN error_veg INTEGER"))
        if "error_nonveg" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN error_nonveg INTEGER"))
        if "model_version" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN model_version INTEGER"))
        if "retrain_triggered_at" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN retrain_triggered_at DATETIME"))
        if "retrain_completed_at" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN retrain_completed_at DATETIME"))
        if "cooking_start_time" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN cooking_start_time DATETIME"))
        if "cooking_end_time" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN cooking_end_time DATETIME"))
        if "predicted_time" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN predicted_time DATETIME"))
        if "meal_serving_end_time" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN meal_serving_end_time DATETIME"))
        if "leftover_quantity" not in columns:
            conn.execute(text("ALTER TABLE meal_logs ADD COLUMN leftover_quantity INTEGER"))

def ensure_user_columns():
    with engine.begin() as conn:
        result = conn.execute(text("PRAGMA table_info(users)"))
        columns = {row[1] for row in result.fetchall()}
        if "approval_status" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN approval_status VARCHAR"))
            conn.execute(
                text(
                    "UPDATE users SET approval_status = CASE "
                    "WHEN role = 'admin' OR role = 'manager' THEN 'APPROVED' "
                    "ELSE 'PENDING_APPROVAL' END "
                    "WHERE approval_status IS NULL"
                )
            )
        if "name" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN name VARCHAR"))
        if "organization_type" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN organization_type VARCHAR"))
        if "location_address" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN location_address VARCHAR"))
        if "location_lat" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN location_lat FLOAT"))
        if "location_long" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN location_long FLOAT"))
        if "contact_email" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN contact_email VARCHAR"))
        if "phone" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone VARCHAR"))
        if "capacity" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN capacity INTEGER"))

ensure_meal_log_columns()
ensure_user_columns()
