from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Body, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date
from typing import List, Optional
import pandas as pd
import io
import os
import logging
import threading
import time
# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

import database
import auth
import model
import predict
from feedback_loop import HostelFeedbackLoop

app = FastAPI(title="Hostel Food Prediction System API")
EDIBILITY_THRESHOLD_HOURS = 4
WEEKLY_BATCH_CHECK_INTERVAL_SECONDS = 300
_last_weekly_batch_key = None

@app.on_event("startup")
def start_background_workers():
    worker = threading.Thread(target=_weekly_batch_worker, daemon=True)
    worker.start()

def _trigger_hostel_retraining_async(hostel_id: int, hostel_id_str: str, meal_log_id: int):
    trigger_time = datetime.utcnow()
    loop = HostelFeedbackLoop()
    local_db = database.SessionLocal()
    try:
        meal_log = local_db.query(database.MealLog).filter(database.MealLog.id == meal_log_id).first()
        if meal_log:
            meal_log.retrain_triggered_at = trigger_time
            local_db.commit()

        version_row = local_db.query(database.HostelModelVersion).filter(
            database.HostelModelVersion.hostel_id == hostel_id
        ).first()
        if not version_row:
            version_row = database.HostelModelVersion(
                hostel_id=hostel_id,
                current_version=1,
                updated_at=trigger_time
            )
            local_db.add(version_row)
            local_db.commit()
            local_db.refresh(version_row)

        old_version = version_row.current_version
        metrics = loop.retrain_hostel(hostel_id_str)
        version_row.current_version = old_version + 1
        version_row.updated_at = datetime.utcnow()
        if meal_log:
            meal_log.retrain_completed_at = datetime.utcnow()
        local_db.commit()

        logger.info(
            "AUTO_RETRAIN hostel=%s trigger_time=%s model_version=%s->%s pre_mae_veg=%s pre_mae_nonveg=%s post_mae_veg=%s post_mae_nonveg=%s",
            hostel_id_str,
            trigger_time.isoformat(),
            old_version,
            version_row.current_version,
            metrics.get("pre_mae_veg"),
            metrics.get("pre_mae_nonveg"),
            metrics.get("post_mae_veg"),
            metrics.get("post_mae_nonveg")
        )
    except Exception as exc:
        logger.exception("AUTO_RETRAIN_FAILED hostel=%s error=%s", hostel_id_str, str(exc))
    finally:
        local_db.close()

def _parse_optional_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None

def _run_edibility_check(entry_id: int):
    local_db = database.SessionLocal()
    try:
        entry = local_db.query(database.RedistributionEntry).filter(database.RedistributionEntry.id == entry_id).first()
        if not entry:
            return
        current_time = datetime.utcnow()
        threshold_hours = EDIBILITY_THRESHOLD_HOURS
        elapsed_hours = (current_time - entry.cooking_end_time).total_seconds() / 3600.0
        if elapsed_hours <= threshold_hours and not entry.contamination_flag:
            entry.edibility_status = "POTENTIALLY_EDIBLE"
            entry.approval_status = "MANUAL_VERIFICATION_REQUIRED"
            entry.final_route = None
            entry.status = "AWAITING_MANAGER_VERIFICATION"
        else:
            entry.edibility_status = "NON_EDIBLE"
            entry.approval_status = "NOT_REQUIRED"
            entry.final_route = "NON_EDIBLE"
            entry.status = "ROUTED_TO_WASTE"
            waste = local_db.query(database.WastePool).filter(
                database.WastePool.redistribution_entry_id == entry.id
            ).first()
            if not waste:
                waste = database.WastePool(
                    redistribution_entry_id=entry.id,
                    hostel_id=entry.hostel_id,
                    quantity=entry.leftover_quantity
                )
                local_db.add(waste)
        local_db.commit()
        logger.info(
            "EDIBILITY_CHECK entry=%s elapsed_hours=%.2f status=%s",
            entry.id,
            elapsed_hours,
            entry.edibility_status
        )
    except Exception as exc:
        logger.exception("EDIBILITY_CHECK_FAILED entry=%s error=%s", entry_id, str(exc))
    finally:
        local_db.close()

