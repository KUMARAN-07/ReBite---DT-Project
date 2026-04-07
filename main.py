from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
import io
import os
import logging
from datetime import datetime, timedelta

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

import database
import auth
import model
import predict
from feedback_loop import HostelFeedbackLoop

app = FastAPI(title="Hostel Food Prediction System API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware to log every API call
@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"Incoming request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response status: {response.status_code}")
    return response

# --- SEED DATA ENDPOINT ---
@app.post("/seed-data")
def seed_data(db: Session = Depends(auth.get_db)):
    """
    POST /seed-data
    Automatically creates sample admin, approved institution, hostel, and meal logs.
    """
    logger.info("Seeding demo data...")
    
    # 1. Create Sample Admin
    admin_user = db.query(database.User).filter(database.User.username == "admin_demo").first()
    if not admin_user:
        hashed_pwd = auth.get_password_hash("admin123")
        admin_user = database.User(username="admin_demo", hashed_password=hashed_pwd, role="admin")
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
    
    # 2. Create Approved Institution
    inst = db.query(database.Institution).filter(database.Institution.name == "Demo University").first()
    if not inst:
        inst = database.Institution(name="Demo University", is_approved=True)
        db.add(inst)
        db.commit()
        db.refresh(inst)
    
    # 3. Create Sample Manager
    manager_user = db.query(database.User).filter(database.User.username == "manager_demo").first()
    if not manager_user:
        hashed_pwd = auth.get_password_hash("manager123")
        manager_user = database.User(username="manager_demo", hashed_password=hashed_pwd, role="manager", institution_id=inst.id)
        db.add(manager_user)
        db.commit()
        db.refresh(manager_user)
    
    # 4. Create Sample Hostel
    hostel = db.query(database.Hostel).filter(database.Hostel.hostel_id_str == "DEMO_H1").first()
    if not hostel:
        hostel = database.Hostel(name="Demo Nilgiri Boys", hostel_id_str="DEMO_H1", institution_id=inst.id)
        db.add(hostel)
        db.commit()
        db.refresh(hostel)
    
    # 5. Create Sample Meal Logs (7 days)
    base_date = datetime.now() - timedelta(days=7)
    for i in range(8):
        current_date = (base_date + timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        for meal in ["Breakfast", "Lunch", "Dinner"]:
            # Check if log already exists
            existing_log = db.query(database.MealLog).filter(
                database.MealLog.hostel_id == hostel.id,
                database.MealLog.date == current_date,
                database.MealLog.meal_type == meal
            ).first()
            
            if not existing_log:
                # Add some variability
                pred_v = 100 + (i * 5)
                pred_nv = 200 + (i * 2)
                act_v = pred_v + (5 if i % 2 == 0 else -5)
                act_nv = pred_nv + (10 if i % 3 == 0 else -10)
                
                log = database.MealLog(
                    hostel_id=hostel.id,
                    date=current_date,
                    meal_type=meal,
                    event_type="None",
                    predicted_veg=pred_v,
                    predicted_nonveg=pred_nv,
                    actual_veg=act_v,
                    actual_nonveg=act_nv
                )
                db.add(log)
    
    db.commit()
    logger.info("Seeding completed successfully.")
    return {"message": "Demo data seeded successfully", "admin": "admin_demo", "manager": "manager_demo", "hostel_id": hostel.id}

# --- AUTH ENDPOINTS ---
@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form("manager"), institution_name: Optional[str] = Form(None), db: Session = Depends(auth.get_db)):
    # Check if user exists
    user = db.query(database.User).filter(database.User.username == username).first()
    if user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Check for institution
    institution_id = None
    if institution_name:
        inst = db.query(database.Institution).filter(database.Institution.name == institution_name).first()
        if not inst:
            # Create institution if not exists (initially not approved)
            inst = database.Institution(name=institution_name, is_approved=False)
            db.add(inst)
            db.commit()
            db.refresh(inst)
        institution_id = inst.id
    
    hashed_pwd = auth.get_password_hash(password)
    new_user = database.User(username=username, hashed_password=hashed_pwd, role=role, institution_id=institution_id)
    db.add(new_user)
    db.commit()
    return {"message": "User registered successfully", "institution_id": institution_id}

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(auth.get_db)):
    user = db.query(database.User).filter(database.User.username == username).first()
    if not user or not auth.verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer", "role": user.role}