def _create_redistribution_for_completed_log(meal_log_id: int, contamination_flag: bool = False):
    local_db = database.SessionLocal()
    try:
        meal_log = local_db.query(database.MealLog).filter(database.MealLog.id == meal_log_id).first()
        if not meal_log or meal_log.status != "COMPLETED" or not meal_log.leftover_quantity or meal_log.leftover_quantity <= 0:
            return
        existing = local_db.query(database.RedistributionEntry).filter(
            database.RedistributionEntry.hostel_id == meal_log.hostel_id,
            database.RedistributionEntry.date == meal_log.date,
            database.RedistributionEntry.meal_type == meal_log.meal_type
        ).first()
        if existing:
            return
        entry = database.RedistributionEntry(
            hostel_id=meal_log.hostel_id,
            date=meal_log.date,
            meal_type=meal_log.meal_type,
            leftover_quantity=meal_log.leftover_quantity,
            cooking_start_time=meal_log.cooking_start_time,
            cooking_end_time=meal_log.cooking_end_time or meal_log.predicted_time or meal_log.date,
            meal_serving_end_time=meal_log.meal_serving_end_time or datetime.utcnow(),
            predicted_time=meal_log.predicted_time,
            contamination_flag=contamination_flag,
            edibility_status="PENDING_CHECK",
            approval_status="NOT_REQUIRED",
            final_route=None,
            status="PENDING_CHECK"
        )
        local_db.add(entry)
        local_db.commit()
        local_db.refresh(entry)
        _run_edibility_check(entry.id)
    except Exception as exc:
        logger.exception("REDISTRIBUTION_CREATE_FAILED log=%s error=%s", meal_log_id, str(exc))
    finally:
        local_db.close()

def _notify_edible_available(entry_id: int):
    logger.info("NOTIFY_EDIBLE_AVAILABLE entry=%s recipients=ngo_orphanage", entry_id)

def _notify_weekly_waste_ready(batch_week: str):
    logger.info("NOTIFY_WEEKLY_WASTE_READY week=%s recipients=biogas", batch_week)

def _run_weekly_waste_batch_job():
    global _last_weekly_batch_key
    local_db = database.SessionLocal()
    try:
        now = datetime.utcnow()
        batch_week = f"{now.isocalendar().year}-W{now.isocalendar().week}"
        if _last_weekly_batch_key == batch_week:
            return
        pending_waste = local_db.query(database.WastePool).filter(database.WastePool.batch_status == "PENDING").all()
        if not pending_waste:
            return
        for waste in pending_waste:
            waste.batch_status = "READY_FOR_PICKUP"
            waste.batch_week = batch_week
            waste.batch_marked_at = now
        local_db.commit()
        _last_weekly_batch_key = batch_week
        _notify_weekly_waste_ready(batch_week)
    except Exception as exc:
        logger.exception("WEEKLY_WASTE_BATCH_FAILED error=%s", str(exc))
    finally:
        local_db.close()

def _weekly_batch_worker():
    while True:
        _run_weekly_waste_batch_job()
        time.sleep(WEEKLY_BATCH_CHECK_INTERVAL_SECONDS)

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
def register(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("manager"),
    institution_name: Optional[str] = Form(None),
    name: Optional[str] = Form(None),
    organization_type: Optional[str] = Form(None),
    location_address: Optional[str] = Form(None),
    location_lat: Optional[float] = Form(None),
    location_long: Optional[float] = Form(None),
    contact_email: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    capacity: Optional[int] = Form(None),
    db: Session = Depends(auth.get_db)
):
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
    
    normalized_role = role.lower()
    stakeholder_roles = ["ngo", "orphanage", "biogas"]
    approval_status = "PENDING_APPROVAL" if normalized_role in stakeholder_roles else "APPROVED"
    hashed_pwd = auth.get_password_hash(password)
    new_user = database.User(
        username=username,
        hashed_password=hashed_pwd,
        role=normalized_role,
        institution_id=institution_id,
        approval_status=approval_status,
        name=name,
        organization_type=organization_type,
        location_address=location_address,
        location_lat=location_lat,
        location_long=location_long,
        contact_email=contact_email,
        phone=phone,
        capacity=capacity
    )
    db.add(new_user)
    db.commit()
    return {
        "message": "User registered successfully",
        "institution_id": institution_id,
        "approval_status": approval_status
    }

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(auth.get_db)):
    user = db.query(database.User).filter(database.User.username == username).first()
    if not user or not auth.verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user.approval_status and user.approval_status != "APPROVED":
        raise HTTPException(status_code=403, detail=f"Account status is {user.approval_status}")
    
    access_token = auth.create_access_token(data={"sub": user.username})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "approval_status": user.approval_status
    }

# --- INSTITUTION ENDPOINTS ---
@app.post("/institution/approve/{institution_id}")
def approve_institution(institution_id: int, db: Session = Depends(auth.get_db), current_user: database.User = Depends(auth.require_role(["admin"]))):
    inst = db.query(database.Institution).filter(database.Institution.id == institution_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found")
    inst.is_approved = True
    db.commit()
    return {"message": f"Institution {inst.name} approved"}

@app.get("/institution/approved")
def list_approved_institutions(
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.get_current_user)
):
    query = db.query(database.Institution).filter(database.Institution.is_approved == True)
    if current_user.role != "admin":
        if not current_user.institution_id:
            return []
        query = query.filter(database.Institution.id == current_user.institution_id)
    institutions = query.order_by(database.Institution.name.asc()).all()
    return [{"id": inst.id, "name": inst.name} for inst in institutions]

@app.get("/institution/pending")
def list_pending_institutions(
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["admin"]))
):
    institutions = db.query(database.Institution).filter(
        database.Institution.is_approved == False
    ).order_by(database.Institution.name.asc()).all()
    return [{"id": inst.id, "name": inst.name} for inst in institutions]

@app.get("/stakeholder/pending")
def list_pending_stakeholders(
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["admin"]))
):
    rows = db.query(database.User).filter(
        database.User.role.in_(["ngo", "orphanage", "biogas"]),
        database.User.approval_status == "PENDING_APPROVAL"
    ).order_by(database.User.id.asc()).all()
    return [
        {
            "id": row.id,
            "username": row.username,
            "name": row.name,
            "role": row.role,
            "organization_type": row.organization_type,
            "location_address": row.location_address,
            "contact_email": row.contact_email,
            "phone": row.phone,
            "capacity": row.capacity,
            "approval_status": row.approval_status
        }
        for row in rows
    ]

@app.post("/stakeholder/approve/{user_id}")
def approve_stakeholder(
    user_id: int,
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["admin"]))
):
    stakeholder = db.query(database.User).filter(
        database.User.id == user_id,
        database.User.role.in_(["ngo", "orphanage", "biogas"])
    ).first()
    if not stakeholder:
        raise HTTPException(status_code=404, detail="Stakeholder not found")
    stakeholder.approval_status = "APPROVED"
    db.commit()
    return {"message": f"{stakeholder.username} approved"}

@app.post("/stakeholder/reject/{user_id}")
def reject_stakeholder(
    user_id: int,
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["admin"]))
):
    stakeholder = db.query(database.User).filter(
        database.User.id == user_id,
        database.User.role.in_(["ngo", "orphanage", "biogas"])
    ).first()
    if not stakeholder:
        raise HTTPException(status_code=404, detail="Stakeholder not found")
    stakeholder.approval_status = "REJECTED"
    db.commit()
    return {"message": f"{stakeholder.username} rejected"}