# --- INSTITUTION ENDPOINTS ---
@app.post("/institution/approve/{institution_id}")
def approve_institution(institution_id: int, db: Session = Depends(auth.get_db), current_user: database.User = Depends(auth.require_role(["admin"]))):
    inst = db.query(database.Institution).filter(database.Institution.id == institution_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found")
    inst.is_approved = True
    db.commit()
    return {"message": f"Institution {inst.name} approved"}

# --- HOSTEL ENDPOINTS ---
@app.post("/hostel/create")
def create_hostel(name: str = Form(...), hostel_id_str: str = Form(...), db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    # Check if hostel_id_str exists
    existing = db.query(database.Hostel).filter(database.Hostel.hostel_id_str == hostel_id_str).first()
    if existing:
        raise HTTPException(status_code=400, detail="Hostel ID already exists")
    
    new_hostel = database.Hostel(name=name, hostel_id_str=hostel_id_str, institution_id=inst.id)
    db.add(new_hostel)
    db.commit()
    return {"message": "Hostel created successfully", "hostel_id": new_hostel.id}

# --- ML ENDPOINTS ---
@app.post("/ml/train-initial")
async def train_initial(hostel_id: int, file: Optional[UploadFile] = File(None), use_sample: bool = Form(False), db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    csv_path = "historical_meal_data.csv" if use_sample else f"temp_{hostel.hostel_id_str}.csv"
    
    if not use_sample:
        if not file:
            raise HTTPException(status_code=400, detail="CSV file is required when not using sample data")
        with open(csv_path, "wb") as buffer:
            buffer.write(await file.read())
    
    # 2. Train per-hostel model
    try:
        model.train_all_hostels(csv_file=csv_path)
    except Exception as e:
        if not use_sample: os.remove(csv_path)
        logger.error(f"Training failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")
    
    if not use_sample: os.remove(csv_path)
    return {"message": f"Initial training complete for {hostel.hostel_id_str}"}

@app.post("/ml/predict")
def get_prediction(hostel_id: int, date: str, meal_type: str, event_type: str = "None", db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    result = predict.predict_food(date, hostel.hostel_id_str, meal_type, event_type)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    # Store prediction in DB
    new_log = database.MealLog(
        hostel_id=hostel.id,
        date=datetime.strptime(date, "%Y-%m-%d"),
        meal_type=meal_type,
        event_type=event_type,
        predicted_veg=result["PredictedVeg"],
        predicted_nonveg=result["PredictedNonVeg"]
    )
    db.add(new_log)
    db.commit()
    
    return result

@app.post("/ml/actual")
def update_actual(hostel_id: int, date: str, meal_type: str, actual_veg: int, actual_nonveg: int, db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    log = db.query(database.MealLog).filter(
        database.MealLog.hostel_id == hostel.id,
        database.MealLog.date == datetime.strptime(date, "%Y-%m-%d"),
        database.MealLog.meal_type == meal_type
    ).first()
    
    if not log:
        # Create a new log if it doesn't exist
        log = database.MealLog(
            hostel_id=hostel.id,
            date=datetime.strptime(date, "%Y-%m-%d"),
            meal_type=meal_type,
            event_type="None", # Default
            predicted_veg=0, predicted_nonveg=0
        )
        db.add(log)
    
    log.actual_veg = actual_veg
    log.actual_nonveg = actual_nonveg
    db.commit()
    
    # 3. Use feedback loop to update global CSV for retraining
    loop = HostelFeedbackLoop()
    loop.record_actuals(date, hostel.hostel_id_str, meal_type, log.event_type, actual_veg, actual_nonveg)
    
    return {"message": "Actual consumption updated and recorded for feedback loop"}

@app.post("/ml/retrain/{hostel_id}")
def retrain_hostel(hostel_id: int, db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    loop = HostelFeedbackLoop()
    loop.retrain_hostel(hostel.hostel_id_str)
    return {"message": f"Model retrained for hostel {hostel.hostel_id_str}"}

@app.get("/dashboard/{hostel_id}")
def get_dashboard_data(hostel_id: int, db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    # Get last 10 logs
    logs = db.query(database.MealLog).filter(database.MealLog.hostel_id == hostel.id).order_by(database.MealLog.date.desc()).limit(10).all()
    
    return {
        "hostel_name": hostel.name,
        "history": [
            {
                "date": log.date.strftime("%Y-%m-%d"),
                "meal": log.meal_type,
                "predicted": {"veg": log.predicted_veg, "nonveg": log.predicted_nonveg},
                "actual": {"veg": log.actual_veg, "nonveg": log.actual_nonveg} if log.actual_veg is not None else None
            } for log in logs
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