@app.get("/hostel/by-institution/{institution_id}")
def list_hostels_by_institution(
    institution_id: int,
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.get_current_user)
):
    institution = db.query(database.Institution).filter(
        database.Institution.id == institution_id,
        database.Institution.is_approved == True
    ).first()
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found or not approved")
    if current_user.role != "admin" and current_user.institution_id != institution_id:
        raise HTTPException(status_code=403, detail="Operation not permitted")
    hostels = db.query(database.Hostel).filter(
        database.Hostel.institution_id == institution_id
    ).order_by(database.Hostel.name.asc()).all()
    return [{"id": hostel.id, "name": hostel.name, "hostel_id_str": hostel.hostel_id_str} for hostel in hostels]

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
    
    file_ext = None
    if not use_sample:
        if not file:
            raise HTTPException(status_code=400, detail="Data file is required when not using sample data")
        filename = file.filename or ''
        file_ext = os.path.splitext(filename)[1].lower()
        if file_ext not in ['.csv', '.xls', '.xlsx']:
            raise HTTPException(status_code=400, detail="Only CSV and Excel (.xls/.xlsx) files are supported")
        csv_path = f"temp_{hostel.hostel_id_str}{file_ext}"
        with open(csv_path, "wb") as buffer:
            buffer.write(await file.read())
    else:
        csv_path = "historical_meal_data.csv"

    # 2. Train per-hostel model
    try:
        model.train_all_hostels(csv_file=csv_path)
    except Exception as e:
        if not use_sample and file_ext and os.path.exists(csv_path):
            os.remove(csv_path)
        logger.error(f"Training failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")
    
    if not use_sample and file_ext and os.path.exists(csv_path):
        os.remove(csv_path)
    return {"message": f"Initial training complete for {hostel.hostel_id_str}"}

@app.post("/ml/predict")
def get_prediction(
    hostel_id: int,
    date: str,
    meal_type: str,
    event_type: str = "None",
    cooking_start_time: Optional[str] = None,
    cooking_end_time: Optional[str] = None,
    db: Session = Depends(auth.get_db),
    inst: database.Institution = Depends(auth.require_approved_institution)
):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")

    prediction_date = datetime.strptime(date, "%Y-%m-%d")
    today = datetime.combine(datetime.today().date(), datetime.min.time())
    tomorrow = today + timedelta(days=1)
    if prediction_date not in [today, tomorrow]:
        raise HTTPException(status_code=400, detail="Prediction allowed only for today or tomorrow")

    existing_log = db.query(database.MealLog).filter(
        database.MealLog.hostel_id == hostel.id,
        database.MealLog.date == prediction_date,
        database.MealLog.meal_type == meal_type
    ).first()
    if existing_log:
        raise HTTPException(status_code=400, detail="Prediction already exists for this hostel/date/meal")

    version_row = db.query(database.HostelModelVersion).filter(
        database.HostelModelVersion.hostel_id == hostel.id
    ).first()
    if not version_row:
        version_row = database.HostelModelVersion(
            hostel_id=hostel.id,
            current_version=1,
            updated_at=datetime.utcnow()
        )
        db.add(version_row)
        db.commit()
        db.refresh(version_row)
    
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
        predicted_nonveg=result["PredictedNonVeg"],
        status="PREDICTED",
        model_version=version_row.current_version,
        predicted_time=datetime.utcnow(),
        cooking_start_time=_parse_optional_datetime(cooking_start_time),
        cooking_end_time=_parse_optional_datetime(cooking_end_time)
    )
    db.add(new_log)
    db.commit()
    
    return {
        **result,
        "meal_log_id": new_log.id,
        "status": new_log.status,
        "predicted_time": new_log.predicted_time.isoformat() if new_log.predicted_time else None
    }

@app.post("/ml/actual")
def update_actual(
    hostel_id: int,
    meal_log_id: int,
    actual_veg: int,
    actual_nonveg: int,
    background_tasks: BackgroundTasks,
    leftover_quantity: int = 0,
    contamination_flag: bool = False,
    cooking_end_time: Optional[str] = None,
    db: Session = Depends(auth.get_db),
    inst: database.Institution = Depends(auth.require_approved_institution)
):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")
    
    log = db.query(database.MealLog).filter(
        database.MealLog.id == meal_log_id,
        database.MealLog.hostel_id == hostel.id,
        database.MealLog.status == "PREDICTED"
    ).first()
    
    if not log:
        raise HTTPException(status_code=404, detail="Pending meal log not found")
    
    log.actual_veg = actual_veg
    log.actual_nonveg = actual_nonveg
    log.status = "COMPLETED"
    log.error_veg = int(log.predicted_veg - actual_veg)
    log.error_nonveg = int(log.predicted_nonveg - actual_nonveg)
    log.meal_serving_end_time = datetime.utcnow()
    parsed_cooking_end_time = _parse_optional_datetime(cooking_end_time)
    log.cooking_end_time = parsed_cooking_end_time or log.cooking_end_time or log.predicted_time
    log.leftover_quantity = leftover_quantity
    db.commit()
    
    # 3. Use feedback loop to update global CSV for retraining
    loop = HostelFeedbackLoop()
    loop.record_actuals(
        log.date.strftime("%Y-%m-%d"),
        hostel.hostel_id_str,
        log.meal_type,
        log.event_type,
        actual_veg,
        actual_nonveg
    )

    background_tasks.add_task(_trigger_hostel_retraining_async, hostel.id, hostel.hostel_id_str, log.id)
    if leftover_quantity > 0:
        background_tasks.add_task(_create_redistribution_for_completed_log, log.id, contamination_flag)

    return {
        "message": "Actual consumption updated and lifecycle completed",
        "error_veg": log.error_veg,
        "error_nonveg": log.error_nonveg,
        "meal_serving_end_time": log.meal_serving_end_time.isoformat() if log.meal_serving_end_time else None
    }

@app.get("/ml/pending/{hostel_id}")
def get_pending_meals(hostel_id: int, db: Session = Depends(auth.get_db), inst: database.Institution = Depends(auth.require_approved_institution)):
    hostel = db.query(database.Hostel).filter(database.Hostel.id == hostel_id, database.Hostel.institution_id == inst.id).first()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found")

    logs = db.query(database.MealLog).filter(
        database.MealLog.hostel_id == hostel.id,
        database.MealLog.status == "PREDICTED"
    ).order_by(database.MealLog.date.asc()).all()

    return [
        {
            "id": log.id,
            "date": log.date.strftime("%Y-%m-%d"),
            "meal_type": log.meal_type,
            "event_type": log.event_type,
            "predicted_veg": log.predicted_veg,
            "predicted_nonveg": log.predicted_nonveg,
            "status": log.status
        }
        for log in logs
    ]

@app.get("/redistribution/pending-verification")
def list_pending_verification(
    db: Session = Depends(auth.get_db),
    inst: database.Institution = Depends(auth.require_approved_institution)
):
    entries = db.query(database.RedistributionEntry).join(
        database.Hostel, database.Hostel.id == database.RedistributionEntry.hostel_id
    ).filter(
        database.Hostel.institution_id == inst.id,
        database.RedistributionEntry.edibility_status == "POTENTIALLY_EDIBLE",
        database.RedistributionEntry.approval_status == "MANUAL_VERIFICATION_REQUIRED"
    ).order_by(database.RedistributionEntry.created_time.desc()).all()
    return [
        {
            "id": e.id,
            "hostel_id": e.hostel_id,
            "date": e.date.strftime("%Y-%m-%d"),
            "meal_type": e.meal_type,
            "leftover_quantity": e.leftover_quantity,
            "edibility_status": e.edibility_status,
            "approval_status": e.approval_status
        } for e in entries
    ]

@app.post("/redistribution/verify/{entry_id}")
def verify_redistribution_entry(
    entry_id: int,
    approve: bool = True,
    db: Session = Depends(auth.get_db),
    inst: database.Institution = Depends(auth.require_approved_institution)
):
    entry = db.query(database.RedistributionEntry).join(
        database.Hostel, database.Hostel.id == database.RedistributionEntry.hostel_id
    ).filter(
        database.RedistributionEntry.id == entry_id,
        database.Hostel.institution_id == inst.id
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Redistribution entry not found")
    if entry.edibility_status != "POTENTIALLY_EDIBLE":
        raise HTTPException(status_code=400, detail="Entry is not eligible for manual verification")

    entry.approval_status = "VERIFIED"
    if approve:
        entry.edibility_status = "EDIBLE"
        entry.final_route = "EDIBLE"
        entry.status = "AVAILABLE"
        db.commit()
        _notify_edible_available(entry.id)
        return {"message": "Entry verified as EDIBLE and published"}

    entry.edibility_status = "NON_EDIBLE"
    entry.final_route = "NON_EDIBLE"
    entry.status = "ROUTED_TO_WASTE"
    waste = db.query(database.WastePool).filter(database.WastePool.redistribution_entry_id == entry.id).first()
    if not waste:
        waste = database.WastePool(
            redistribution_entry_id=entry.id,
            hostel_id=entry.hostel_id,
            quantity=entry.leftover_quantity
        )
        db.add(waste)
    db.commit()
    return {"message": "Entry rejected and routed to waste"}

@app.get("/redistribution/available")
def list_available_redistribution(
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["ngo", "orphanage"]))
):
    entries = db.query(database.RedistributionEntry).join(
        database.Hostel, database.Hostel.id == database.RedistributionEntry.hostel_id
    ).filter(
        database.RedistributionEntry.final_route == "EDIBLE",
        database.RedistributionEntry.status == "AVAILABLE"
    ).order_by(database.RedistributionEntry.cooking_end_time.asc()).all()
    return [
        {
            "id": e.id,
            "hostel_id": e.hostel_id,
            "date": e.date.strftime("%Y-%m-%d"),
            "meal_type": e.meal_type,
            "leftover_quantity": e.leftover_quantity,
            "cooking_end_time": e.cooking_end_time.isoformat() if e.cooking_end_time else None,
            "created_time": e.created_time.isoformat() if e.created_time else None
        } for e in entries
    ]

@app.post("/redistribution/claim/{entry_id}")
def claim_redistribution(
    entry_id: int,
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["ngo", "orphanage"]))
):
    entry = db.query(database.RedistributionEntry).filter(
        database.RedistributionEntry.id == entry_id,
        database.RedistributionEntry.final_route == "EDIBLE",
        database.RedistributionEntry.status == "AVAILABLE"
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not available")
    entry.status = "CLAIMED"
    entry.claimed_by = current_user.id
    entry.claimed_at = datetime.utcnow()
    db.commit()
    return {"message": "Food claimed", "claimed_by": current_user.username}

@app.get("/waste/summary")
def waste_summary(
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["biogas"]))
):
    pending = db.query(database.WastePool).filter(database.WastePool.batch_status == "PENDING").all()
    ready = db.query(database.WastePool).filter(database.WastePool.batch_status == "READY_FOR_PICKUP").all()
    return {
        "pending_quantity": sum(x.quantity for x in pending),
        "ready_quantity": sum(x.quantity for x in ready),
        "ready_entries": [
            {
                "id": row.id,
                "quantity": row.quantity,
                "batch_week": row.batch_week
            } for row in ready
        ]
    }

@app.post("/waste/request-pickup/{waste_id}")
def request_waste_pickup(
    waste_id: int,
    db: Session = Depends(auth.get_db),
    current_user: database.User = Depends(auth.require_role(["biogas"]))
):
    row = db.query(database.WastePool).filter(
        database.WastePool.id == waste_id,
        database.WastePool.batch_status == "READY_FOR_PICKUP"
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Waste entry not ready for pickup")
    row.batch_status = "COLLECTED"
    row.collected_at = datetime.utcnow()
    row.collected_by = current_user.id
    db.commit()
    return {"message": "Waste marked as collected"}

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
                "actual": {"veg": log.actual_veg, "nonveg": log.actual_nonveg} if log.actual_veg is not None else None,
                "status": log.status,
                "error": {"veg": log.error_veg, "nonveg": log.error_nonveg} if log.error_veg is not None else None,
                "model_version": log.model_version,
                "predicted_time": log.predicted_time.isoformat() if log.predicted_time else None,
                "cooking_end_time": log.cooking_end_time.isoformat() if log.cooking_end_time else None,
                "meal_serving_end_time": log.meal_serving_end_time.isoformat() if log.meal_serving_end_time else None,
                "leftover_quantity": log.leftover_quantity
            } for log in logs
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
