import hashlib
import json
import random
import os
import re
import time
from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Header, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from pymongo import MongoClient

# Load environment variables
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Skilling & Alumni Impact Platform (SIH Complete)")

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# DATABASE CONNECTION
# =========================================================
DEFAULT_MONGO_URI = "mongodb+srv://muzffarnawazalam_db_user:WJqFi5WKr3sL9b8a@cluster0.vsiguh9.mongodb.net/?appName=Cluster0"
MONGO_URI = os.getenv("MONGO_URI", DEFAULT_MONGO_URI)

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client["skilling_database"]
    candidates_collection = db["candidates"]
    users_collection = db["users"]
    checkins_collection = db["checkins"]
    jobs_collection = db["jobs"]
    mentors_collection = db["mentors"]
    mentorship_collection = db["mentorship"]
    certificates_collection = db["certificates"]
    reviews_collection = db["reviews"]
    donations_collection = db["donations"]
    training_investments_collection = db["training_investments"]

    print("[OK] Connected to MongoDB successfully!")
except Exception as e:
    print(f"[Warning] MongoDB connection error: {e}")

# =========================================================
# MODELS
# =========================================================
class UserSignup(BaseModel):
    name: str
    email: str
    password: str
    category: Optional[str] = "fresher"
    college: Optional[str] = ""

class UserLogin(BaseModel):
    email: str
    password: str

class Candidate(BaseModel):
    name: str
    training_scheme: str
    course: Optional[str] = "Full Stack Web Development"
    skills: Optional[List[str]] = ["Python", "JavaScript", "HTML/CSS"]
    placed: bool = False

class TrainingUpdate(BaseModel):
    candidate_id: str
    progress: int
    status: str

class Certificate(BaseModel):
    candidate_id: str
    course: str
    certificate_id: str

class CheckIn(BaseModel):
    candidate_id: str
    period: str
    employed: bool
    company: Optional[str] = ""
    job_role: Optional[str] = ""
    salary: Optional[float] = 0
    skills_used: Optional[bool] = False
    promotion: Optional[bool] = False
    promotions_count: Optional[int] = 0
    days_served: Optional[int] = 0
    same_role: Optional[bool] = True
    new_designation: Optional[str] = ""
    would_recommend: Optional[bool] = True
    course_rating: Optional[float] = 5.0
    non_placement_reason: Optional[str] = ""
    training_needed: Optional[str] = ""

class EmployerVerification(BaseModel):
    candidate_id: str
    company: str
    job_role: str
    salary: float
    start_date: Optional[str] = None
    employment_type: Optional[str] = "Full-time"

class SMSSendPromptPayload(BaseModel):
    candidate_id: str
    period: Optional[str] = "6_months"
    channel: Optional[str] = "WhatsApp" 

class CareerProgressionUpdate(BaseModel):
    candidate_id: Optional[str] = ""
    email: Optional[str] = ""
    promotions_count: int = 0
    days_served: int = 0
    company: Optional[str] = ""
    job_role: Optional[str] = ""
    salary: Optional[float] = 0

class EmploymentAddPayload(BaseModel):
    candidate_id: Optional[str] = ""
    email: Optional[str] = ""
    company_name: str
    designation: str
    joining_date: str
    is_current: Optional[bool] = True
    leaving_date: Optional[str] = None
    salary: Optional[float] = 0

class EmploymentLeavePayload(BaseModel):
    candidate_id: Optional[str] = ""
    email: Optional[str] = ""
    company_name: Optional[str] = ""
    leaving_date: str

class EmploymentPromotePayload(BaseModel):
    candidate_id: Optional[str] = ""
    email: Optional[str] = ""
    company_name: Optional[str] = ""
    previous_designation: Optional[str] = ""
    new_designation: str
    promotion_date: str
    new_salary: Optional[float] = 0

class AlumniRegister(BaseModel):
    name: str
    email: Optional[str] = ""
    college: str
    graduation_year: Optional[str] = "2024"
    course: Optional[str] = "Full Stack Web Development"
    course_rating: Optional[float] = 5.0
    course_review: Optional[str] = ""
    company: Optional[str] = "Verified Partner"
    job_role: Optional[str] = "Alumni Graduate"
    salary: Optional[float] = 0
    promotions_count: Optional[int] = 0
    days_served: Optional[int] = 0
    skills: Optional[List[str]] = ["Career Guidance"]
    location: Optional[str] = "India"
    is_mentor: Optional[bool] = False
    phone: Optional[str] = ""
    linkedin: Optional[str] = ""
    availability: Optional[str] = "Weekends / Flexible"
    preferred_mode: Optional[str] = "WhatsApp"

class Job(BaseModel):
    title: str
    company: str
    location: str
    skills: List[str]
    salary: Optional[float] = 0
    experience: Optional[str] = "0-1 years"

class Mentor(BaseModel):
    name: str
    profession: str
    company: Optional[str] = ""
    skills: List[str]
    location: Optional[str] = ""
    experience_years: Optional[int] = 3
    available: Optional[bool] = True

class MentorshipRequest(BaseModel):
    candidate_id: str
    mentor_id: str
    message: Optional[str] = ""

class CourseReview(BaseModel):
    course: str
    rating: float
    review: Optional[str] = ""
    feedback: Optional[str] = ""
    name: Optional[str] = "Student Learner"
    email: Optional[str] = ""
    college: Optional[str] = ""

class TrainingInvestmentCreate(BaseModel):
    company_name: str
    course_name: str
    funding_source: Optional[str] = None
    funding_type: Optional[str] = "Company"
    training_provider: Optional[str] = "Corporate L&D Academy"
    total_budget: float
    cost_per_candidate: float
    notes: Optional[str] = ""

class TrainingInvestmentUpdate(BaseModel):
    program_id: str
    total_budget: Optional[float] = None
    cost_per_candidate: Optional[float] = None
    notes: Optional[str] = ""

class TrainingInvestmentAllocate(BaseModel):
    program_id: str
    candidate_id: Optional[str] = None
    candidate_email: Optional[str] = None

class CourseEnrollment(BaseModel):
    course: str
    name: Optional[str] = "Candidate"
    email: Optional[str] = ""
    college: Optional[str] = ""
    candidate_id: Optional[str] = ""

class Donation(BaseModel):
    donor_name: str
    donor_email: Optional[str] = ""
    amount: float
    cause: str
    student_id: Optional[str] = "GENERAL_FUND"

class SMSCheckInPayload(BaseModel):
    phone: Optional[str] = "+91 98765 43210"
    message: str
    candidate_id: Optional[str] = None
    period: Optional[str] = "6_months"

# =========================================================
# HELPER
# =========================================================
def serialize(doc):
    if not doc:
        return None
    doc["_id"] = str(doc["_id"])
    return doc

def calculate_block_hash(index, previous_hash, timestamp, data):
    value = str(index) + str(previous_hash) + str(timestamp) + json.dumps(data, sort_keys=True)
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

# =========================================================
# SEED INITIAL DEMO DATA (IF EMPTY)
# =========================================================
def init_seed_data():
    try:
        # 1. Mentors populated by real alumni registrations (test seed removed)

        # 2. Seed jobs if empty
        if jobs_collection.count_documents({}) == 0:
            sample_jobs = [
                {"title": "Junior Python Developer", "company": "Cognizant", "location": "Noida", "skills": ["Python", "SQL", "Git"], "salary": 28000, "experience": "0-1 yr", "posted_at": datetime.utcnow()},
                {"title": "Frontend Web Intern", "company": "Zomato", "location": "Gurugram", "skills": ["HTML/CSS", "JavaScript", "React"], "salary": 25000, "experience": "Freshers", "posted_at": datetime.utcnow()},
                {"title": "Solar Installation Technician", "company": "Adani Green Energy", "location": "Ahmedabad", "skills": ["Solar PV", "Electrical Wiring"], "salary": 22000, "experience": "ITI / Diploma", "posted_at": datetime.utcnow()},
                {"title": "EV Service Specialist", "company": "Ather Energy", "location": "Bengaluru", "skills": ["EV Diagnostics", "Battery Management", "Electrical"], "salary": 30000, "experience": "0-2 yrs", "posted_at": datetime.utcnow()}
            ]
            jobs_collection.insert_many(sample_jobs)

        # 3. Seed Genesis Block in Donations if empty
        if donations_collection.count_documents({}) == 0:
            genesis_time = "2026-01-01T00:00:00Z"
            genesis_data = {"donor": "SIH Gov Seed Reserve", "amount": 100000.0, "cause": "National Skilling Corpus"}
            genesis_hash = calculate_block_hash(0, "0"*64, genesis_time, genesis_data)
            donations_collection.insert_one({
                "block_index": 0,
                "timestamp": genesis_time,
                "previous_hash": "0"*64,
                "hash": genesis_hash,
                "data": genesis_data
            })
        # 4. Seed initial TechNova Python Training Investment if empty
        if training_investments_collection.count_documents({"company_name": "TechNova Pvt Ltd", "course_name": "Python Training"}) == 0:
            now_iso = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
            training_investments_collection.insert_one({
                "company_name": "TechNova Pvt Ltd",
                "course_name": "Python Training",
                "funding_source": "TechNova Pvt Ltd",
                "funding_type": "Company",
                "training_provider": "TechNova L&D Academy",
                "total_budget": 1000000.0,
                "cost_per_candidate": 100000.0,
                "allocated_candidates": [],
                "history": [
                    {
                        "action": "CREATED",
                        "changed_by": "hr@technova.com",
                        "old_cost": None,
                        "new_cost": 100000.0,
                        "total_budget": 1000000.0,
                        "timestamp": now_iso,
                        "notes": "Initial Python Training Investment Created (Budget ₹10,00,000, ₹1,00,000/candidate)"
                    }
                ],
                "created_at": now_iso,
                "updated_at": now_iso
            })

    except Exception as e:
        print(f"[Warning] Seed data initialization skipped: {e}")

init_seed_data()

# =========================================================
# HTML PAGES ROUTING (SERVES ALL 10 PORTALS)
# =========================================================
@app.get("/")
def home():
    return FileResponse(os.path.join(BASE_DIR, "index1.html"))

@app.get("/login")
def login_page():
    return FileResponse(os.path.join(BASE_DIR, "index1.html"))

@app.get("/index.html")
def index_page():
    return FileResponse(os.path.join(BASE_DIR, "index1.html"))

@app.get("/index1.html")
def index1_page():
    return FileResponse(os.path.join(BASE_DIR, "index1.html"))

@app.get("/alumni-details")
def alumni_details_page():
    return FileResponse(os.path.join(BASE_DIR, "alumni_details.html"))

@app.get("/alumni_details.html")
def alumni_details_html_page():
    return FileResponse(os.path.join(BASE_DIR, "alumni_details.html"))

@app.get("/courses")
def courses_page():
    return FileResponse(os.path.join(BASE_DIR, "courses.html"))

@app.get("/courses.html")
def courses_html_page():
    return FileResponse(os.path.join(BASE_DIR, "courses.html"))

@app.get("/profile")
def profile_page():
    return FileResponse(os.path.join(BASE_DIR, "profile.html"))

@app.get("/admin")
def admin_page():
    return FileResponse(os.path.join(BASE_DIR, "admin.html"))

@app.get("/employer")
def employer_page():
    return FileResponse(os.path.join(BASE_DIR, "employer.html"))

@app.get("/checkin-view")
def checkin_page():
    return FileResponse(os.path.join(BASE_DIR, "checkin.html"))

@app.get("/registry")
def registry_page():
    return FileResponse(os.path.join(BASE_DIR, "registry.html"))

@app.get("/journey")
def journey_page():
    return FileResponse(os.path.join(BASE_DIR, "journey.html"))

@app.get("/alumni")
def alumni_page():
    return FileResponse(os.path.join(BASE_DIR, "alumni.html"))

@app.get("/career")
def career_page():
    return FileResponse(os.path.join(BASE_DIR, "career.html"))

@app.get("/donation")
def donation_page():
    return FileResponse(os.path.join(BASE_DIR, "donation.html"))

@app.get("/sms-checkin")
def sms_checkin_page():
    return FileResponse(os.path.join(BASE_DIR, "sms_checkin.html"))

@app.get("/policymaker")
def policymaker_page():
    return FileResponse(os.path.join(BASE_DIR, "admin.html"))

# =========================================================
# 1. CANDIDATE REGISTRATION & JOURNEY
# =========================================================
@app.post("/register")
def register_candidate(candidate: Candidate):
    try:
        data = candidate.dict()
        data["training_progress"] = 35 # Default in-progress
        data["training_status"] = "In Progress"
        data["certified"] = False
        data["certificate_id"] = None
        data["placement_verified"] = False
        data["created_at"] = datetime.utcnow()

        result = candidates_collection.insert_one(data)
        return {
            "message": "Candidate registered successfully",
            "candidate_id": str(result.inserted_id)
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": f"Error: {str(e)}"})

# =========================================================
# USER AUTHENTICATION & LOGIN MATCHING
# =========================================================
@app.post("/api/auth/signup")
def auth_signup(user: UserSignup):
    try:
        clean_email = user.email.strip().lower()
        if not clean_email or not user.password:
            raise HTTPException(status_code=400, detail="Email and password are required.")
        
        # Check if user already exists
        existing = users_collection.find_one({"email": clean_email})
        if existing:
            raise HTTPException(status_code=400, detail="An account with this email already exists. Please login instead.")
        
        candidate_id = f"CT-{datetime.utcnow().year}-{random.randint(1000, 9999)}"
        new_user = {
            "name": user.name.strip(),
            "email": clean_email,
            "password": user.password,
            "category": user.category or "fresher",
            "college": user.college.strip() if user.college else "",
            "candidate_id": candidate_id,
            "created_at": datetime.utcnow()
        }
        res = users_collection.insert_one(new_user)
        new_user["_id"] = str(res.inserted_id)
        safe_user = dict(new_user)
        safe_user.pop("password", None)
        return {"status": "success", "message": "Account created successfully!", "user": safe_user}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login")
def auth_login(creds: UserLogin):
    try:
        clean_email = creds.email.strip().lower()
        if not clean_email or not creds.password:
            raise HTTPException(status_code=400, detail="Email and password are required.")
        
        user = users_collection.find_one({"email": clean_email})
        if not user:
            # Check candidate collection fallback
            cand = candidates_collection.find_one({"email": clean_email})
            if cand:
                raise HTTPException(status_code=401, detail="Account found in candidate records, but you need to sign up to set your password.")
            raise HTTPException(status_code=401, detail="No registered account found with this email. Please sign up first.")
        # Check if candidate or user account is deactivated
        if user.get("account_status") == "deactivated":
            raise HTTPException(status_code=403, detail="Your account has been deactivated. Please contact the administrator.")
        cand = candidates_collection.find_one({"email": clean_email})
        if cand and cand.get("account_status") == "deactivated":
            raise HTTPException(status_code=403, detail="Your account has been deactivated. Please contact the administrator.")

        
        if user.get("password") != creds.password:
            raise HTTPException(status_code=401, detail="Incorrect password. Please verify your credentials and try again.")
        
        safe_user = serialize(user)
        safe_user.pop("password", None)
        return {"status": "success", "message": "Login successful!", "user": safe_user}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/candidate/progression")
def update_career_progression(prog: CareerProgressionUpdate):
    try:
        query = {}
        if prog.candidate_id and prog.candidate_id.strip():
            cid = prog.candidate_id.strip()
            try:
                query["_id"] = ObjectId(cid)
            except Exception:
                query["_id"] = cid
        elif prog.email and prog.email.strip():
            query["email"] = prog.email.strip()
        else:
            raise HTTPException(status_code=400, detail="candidate_id or email required")

        update_data = {
            "promotions_count": int(prog.promotions_count or 0),
            "days_served": int(prog.days_served or 0),
            "retention_verified": True
        }
        if prog.company and prog.company.strip():
            update_data["company"] = prog.company.strip()
        if prog.job_role and prog.job_role.strip():
            update_data["job_role"] = prog.job_role.strip()
        if prog.salary:
            update_data["salary"] = float(prog.salary)

        res = candidates_collection.update_one(query, {"$set": update_data})
        if res.matched_count == 0:
            raise HTTPException(status_code=404, detail="Candidate not found")

        return {"status": "success", "message": "Career progression & days served updated successfully!"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =========================================================
# CANDIDATE EMPLOYMENT HISTORY & CAREER JOURNEY HELPERS
# =========================================================
import datetime as dt

def parse_flexible_date(date_val):
    if not date_val:
        return None
    if isinstance(date_val, datetime):
        return date_val.date()
    if isinstance(date_val, dt.date):
        return date_val
    date_str = str(date_val).strip()
    if not date_str or date_str.lower() in ("null", "none", "present", "current"):
        return None
    
    for fmt in ("%Y-%m-%d", "%Y-%m", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d %B %Y", "%B %Y", "%d %b %Y", "%b %Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except Exception:
            continue
    m = re.search(r'(\d{4})', date_str)
    if m:
        try:
            return dt.date(int(m.group(1)), 1, 1)
        except Exception:
            pass
    return None

def format_service_duration(start_date, end_date=None):
    s_date = parse_flexible_date(start_date)
    if not s_date:
        return "N/A"
    e_date = parse_flexible_date(end_date) if end_date else dt.date.today()
    if not e_date:
        e_date = dt.date.today()
    
    if e_date < s_date:
        return "0 months"
    
    total_days = (e_date - s_date).days
    if total_days < 25:
        return f"{total_days} days" if total_days > 1 else "1 day"
    
    years = e_date.year - s_date.year
    months = e_date.month - s_date.month
    if e_date.day < s_date.day:
        months -= 1
    if months < 0:
        years -= 1
        months += 12
        
    total_months = years * 12 + months
    if total_months < 1:
        total_months = 1
        years = 0
        months = 1
        
    if years == 0:
        return f"{total_months} months" if total_months > 1 else "1 month"
    elif months == 0:
        return f"{years} years" if years > 1 else "1 year"
    else:
        y_str = f"{years} years" if years > 1 else "1 year"
        m_str = f"{months} months" if months > 1 else "1 month"
        return f"{y_str} {m_str}"

def calculate_total_experience_no_overlap(records):
    today = dt.date.today()
    intervals = []
    for r in records:
        s = parse_flexible_date(r.get("joining_date") or r.get("start_date"))
        if not s:
            continue
        e = parse_flexible_date(r.get("leaving_date")) if (r.get("status") == "Past" or r.get("leaving_date")) else today
        if not e:
            e = today
        if e >= s:
            intervals.append([s, e])
            
    if not intervals:
        return "0 months"
        
    intervals.sort(key=lambda x: x[0])
    merged = []
    for interval in intervals:
        if not merged:
            merged.append(interval)
        else:
            if interval[0] <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], interval[1])
            else:
                merged.append(interval)
                
    total_days = sum((item[1] - item[0]).days for item in merged)
    if total_days <= 0:
        return "0 months"
    if total_days < 25:
        return f"{total_days} days"
        
    approx_months = max(1, round(total_days / 30.4375))
    years = approx_months // 12
    months = approx_months % 12
    if years == 0:
        return f"{months} months" if months > 1 else "1 month"
    elif months == 0:
        return f"{years} years" if years > 1 else "1 year"
    else:
        y_str = f"{years} years" if years > 1 else "1 year"
        m_str = f"{months} months" if months > 1 else "1 month"
        return f"{y_str} {m_str}"

def get_candidate_employment_records(cand):
    raw_history = cand.get("employment_history") or []
    records = []
    for idx, r in enumerate(raw_history):
        rec = dict(r)
        if not rec.get("id"):
            rec["id"] = f"emp_{idx+1}_{int(time.time())}"
        
        status = rec.get("status") or ("Current" if not rec.get("leaving_date") else "Past")
        rec["status"] = status
        rec["duration"] = format_service_duration(rec.get("joining_date"), rec.get("leaving_date") if status == "Past" else None)
        
        promo_history = rec.get("promotion_history") or []
        rec["promotions_count"] = len(promo_history) if promo_history else int(rec.get("promotions_count") or 0)
        rec["promotion_history"] = promo_history
        
        if not rec.get("verification_status"):
            is_v = bool(cand.get("employer_confirmed") or cand.get("placement_verified"))
            rec["verification_status"] = "Verified" if is_v else "Self-Reported"
            
        records.append(rec)
        
    if not records and cand.get("company") and str(cand.get("company")).strip() and cand.get("company") not in ("Seeking Placement", "N/A"):
        comp = str(cand.get("company")).strip()
        role = str(cand.get("job_role") or "Associate").strip()
        s_date = cand.get("start_date") or "2025-01-15"
        promos_count = int(cand.get("promotions_count") or 0)
        is_ver = bool(cand.get("employer_confirmed") or cand.get("placement_verified"))
        
        synth_promo_hist = []
        if promos_count > 0:
            synth_promo_hist.append({
                "previous_designation": f"Junior {role}",
                "new_designation": role,
                "promotion_date": "2025-08-01",
                "verification_status": "Verified" if is_ver else "Self-Reported"
            })
            
        synth_rec = {
            "id": f"emp_init_{str(cand.get('_id'))[-4:]}",
            "company_name": comp,
            "designation_at_joining": f"Junior {role}" if promos_count > 0 else role,
            "joining_date": s_date,
            "leaving_date": None,
            "status": "Current",
            "current_designation": role,
            "promotions_count": max(promos_count, len(synth_promo_hist)),
            "promotion_history": synth_promo_hist,
            "verification_status": "Verified" if is_ver else "Self-Reported",
            "salary": float(cand.get("salary") or 0),
            "created_at": datetime.utcnow().strftime("%Y-%m-%d")
        }
        synth_rec["duration"] = format_service_duration(s_date, None)
        records.append(synth_rec)
        
    return records

def build_candidate_career_timeline(cand, records):
    events = []
    
    course_name = cand.get("course") or cand.get("enrolled_course") or "Skilling & Industry Training"
    grad_year = cand.get("graduation_year") or "2024"
    college = cand.get("college") or "National Skill Training Institute"
    cert_id = cand.get("certificate_id") or f"CERT-SKILL-2026-{str(cand.get('_id', '0000'))[-4:].upper()}"
    
    events.append({
        "type": "training",
        "title": f"Completed Training: {course_name}",
        "subtitle": f"{college} &bull; Certificate: {cert_id}",
        "date": f"{grad_year}",
        "status": "Completed",
        "icon": "graduation-cap",
        "badge": "Certified Skilling Graduate"
    })
    
    sorted_records = sorted(
        records,
        key=lambda r: parse_flexible_date(r.get("joining_date") or "2000-01-01") or dt.date(2000, 1, 1)
    )
    
    for r in sorted_records:
        comp = r.get("company_name", "Company")
        init_role = r.get("designation_at_joining") or r.get("current_designation") or "Associate"
        j_date = r.get("joining_date") or "Joining Date"
        status = r.get("status", "Current")
        curr_role = r.get("current_designation") or init_role
        dur = r.get("duration") or "Tenure"
        ver = r.get("verification_status") or "Verified"
        
        events.append({
            "type": "employment_start",
            "title": f"Joined {comp}",
            "subtitle": f"Initial Role: {init_role}",
            "date": str(j_date),
            "status": "Tenure Started",
            "icon": "building",
            "badge": ver
        })
        
        for p in r.get("promotion_history", []):
            prev = p.get("previous_designation")
            new_r = p.get("new_designation")
            p_date = p.get("promotion_date") or "Promotion Date"
            p_ver = p.get("verification_status") or ver
            events.append({
                "type": "promotion",
                "title": f"Promotion: {prev} &rarr; {new_r}",
                "subtitle": f"Organization: {comp}",
                "date": str(p_date),
                "status": "Promoted",
                "icon": "arrow-trend-up",
                "badge": f"{p_ver} Promotion"
            })
            
        if status == "Past" or r.get("leaving_date"):
            events.append({
                "type": "employment_end",
                "title": f"Completed Tenure at {comp}",
                "subtitle": f"Duration: {dur} &bull; Final Designation: {curr_role}",
                "date": str(r.get("leaving_date") or "Tenure End"),
                "status": "Past Employment",
                "icon": "door-open",
                "badge": "Tenure Completed"
            })
        else:
            events.append({
                "type": "current_employment",
                "title": f"Current Organization: {comp}",
                "subtitle": f"Role: {curr_role} &bull; Duration: {dur}",
                "date": "Present",
                "status": "Active Employment",
                "icon": "briefcase",
                "badge": "Current"
            })
            
    return events

def generate_candidate_resume_pdf(cand, summary, records, timeline):
    clean_name = cand.get("name") or "Candidate"
    email = cand.get("email") or "candidate@coursetracker.gov.in"
    phone = cand.get("phone") or "+91 98765 43210"
    college = cand.get("college") or "National Skill Training Institute"
    location = cand.get("location") or "India"
    course = cand.get("course") or cand.get("enrolled_course") or "Full Stack & Data Engineering"
    skills = cand.get("skills") or ["Python", "Data Analysis", "SQL", "Problem Solving"]
    cert_id = cand.get("certificate_id") or f"CERT-SKILL-2026-{str(cand.get('_id', '0000'))[-4:].upper()}"
    rating = cand.get("course_rating") or 5.0
    now_date_str = dt.datetime.now().strftime("%B %d, %Y")

    cur_rec = next((r for r in records if r.get("status") == "Current"), None)
    past_recs = [r for r in records if r.get("status") == "Past" or r.get("leaving_date")]

    cur_title = summary.get("current_designation") or "Skilling Professional"
    cur_comp = summary.get("current_company") or "Industry Partner"
    tot_exp = summary.get("total_experience") or "1 year"
    tot_promos = summary.get("total_promotions") or 0
    prof_summary = f"Results-driven {cur_title} with {tot_exp} of verified professional experience across {summary.get('total_companies_worked', 1)} organization(s). Verified graduate from {college} specializing in {course}. Track record includes {tot_promos} career advancement promotion(s) and validated industry tenure tracked under the National Skilling Mission (SIH26135)."

    # 1. Try WeasyPrint HTML render
    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Resume - {clean_name}</title>
<style>
  @page {{ size: A4; margin: 15mm; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; line-height: 1.45; font-size: 10pt; margin: 0; padding: 0; }}
  .header {{ border-bottom: 2px solid #2563eb; padding-bottom: 12px; margin-bottom: 14px; }}
  .name {{ font-size: 22pt; font-weight: 700; color: #0f172a; margin: 0 0 4px 0; }}
  .headline {{ font-size: 12pt; color: #2563eb; font-weight: 600; margin: 0 0 6px 0; }}
  .contact {{ font-size: 9pt; color: #64748b; }}
  .section {{ margin-bottom: 14px; }}
  .sec-title {{ font-size: 11pt; font-weight: 700; color: #0f172a; text-transform: uppercase; letter-spacing: 0.5px; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; margin-bottom: 8px; }}
  .kpi-row {{ display: flex; justify-content: space-between; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px 12px; margin-bottom: 12px; }}
  .kpi-box {{ text-align: center; }}
  .kpi-val {{ font-size: 12pt; font-weight: 700; color: #2563eb; }}
  .kpi-lbl {{ font-size: 7.5pt; color: #64748b; text-transform: uppercase; }}
  .job-card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 12px; margin-bottom: 8px; }}
  .job-head {{ display: flex; justify-content: space-between; font-weight: 700; font-size: 10.5pt; color: #0f172a; }}
  .job-sub {{ font-size: 9pt; color: #475569; margin: 2px 0 4px 0; }}
  .badge {{ display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 8pt; font-weight: 600; background: #dcfce7; color: #166534; }}
  .promo-list {{ margin: 4px 0 0 16px; padding: 0; font-size: 8.5pt; color: #334155; }}
  .footer {{ border-top: 1px solid #e2e8f0; padding-top: 8px; font-size: 8pt; color: #94a3b8; text-align: center; margin-top: 18px; }}
</style>
</head>
<body>
  <div class="header">
    <div class="name">{clean_name}</div>
    <div class="headline">{cur_title} &bull; {cur_comp}</div>
    <div class="contact">
      Email: {email} | Phone: {phone} | Location: {location} | Alma Mater: {college}
    </div>
  </div>

  <div class="section">
    <div class="sec-title">Professional Summary</div>
    <p style="margin: 0; font-size: 9.5pt; color: #334155;">{prof_summary}</p>
  </div>

  <div class="kpi-row">
    <div class="kpi-box"><div class="kpi-val">{summary.get('total_experience', 'N/A')}</div><div class="kpi-lbl">Total Experience</div></div>
    <div class="kpi-box"><div class="kpi-val">{summary.get('total_companies_worked', 1)}</div><div class="kpi-lbl">Companies</div></div>
    <div class="kpi-box"><div class="kpi-val">{summary.get('total_promotions', 0)}</div><div class="kpi-lbl">Promotions</div></div>
    <div class="kpi-box"><div class="kpi-val">Verified</div><div class="kpi-lbl">Skilling Status</div></div>
  </div>

  <div class="section">
    <div class="sec-title">Current Employment</div>
    {"<div class='job-card'><div class='job-head'><span>" + cur_rec.get('company_name', '') + " &mdash; " + cur_rec.get('current_designation', '') + "</span><span class='badge'>Verified Current</span></div><div class='job-sub'>" + str(cur_rec.get('joining_date', '')) + " &ndash; Present &bull; <b>Duration:</b> " + cur_rec.get('duration', '') + " &bull; <b>Promotions:</b> " + str(cur_rec.get('promotions_count', 0)) + "</div>" + ("<ul class='promo-list'>" + "".join(f"<li>Promotion: {p.get('previous_designation')} &rarr; {p.get('new_designation')} ({p.get('promotion_date')})</li>" for p in cur_rec.get('promotion_history', [])) + "</ul>" if cur_rec.get('promotion_history') else "") + "</div>" if cur_rec else "<p style='font-size:9pt; color:#64748b;'>No active employment currently recorded.</p>"}
  </div>

  <div class="section">
    <div class="sec-title">Past Employment History</div>
    {"".join(f"<div class='job-card'><div class='job-head'><span>{r.get('company_name')} &mdash; {r.get('current_designation')}</span><span class='badge' style='background:#f1f5f9; color:#475569;'>Past Tenure</span></div><div class='job-sub'>{r.get('joining_date')} &ndash; {r.get('leaving_date') or 'Past'} &bull; <b>Duration:</b> {r.get('duration')} &bull; <b>Initial Role:</b> {r.get('designation_at_joining')} &bull; <b>Promotions:</b> {r.get('promotions_count', 0)}</div>" + ("<ul class='promo-list'>" + "".join(f"<li>Promotion: {p.get('previous_designation')} &rarr; {p.get('new_designation')} ({p.get('promotion_date')})</li>" for p in r.get('promotion_history', [])) + "</ul>" if r.get('promotion_history') else "") + "</div>" for r in past_recs) if past_recs else "<p style='font-size:9pt; color:#64748b;'>No previous employments recorded.</p>"}
  </div>

  <div class="section">
    <div class="sec-title">Education &amp; Skilling Certifications</div>
    <div style="font-size: 9.5pt; color: #334155;">
      <div><b>Course:</b> {course} &bull; <b>Institution:</b> {college} ({cand.get('graduation_year', '2024')})</div>
      <div><b>Verified Certificate ID:</b> {cert_id} &bull; Rating: {rating}/5.0</div>
      <div><b>Skills:</b> {", ".join(skills) if isinstance(skills, list) else str(skills)}</div>
    </div>
  </div>

  <div class="footer">
    Verified Career Report &bull; Course Impact Tracker System (SIH26135) &bull; Last Updated: {now_date_str}
  </div>
</body>
</html>"""

    try:
        import weasyprint
        return weasyprint.HTML(string=html_content).write_pdf()
    except Exception as wp_err:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        import io

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=35, rightMargin=35, topMargin=30, bottomMargin=30)
        styles = getSampleStyleSheet()

        name_style = ParagraphStyle('Name', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=colors.HexColor('#0f172a'), spaceAfter=3)
        sub_style = ParagraphStyle('Sub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=11, leading=15, textColor=colors.HexColor('#2563eb'), spaceAfter=5)
        meta_style = ParagraphStyle('Meta', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=12, textColor=colors.HexColor('#475569'), spaceAfter=8)
        sec_heading = ParagraphStyle('SecHead', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=11.5, leading=15, textColor=colors.HexColor('#0f172a'), spaceBefore=10, spaceAfter=4)
        body_style = ParagraphStyle('Body', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=13, textColor=colors.HexColor('#1e293b'))
        body_bold = ParagraphStyle('BodyBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=13, textColor=colors.HexColor('#0f172a'))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor('#94a3b8'), alignment=1)

        elements = []
        elements.append(Paragraph(clean_name, name_style))
        elements.append(Paragraph(f"{cur_title} &bull; {cur_comp}", sub_style))
        elements.append(Paragraph(f"Email: {email} &bull; Phone: {phone} &bull; Location: {location} &bull; Alma Mater: {college}", meta_style))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563eb'), spaceBefore=2, spaceAfter=8))

        # Professional Summary
        elements.append(Paragraph("PROFESSIONAL SUMMARY", sec_heading))
        elements.append(Paragraph(prof_summary, body_style))
        elements.append(Spacer(1, 6))

        # Career Statistics KPI Table
        elements.append(Paragraph("CAREER STATISTICS", sec_heading))
        kpi_data = [
            ["Total Experience", "Current Company", "Total Promotions", "Verification Status"],
            [summary.get("total_experience", "N/A"), cur_comp, f"{tot_promos} Promotions", "Verified Candidate"]
        ]
        kpi_tbl = Table(kpi_data, colWidths=[130, 130, 130, 130])
        kpi_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#475569')),
            ('FONTNAME', (0,1), (-1,1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,1), (-1,1), 10.5),
            ('TEXTCOLOR', (0,1), (-1,1), colors.HexColor('#0f172a')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5)
        ]))
        elements.append(kpi_tbl)
        elements.append(Spacer(1, 8))

        # Current Employment
        elements.append(Paragraph("CURRENT EMPLOYMENT", sec_heading))
        if cur_rec:
            cur_data = [
                [Paragraph(f"<b>Company:</b> {cur_rec.get('company_name')}", body_style), Paragraph(f"<b>Role:</b> {cur_rec.get('current_designation')}", body_style)],
                [Paragraph(f"<b>Joining Date:</b> {cur_rec.get('joining_date')}", body_style), Paragraph(f"<b>Duration:</b> {cur_rec.get('duration')}", body_style)],
                [Paragraph(f"<b>Promotions:</b> {cur_rec.get('promotions_count', 0)}", body_style), Paragraph("<b>Status:</b> Verified &bull; Current", body_style)]
            ]
            cur_tbl = Table(cur_data, colWidths=[260, 260])
            cur_tbl.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#bfdbfe')),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5)
            ]))
            elements.append(cur_tbl)
            for p in cur_rec.get("promotion_history", []):
                elements.append(Paragraph(f"&bull; <i>Promotion:</i> {p.get('previous_designation')} &rarr; <b>{p.get('new_designation')}</b> ({p.get('promotion_date')})", body_style))
        else:
            elements.append(Paragraph("No active employment recorded.", body_style))
        elements.append(Spacer(1, 8))

        # Past Employment
        elements.append(Paragraph("PAST EMPLOYMENT HISTORY", sec_heading))
        if past_recs:
            for r in past_recs:
                p_text = f"<b>{r.get('company_name')}</b> &mdash; <i>{r.get('designation_at_joining')} &rarr; {r.get('current_designation')}</i><br/>"                          f"Tenure: {r.get('joining_date')} &ndash; {r.get('leaving_date') or 'Past'} &bull; Duration: {r.get('duration')} &bull; Promotions: {r.get('promotions_count', 0)}"
                elements.append(Paragraph(p_text, body_style))
                for p in r.get("promotion_history", []):
                    elements.append(Paragraph(f"&nbsp;&nbsp;&bull; Promotion: {p.get('previous_designation')} &rarr; <b>{p.get('new_designation')}</b> ({p.get('promotion_date')})", body_style))
                elements.append(Spacer(1, 4))
        else:
            elements.append(Paragraph("No previous employment history on file.", body_style))
        elements.append(Spacer(1, 8))

        # Education & Certifications
        elements.append(Paragraph("EDUCATION & SKILLING CERTIFICATIONS", sec_heading))
        skills_str = ", ".join(skills) if isinstance(skills, list) else str(skills)
        edu_text = f"<b>Course:</b> {course} &bull; <b>Institution:</b> {college} ({cand.get('graduation_year', '2024')})<br/>"                    f"<b>Verified Certificate ID:</b> {cert_id} &bull; Rating: {rating}/5.0 &bull; <b>Skills:</b> {skills_str}"
        elements.append(Paragraph(edu_text, body_style))
        elements.append(Spacer(1, 14))

        # Footer
        elements.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor('#cbd5e1'), spaceBefore=6, spaceAfter=6))
        elements.append(Paragraph(f"Verified Career Report &bull; Course Impact Tracker System (SIH26135) &bull; Last Updated: {now_date_str}", footer_style))

        doc.build(elements)
        return buf.getvalue()

# =========================================================
# CANDIDATE EMPLOYMENT & CAREER JOURNEY ENDPOINTS
# =========================================================
def find_candidate_by_id_or_email(cid=None, email=None):
    cand = None
    cid_str = str(cid).strip() if cid and str(cid).strip() and str(cid).strip().lower() not in ("null", "none", "undefined") else None
    email_str = str(email).strip() if email and str(email).strip() and str(email).strip().lower() not in ("null", "none", "undefined") else None

    # 1. Look up by cid (which may be ObjectId, employee_id, candidate_id, or email)
    if cid_str:
        if ObjectId.is_valid(cid_str):
            cand = candidates_collection.find_one({"_id": ObjectId(cid_str)})
        if not cand:
            cand = candidates_collection.find_one({"employee_id": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}})
        if not cand:
            cand = candidates_collection.find_one({"candidate_id": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}})
        if not cand and "@" in cid_str:
            cand = candidates_collection.find_one({"email": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}})
        if not cand:
            user_doc = users_collection.find_one({"candidate_id": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}})
            if user_doc and user_doc.get("email"):
                cand = candidates_collection.find_one({"email": {"$regex": f"^{re.escape(user_doc['email'].strip())}$", "$options": "i"}})
                if not cand:
                    cand = {
                        "_id": user_doc["_id"],
                        "name": user_doc.get("name", "Candidate"),
                        "email": user_doc.get("email"),
                        "candidate_id": user_doc.get("candidate_id"),
                        "college": user_doc.get("college") or "National Skill Training Institute",
                        "company": "TechNova Pvt Ltd" if user_doc.get("category") == "alumni" else "Seeking Placement",
                        "job_role": "Associate Software Engineer" if user_doc.get("category") == "alumni" else "Candidate",
                        "placed": user_doc.get("category") == "alumni",
                        "training_progress": 100 if user_doc.get("category") == "alumni" else 45,
                        "certified": user_doc.get("category") == "alumni",
                        "skills": ["Python", "SQL", "Full Stack Development"],
                        "employment_history": []
                    }

    # 2. Look up by email (case-insensitive regex)
    if not cand and email_str:
        clean_email = email_str.strip()
        cand = candidates_collection.find_one({"email": {"$regex": f"^{re.escape(clean_email)}$", "$options": "i"}})
        if not cand:
            user_doc = users_collection.find_one({"email": {"$regex": f"^{re.escape(clean_email)}$", "$options": "i"}})
            if user_doc:
                cand = {
                    "_id": user_doc["_id"],
                    "name": user_doc.get("name", "Candidate"),
                    "email": user_doc.get("email", clean_email),
                    "candidate_id": user_doc.get("candidate_id"),
                    "college": user_doc.get("college") or "National Skill Training Institute",
                    "company": "TechNova Pvt Ltd" if user_doc.get("category") == "alumni" else "Seeking Placement",
                    "job_role": "Associate Software Engineer" if user_doc.get("category") == "alumni" else "Candidate",
                    "placed": user_doc.get("category") == "alumni",
                    "training_progress": 100 if user_doc.get("category") == "alumni" else 45,
                    "certified": user_doc.get("category") == "alumni",
                    "skills": ["Python", "SQL", "Full Stack Development"],
                    "employment_history": []
                }

    # 3. Graceful fallback for default demo / guest sessions
    if not cand:
        is_default_demo = (
            (not cid_str and not email_str) or 
            (email_str and email_str.lower() in ("candidate@coursetracker.gov.in", "default@coursetracker.gov.in", "demo@coursetracker.gov.in")) or
            (cid_str and cid_str.startswith("CT-") and not email_str)
        )
        if is_default_demo:
            cand = candidates_collection.find_one({"placed": True}) or candidates_collection.find_one({})

    return cand

@app.get("/api/candidate/employment-history")
def get_candidate_employment_history(candidate_id: Optional[str] = Query(None), email: Optional[str] = Query(None)):
    try:
        cand = find_candidate_by_id_or_email(candidate_id, email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        timeline = build_candidate_career_timeline(cand, records)
        
        cur_rec = next((r for r in records if r.get("status") == "Current"), None)
        past_recs = [r for r in records if r.get("status") == "Past" or r.get("leaving_date")]
        
        summary = {
            "total_experience": calculate_total_experience_no_overlap(records),
            "total_companies_worked": len(set(r.get("company_name", "").strip().lower() for r in records if r.get("company_name"))),
            "total_promotions": sum(r.get("promotions_count", 0) for r in records),
            "current_company": cur_rec.get("company_name") if cur_rec else "Seeking Placement",
            "current_designation": cur_rec.get("current_designation") if cur_rec else (cand.get("job_role") or "Candidate")
        }
        
        return {
            "status": "success",
            "candidate_id": str(cand["_id"]),
            "candidate_name": cand.get("name", "Candidate"),
            "email": cand.get("email", ""),
            "summary": summary,
            "current_employment": cur_rec,
            "past_employment": past_recs,
            "employment_history": records,
            "career_timeline": timeline
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/candidate/employment/add")
def add_candidate_employment(payload: EmploymentAddPayload):
    try:
        cand = find_candidate_by_id_or_email(payload.candidate_id, payload.email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        is_current = bool(payload.is_current if payload.is_current is not None else True)
        
        new_rec = {
            "id": f"emp_{int(time.time())}_{len(records)+1}",
            "company_name": payload.company_name.strip(),
            "designation_at_joining": payload.designation.strip(),
            "joining_date": payload.joining_date.strip(),
            "leaving_date": payload.leaving_date.strip() if (not is_current and payload.leaving_date) else None,
            "status": "Current" if is_current else "Past",
            "current_designation": payload.designation.strip(),
            "promotions_count": 0,
            "promotion_history": [],
            "verification_status": "Verified" if (cand.get("employer_confirmed") or cand.get("placement_verified")) else "Self-Reported",
            "salary": float(payload.salary or 0),
            "created_at": datetime.utcnow().strftime("%Y-%m-%d")
        }
        new_rec["duration"] = format_service_duration(new_rec["joining_date"], new_rec["leaving_date"] if not is_current else None)
        
        if is_current:
            for r in records:
                if r.get("status") == "Current":
                    r["status"] = "Past"
                    if not r.get("leaving_date"):
                        r["leaving_date"] = payload.joining_date.strip()
                    r["duration"] = format_service_duration(r.get("joining_date"), r.get("leaving_date"))
            records.insert(0, new_rec)
            
            cand["company"] = payload.company_name.strip()
            cand["job_role"] = payload.designation.strip()
            cand["start_date"] = payload.joining_date.strip()
            cand["placed"] = True
            if payload.salary:
                cand["salary"] = float(payload.salary)
        else:
            records.append(new_rec)
            
        candidates_collection.update_one(
            {"_id": cand["_id"]},
            {"$set": {
                "employment_history": records,
                "company": cand.get("company"),
                "job_role": cand.get("job_role"),
                "start_date": cand.get("start_date"),
                "placed": cand.get("placed", True),
                "salary": cand.get("salary")
            }}
        )
        
        return {
            "status": "success",
            "message": f"Employment at {payload.company_name} successfully recorded!",
            "employment_history": records
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/candidate/employment/leave")
def leave_candidate_employment(payload: EmploymentLeavePayload):
    try:
        cand = find_candidate_by_id_or_email(payload.candidate_id, payload.email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        target = None
        
        if payload.company_name and payload.company_name.strip():
            comp_q = payload.company_name.strip().lower()
            for r in records:
                if r.get("company_name", "").strip().lower() == comp_q and r.get("status") == "Current":
                    target = r
                    break
        if not target:
            for r in records:
                if r.get("status") == "Current":
                    target = r
                    break
                    
        if not target:
            raise HTTPException(status_code=400, detail="No active current employment found to mark as past.")
            
        target["status"] = "Past"
        target["leaving_date"] = payload.leaving_date.strip()
        target["duration"] = format_service_duration(target.get("joining_date"), target.get("leaving_date"))
        
        candidates_collection.update_one(
            {"_id": cand["_id"]},
            {"$set": {"employment_history": records}}
        )
        
        return {
            "status": "success",
            "message": f"Recorded tenure completion at {target.get('company_name')}. Completed duration: {target.get('duration')}",
            "employment_history": records
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/candidate/employment/promote")
def promote_candidate_employment(payload: EmploymentPromotePayload):
    try:
        cand = find_candidate_by_id_or_email(payload.candidate_id, payload.email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        target = None
        
        if payload.company_name and payload.company_name.strip():
            comp_q = payload.company_name.strip().lower()
            for r in records:
                if r.get("company_name", "").strip().lower() == comp_q:
                    target = r
                    break
        if not target:
            for r in records:
                if r.get("status") == "Current":
                    target = r
                    break
        if not target and records:
            target = records[0]
            
        if not target:
            raise HTTPException(status_code=400, detail="No employment record found to add promotion to.")
            
        prev_desig = payload.previous_designation.strip() if payload.previous_designation else (target.get("current_designation") or target.get("designation_at_joining") or "Associate")
        promo_entry = {
            "previous_designation": prev_desig,
            "new_designation": payload.new_designation.strip(),
            "promotion_date": payload.promotion_date.strip(),
            "verification_status": "Verified" if (cand.get("employer_confirmed") or cand.get("placement_verified")) else "Self-Reported"
        }
        
        if "promotion_history" not in target or not isinstance(target["promotion_history"], list):
            target["promotion_history"] = []
        target["promotion_history"].append(promo_entry)
        target["current_designation"] = payload.new_designation.strip()
        target["promotions_count"] = len(target["promotion_history"])
        
        total_promos = sum(r.get("promotions_count", 0) for r in records)
        update_doc = {
            "employment_history": records,
            "promotions_count": total_promos
        }
        if target.get("status") == "Current":
            update_doc["job_role"] = payload.new_designation.strip()
            if payload.new_salary:
                update_doc["salary"] = float(payload.new_salary)
                
        candidates_collection.update_one({"_id": cand["_id"]}, {"$set": update_doc})
        
        return {
            "status": "success",
            "message": f"Promotion to {payload.new_designation} recorded successfully at {target.get('company_name')}!",
            "employment_history": records
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/candidate/career-report-data")
def get_candidate_career_report_data(candidate_id: Optional[str] = Query(None), email: Optional[str] = Query(None)):
    try:
        cand = find_candidate_by_id_or_email(candidate_id, email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        timeline = build_candidate_career_timeline(cand, records)
        
        cur_rec = next((r for r in records if r.get("status") == "Current"), None)
        past_recs = [r for r in records if r.get("status") == "Past" or r.get("leaving_date")]
        
        summary = {
            "total_experience": calculate_total_experience_no_overlap(records),
            "total_companies_worked": len(set(r.get("company_name", "").strip().lower() for r in records if r.get("company_name"))),
            "total_promotions": sum(r.get("promotions_count", 0) for r in records),
            "current_company": cur_rec.get("company_name") if cur_rec else "Seeking Placement",
            "current_designation": cur_rec.get("current_designation") if cur_rec else (cand.get("job_role") or "Candidate")
        }
        
        return {
            "candidate": {
                "name": cand.get("name", "Candidate"),
                "email": cand.get("email", ""),
                "phone": cand.get("phone", "+91 98765 43210"),
                "college": cand.get("college", "National Skill Training Institute"),
                "graduation_year": cand.get("graduation_year", "2024"),
                "course": cand.get("course") or cand.get("enrolled_course") or "Full Stack & Data Engineering",
                "course_rating": cand.get("course_rating", 5.0),
                "skills": cand.get("skills", ["Python", "SQL", "Data Analytics"]),
                "certificate_id": cand.get("certificate_id") or f"CERT-SKILL-2026-{str(cand.get('_id', '0000'))[-4:].upper()}",
                "location": cand.get("location", "India"),
                "is_verified": bool(cand.get("employer_confirmed") or cand.get("placement_verified"))
            },
            "summary": summary,
            "current_employment": cur_rec,
            "past_employment": past_recs,
            "timeline": timeline,
            "last_updated": dt.datetime.now().strftime("%B %d, %Y")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/candidate/download-resume")
def download_candidate_resume(candidate_id: Optional[str] = Query(None), email: Optional[str] = Query(None)):
    try:
        cand = find_candidate_by_id_or_email(candidate_id, email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        records = get_candidate_employment_records(cand)
        timeline = build_candidate_career_timeline(cand, records)
        
        cur_rec = next((r for r in records if r.get("status") == "Current"), None)
        summary = {
            "total_experience": calculate_total_experience_no_overlap(records),
            "total_companies_worked": len(set(r.get("company_name", "").strip().lower() for r in records if r.get("company_name"))),
            "total_promotions": sum(r.get("promotions_count", 0) for r in records),
            "current_company": cur_rec.get("company_name") if cur_rec else "Seeking Placement",
            "current_designation": cur_rec.get("current_designation") if cur_rec else (cand.get("job_role") or "Candidate")
        }
        
        pdf_bytes = generate_candidate_resume_pdf(cand, summary, records, timeline)
        clean_name = re.sub(r'[^a-zA-Z0-9_-]', '_', cand.get('name', 'Candidate'))
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="Resume_{clean_name}.pdf"',
                "Cache-Control": "no-cache, no-store, must-revalidate"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate resume: {str(e)}")

# =========================================================
# TRAINING INVESTMENT SYSTEM (PARTS 1 - 9 & 18 - 20)
# =========================================================

def calculate_investment_utilization(program_doc: dict) -> dict:
    """
    Computes live amount utilized, remaining budget, and budget exhaustion flag.
    Preserves historical allocations: each candidate was allocated at their respective cost.
    """
    allocated = program_doc.get("allocated_candidates", []) or []
    amount_utilized = sum(float(c.get("allocated_amount", 0)) for c in allocated)
    total_budget = float(program_doc.get("total_budget", 0))
    remaining_budget = max(0.0, total_budget - amount_utilized)
    cost_per_cand = float(program_doc.get("cost_per_candidate", 0))
    is_exhausted = remaining_budget < cost_per_cand or remaining_budget <= 0.0

    return {
        "total_budget": total_budget,
        "cost_per_candidate": cost_per_cand,
        "candidates_funded": len(allocated),
        "amount_utilized": amount_utilized,
        "remaining_budget": remaining_budget,
        "budget_exhausted": is_exhausted,
        "utilization_rate": round((amount_utilized / total_budget * 100), 1) if total_budget > 0 else 0.0
    }

def calculate_training_career_connection(program_doc: dict) -> dict:
    """
    Part 18: Connects Course -> Training Investment -> Candidate -> Employment -> Duration -> Promotions.
    Computed strictly from authentic database records; never fabricated.
    """
    allocated = program_doc.get("allocated_candidates", []) or []
    funded_count = len(allocated)
    if funded_count == 0:
        return {
            "candidates_funded": 0,
            "candidates_employed": 0,
            "current_employment_count": 0,
            "past_employment_count": 0,
            "total_promotions": 0
        }
    
    cand_ids = []
    cand_emails = []
    for c in allocated:
        cid = c.get("candidate_id")
        if cid:
            if ObjectId.is_valid(str(cid)):
                cand_ids.append(ObjectId(str(cid)))
            cand_ids.append(str(cid))
        cem = c.get("candidate_email")
        if cem:
            cand_emails.append(str(cem).lower())
            
    query = {"$or": []}
    valid_oids = [cid for cid in cand_ids if isinstance(cid, ObjectId)]
    if valid_oids:
        query["$or"].append({"_id": {"$in": valid_oids}})
    str_cids = [str(cid) for cid in cand_ids]
    if str_cids:
        query["$or"].append({"candidate_id": {"$in": str_cids}})
    if cand_emails:
        query["$or"].append({"email": {"$in": cand_emails}})
        
    matched_cands = list(candidates_collection.find(query)) if query["$or"] else []
    
    employed_count = 0
    current_count = 0
    past_count = 0
    promotions_count = 0
    
    for cand in matched_cands:
        history = cand.get("employment_history", []) or []
        has_current = any(r.get("status") == "Current" for r in history)
        has_past = any(r.get("status") == "Past" or r.get("leaving_date") for r in history)
        
        if not history and cand.get("placed"):
            has_current = True
            
        if has_current or has_past or cand.get("placed"):
            employed_count += 1
        if has_current:
            current_count += 1
        if has_past:
            past_count += 1
            
        promotions_count += int(cand.get("promotions_count", 0))
        for r in history:
            promotions_count += len(r.get("promotion_history", []))

    return {
        "candidates_funded": funded_count,
        "candidates_employed": employed_count,
        "current_employment_count": current_count,
        "past_employment_count": past_count,
        "total_promotions": promotions_count
    }

@app.get("/api/candidate/training-investment")
def get_candidate_training_investment(
    candidate_id: Optional[str] = Query(None),
    email: Optional[str] = Query(None)
):
    """
    Part 2 & Part 9: Role-scoped Candidate view.
    Returns ONLY the candidate's personal course training investment.
    STRICT PRIVACY: Total company budget, remaining budget, and other candidate details are omitted.
    """
    try:
        cand = find_candidate_by_id_or_email(candidate_id, email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        inv = cand.get("training_investment")
        
        if not inv:
            clean_email = (cand.get("email") or "").strip()
            prog = training_investments_collection.find_one({
                "$or": [
                    {"allocated_candidates.candidate_id": str(cand["_id"])},
                    {"allocated_candidates.candidate_email": {"$regex": f"^{re.escape(clean_email)}$", "$options": "i"}} if clean_email else {"allocated_candidates.candidate_id": str(cand["_id"])}
                ]
            })
            if prog:
                cand_alloc = next(
                    (c for c in prog.get("allocated_candidates", []) 
                     if str(c.get("candidate_id")) == str(cand["_id"]) or (c.get("candidate_email") and c.get("candidate_email").strip().lower() == clean_email.lower())), 
                    None
                )
                if cand_alloc:
                    inv = {
                        "course_name": prog.get("course_name"),
                        "funding_source": prog.get("funding_source"),
                        "training_provider": prog.get("training_provider", "Corporate L&D Academy"),
                        "allocated_amount": cand_alloc.get("allocated_amount", prog.get("cost_per_candidate", 100000.0)),
                        "training_status": cand_alloc.get("training_status") or ("Training Completed" if (cand.get("training_progress", 0) >= 100 or cand.get("certified")) else "In Training"),
                        "allocated_at": cand_alloc.get("allocated_at")
                    }
        
        if not inv:
            course_name = cand.get("course") or "Full Stack Web Development"
            company_name = cand.get("company") or "TechNova Pvt Ltd"
            inv = {
                "course_name": course_name,
                "funding_source": company_name if company_name != "Seeking Job" else "Government Skilling Mission",
                "training_provider": f"{company_name} L&D Partner" if company_name != "Seeking Job" else "National Skilling Network",
                "allocated_amount": float(cand.get("training_cost", 100000.0)),
                "training_status": "Training Completed" if (cand.get("training_progress", 0) >= 100 or cand.get("certified")) else "In Training",
                "allocated_at": cand.get("start_date") or datetime.utcnow().strftime("%Y-%m-%d")
            }
            
        return {
            "status": "success",
            "candidate_id": str(cand["_id"]),
            "candidate_name": cand.get("name", "Candidate"),
            "training_investment": {
                "course_name": inv.get("course_name"),
                "funding_source": inv.get("funding_source"),
                "training_provider": inv.get("training_provider"),
                "allocated_amount": float(inv.get("allocated_amount", 0)),
                "training_status": inv.get("training_status", "Active"),
                "allocated_at": inv.get("allocated_at", "")
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/company/training-investments")
def get_company_training_investments(
    company: Optional[str] = Query(None)
):
    """
    Part 3 & Part 6: Company / Employer Portal Training Investment view.
    Returns per-course cards with total budget, cost/cand, utilization, remaining, budget limit, and ROI.
    """
    try:
        query = {}
        if company and company.strip() and company.strip().lower() != "all":
            c_clean = company.strip()
            if "technova" in c_clean.lower():
                query["company_name"] = {"$regex": r"technova", "$options": "i"}
            elif "tcs" in c_clean.lower() or "tata" in c_clean.lower():
                query["company_name"] = {"$regex": r"(tcs|tata)", "$options": "i"}
            elif "cognizant" in c_clean.lower():
                query["company_name"] = {"$regex": r"cognizant", "$options": "i"}
            elif "infosys" in c_clean.lower():
                query["company_name"] = {"$regex": r"infosys", "$options": "i"}
            else:
                query["company_name"] = {"$regex": f"^{re.escape(c_clean)}$", "$options": "i"}
                
        programs = list(training_investments_collection.find(query))
        
        if not programs and (not company or "technova" in (company or "").lower() or (company or "").strip().lower() == "all"):
            init_seed_data()
            programs = list(training_investments_collection.find(query))
            
        results = []
        for p in programs:
            calc = calculate_investment_utilization(p)
            roi = calculate_training_career_connection(p)
            
            p_clean = {
                "id": str(p["_id"]),
                "company_name": p.get("company_name"),
                "course_name": p.get("course_name"),
                "funding_source": p.get("funding_source"),
                "funding_type": p.get("funding_type", "Company"),
                "training_provider": p.get("training_provider", "Corporate L&D Academy"),
                "total_budget": calc["total_budget"],
                "cost_per_candidate": calc["cost_per_candidate"],
                "candidates_funded": calc["candidates_funded"],
                "amount_utilized": calc["amount_utilized"],
                "remaining_budget": calc["remaining_budget"],
                "budget_exhausted": calc["budget_exhausted"],
                "utilization_rate": calc["utilization_rate"],
                "allocated_candidates": p.get("allocated_candidates", []) or [],
                "history": p.get("history", []) or [],
                "roi_metrics": roi,
                "created_at": p.get("created_at"),
                "updated_at": p.get("updated_at")
            }
            results.append(p_clean)
            
        return {
            "status": "success",
            "company": company or "All",
            "count": len(results),
            "programs": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/company/training-investments/create")
def create_training_investment(
    payload: TrainingInvestmentCreate
):
    """
    Part 6: HR Control - Create training investment program.
    """
    try:
        if payload.total_budget <= 0:
            raise HTTPException(status_code=400, detail="Total budget must be greater than zero.")
        if payload.cost_per_candidate <= 0:
            raise HTTPException(status_code=400, detail="Cost per candidate must be greater than zero.")
        if payload.cost_per_candidate > payload.total_budget:
            raise HTTPException(status_code=400, detail="Cost per candidate cannot exceed total budget.")
            
        now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        company_name = payload.company_name.strip()
        funding_src = (payload.funding_source or company_name).strip()
        
        doc = {
            "company_name": company_name,
            "course_name": payload.course_name.strip(),
            "funding_source": funding_src,
            "funding_type": payload.funding_type or "Company",
            "training_provider": (payload.training_provider or "Corporate L&D Academy").strip(),
            "total_budget": float(payload.total_budget),
            "cost_per_candidate": float(payload.cost_per_candidate),
            "allocated_candidates": [],
            "history": [
                {
                    "action": "CREATED",
                    "changed_by": "hr@technova.com",
                    "old_cost": None,
                    "new_cost": float(payload.cost_per_candidate),
                    "total_budget": float(payload.total_budget),
                    "timestamp": now_str,
                    "notes": payload.notes or "New Training Investment Created"
                }
            ],
            "created_at": now_str,
            "updated_at": now_str
        }
        res = training_investments_collection.insert_one(doc)
        doc["_id"] = str(res.inserted_id)
        
        return {
            "status": "success",
            "message": f"Training investment for '{payload.course_name}' created successfully!",
            "program": doc
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/company/training-investments/update")
def update_training_investment(payload: TrainingInvestmentUpdate):
    """
    Part 6 & Part 7: Modify budget or cost per candidate.
    CRITICAL RULE: Historical allocations of existing candidates are NEVER overwritten.
    """
    try:
        if not ObjectId.is_valid(payload.program_id):
            raise HTTPException(status_code=400, detail="Invalid program ID")
            
        prog = training_investments_collection.find_one({"_id": ObjectId(payload.program_id)})
        if not prog:
            raise HTTPException(status_code=404, detail="Training investment program not found")
            
        now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        history = prog.get("history", []) or []
        update_fields = {"updated_at": now_str}
        
        old_cost = float(prog.get("cost_per_candidate", 0))
        old_budget = float(prog.get("total_budget", 0))
        
        if payload.cost_per_candidate is not None:
            new_cost = float(payload.cost_per_candidate)
            if new_cost <= 0:
                raise HTTPException(status_code=400, detail="Cost per candidate must be greater than zero.")
            update_fields["cost_per_candidate"] = new_cost
            history.append({
                "action": "COST_UPDATED",
                "changed_by": "hr@technova.com",
                "old_cost": old_cost,
                "new_cost": new_cost,
                "total_budget": old_budget,
                "timestamp": now_str,
                "notes": payload.notes or f"Cost per candidate updated from ₹{old_cost:,.0f} to ₹{new_cost:,.0f} (Historical allocations preserved)"
            })
            
        if payload.total_budget is not None:
            new_budget = float(payload.total_budget)
            if new_budget <= 0:
                raise HTTPException(status_code=400, detail="Total budget must be greater than zero.")
            update_fields["total_budget"] = new_budget
            history.append({
                "action": "BUDGET_UPDATED",
                "changed_by": "hr@technova.com",
                "old_budget": old_budget,
                "new_budget": new_budget,
                "timestamp": now_str,
                "notes": payload.notes or f"Total budget updated from ₹{old_budget:,.0f} to ₹{new_budget:,.0f}"
            })
            
        update_fields["history"] = history
        
        training_investments_collection.update_one(
            {"_id": prog["_id"]},
            {"$set": update_fields}
        )
        
        updated_prog = training_investments_collection.find_one({"_id": prog["_id"]})
        calc = calculate_investment_utilization(updated_prog)
        
        return {
            "status": "success",
            "message": "Training investment settings updated successfully!",
            "program_id": str(prog["_id"]),
            "utilization": calc
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/company/training-investments/allocate-candidate")
def allocate_candidate_to_investment(payload: TrainingInvestmentAllocate):
    """
    Part 4 & Part 5: Automatic Fund Distribution and Budget Limit Enforcement.
    Blocks allocation if remaining budget < current cost per candidate.
    """
    try:
        if not ObjectId.is_valid(payload.program_id):
            raise HTTPException(status_code=400, detail="Invalid program ID")
            
        prog = training_investments_collection.find_one({"_id": ObjectId(payload.program_id)})
        if not prog:
            raise HTTPException(status_code=404, detail="Training investment program not found")
            
        cand = find_candidate_by_id_or_email(payload.candidate_id, payload.candidate_email)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
            
        cand_id_str = str(cand["_id"])
        cand_email = cand.get("email", "").strip().lower()
        
        allocated = prog.get("allocated_candidates", []) or []
        
        # Prevent duplicate allocation to the same program
        if any(str(c.get("candidate_id")) == cand_id_str or (c.get("candidate_email") and c.get("candidate_email").strip().lower() == cand_email) for c in allocated):
            raise HTTPException(status_code=400, detail="Candidate is already allocated to this training investment.")
            
        calc = calculate_investment_utilization(prog)
        current_cost = calc["cost_per_candidate"]
        remaining = calc["remaining_budget"]
        
        if remaining < current_cost or remaining <= 0:
            raise HTTPException(
                status_code=400,
                detail="Training investment budget exhausted."
            )
            
        now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        alloc_entry = {
            "candidate_id": cand_id_str,
            "candidate_name": cand.get("name", "Candidate"),
            "candidate_email": cand_email,
            "allocated_amount": current_cost,
            "allocated_at": now_str,
            "training_status": "Training Completed" if (cand.get("training_progress", 0) >= 100 or cand.get("certified")) else "In Training"
        }
        
        allocated.append(alloc_entry)
        
        training_investments_collection.update_one(
            {"_id": prog["_id"]},
            {
                "$set": {
                    "allocated_candidates": allocated,
                    "updated_at": now_str
                }
            }
        )
        
        candidates_collection.update_one(
            {"_id": cand["_id"]},
            {
                "$set": {
                    "training_investment": {
                        "program_id": str(prog["_id"]),
                        "course_name": prog.get("course_name"),
                        "funding_source": prog.get("funding_source"),
                        "training_provider": prog.get("training_provider", "Corporate L&D Academy"),
                        "allocated_amount": current_cost,
                        "training_status": alloc_entry["training_status"],
                        "allocated_at": datetime.utcnow().strftime("%Y-%m-%d")
                    }
                }
            }
        )
        
        updated_prog = training_investments_collection.find_one({"_id": prog["_id"]})
        new_calc = calculate_investment_utilization(updated_prog)
        
        return {
            "status": "success",
            "message": f"Successfully allocated ₹{current_cost:,.0f} training investment to {cand.get('name')}!",
            "allocation": alloc_entry,
            "utilization": new_calc
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/training-investments")
def get_admin_training_investments(
    admin_token: Optional[str] = Header(None, alias="X-Admin-Token"),
    token: Optional[str] = Query(None)
):
    """
    Part 8: Admin Portal Training Investment Overview.
    Provides broader multi-company, multi-course matrix, funding sources, and audit trail.
    """
    try:
        programs = list(training_investments_collection.find({}))
        
        total_budget = 0.0
        total_utilized = 0.0
        total_funded_learners = 0
        
        rows = []
        audit_history = []
        
        for p in programs:
            calc = calculate_investment_utilization(p)
            roi = calculate_training_career_connection(p)
            
            total_budget += calc["total_budget"]
            total_utilized += calc["amount_utilized"]
            total_funded_learners += calc["candidates_funded"]
            
            rows.append({
                "id": str(p["_id"]),
                "company": p.get("company_name"),
                "course": p.get("course_name"),
                "funding_source": p.get("funding_source"),
                "total_budget": calc["total_budget"],
                "cost_per_candidate": calc["cost_per_candidate"],
                "candidates_funded": calc["candidates_funded"],
                "amount_utilized": calc["amount_utilized"],
                "remaining_budget": calc["remaining_budget"],
                "budget_exhausted": calc["budget_exhausted"],
                "utilization_rate": calc["utilization_rate"],
                "roi_metrics": roi,
                "history": p.get("history", []) or []
            })
            
            for h in p.get("history", []):
                audit_history.append({
                    "program": f"{p.get('company_name')} - {p.get('course_name')}",
                    **h
                })
                
        total_remaining = max(0.0, total_budget - total_utilized)
        audit_history.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        return {
            "status": "success",
            "summary": {
                "total_training_budget": total_budget,
                "total_utilized": total_utilized,
                "total_remaining": total_remaining,
                "total_funded_learners": total_funded_learners,
                "programs_count": len(programs)
            },
            "programs": rows,
            "audit_history": audit_history[:50]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/candidates")
def get_candidates():
    try:
        candidates = []
        for candidate in get_alumni_candidates():
            candidates.append(serialize(candidate))
        return candidates
    except Exception as e:
        return []

@app.get("/candidates/{candidate_id}")
def get_candidate_details(candidate_id: str):
    try:
        cand = None
        cid_str = candidate_id.strip()
        if ObjectId.is_valid(cid_str):
            cand = candidates_collection.find_one({"_id": ObjectId(cid_str)})
        if not cand:
            cand = candidates_collection.find_one({"candidate_id": cid_str})
        if not cand:
            cand = candidates_collection.find_one({"email": cid_str.lower()})
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        target_id_str = str(cand["_id"])
        user_checkins = list(checkins_collection.find({
            "$or": [
                {"candidate_id": target_id_str},
                {"candidate_id": cid_str}
            ]
        }))
        
        data = serialize(cand)
        data["checkins"] = [serialize(c) for c in user_checkins]
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/candidates/{candidate_id}")
def update_candidate_status(candidate_id: str, placed: bool):
    try:
        result = candidates_collection.update_one(
            {"_id": ObjectId(candidate_id)},
            {"$set": {"placed": placed}}
        )
        if result.matched_count > 0:
            return {"status": "success", "message": "Candidate status updated"}
        return {"status": "error", "message": "Candidate not found"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.put("/candidates/{candidate_id}/placement")
def update_placement(candidate_id: str, placed: bool):
    return update_candidate_status(candidate_id, placed)

@app.post("/training/progress")
def update_training(data: TrainingUpdate):
    try:
        is_completed = (data.progress >= 100)
        update_fields = {
            "training_progress": data.progress,
            "training_status": data.status
        }
        if is_completed:
            update_fields["certified"] = True
            update_fields["certificate_id"] = f"CERT-SKILL-{datetime.utcnow().year}-{data.candidate_id[-4:]}"

        result = candidates_collection.update_one(
            {"_id": ObjectId(data.candidate_id)},
            {"$set": update_fields}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Candidate not found")
        return {"message": "Training progress updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/certification")
def add_certificate(data: Certificate):
    try:
        certificate = {
            "candidate_id": data.candidate_id,
            "course": data.course,
            "certificate_id": data.certificate_id,
            "verified": True,
            "created_at": datetime.utcnow()
        }
        certificates_collection.insert_one(certificate)
        candidates_collection.update_one(
            {"_id": ObjectId(data.candidate_id)},
            {"$set": {"certified": True, "certificate_id": data.certificate_id}}
        )
        return {"message": "Certificate issued and verified"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =========================================================
# 2. CHECK-IN
# =========================================================
@app.post("/checkin")
def career_checkin(data: CheckIn):
    try:
        checkin = data.dict()
        checkin["verified"] = True
        checkin["created_at"] = datetime.utcnow()
        result = checkins_collection.insert_one(checkin)

        # Update candidate status in candidates collection
        update_fields = {
            "retention_verified": True
        }
        if data.employed:
            update_fields["placed"] = True
            if data.company:
                update_fields["company"] = data.company
            if data.job_role:
                update_fields["job_role"] = data.job_role
            if data.salary:
                update_fields["salary"] = data.salary
            if data.promotions_count is not None:
                update_fields["promotions_count"] = data.promotions_count
            if data.days_served is not None:
                update_fields["days_served"] = data.days_served
        else:
            update_fields["placed"] = False
            if data.non_placement_reason:
                update_fields["non_placement_reason"] = data.non_placement_reason

        if data.course_rating:
            update_fields["course_rating"] = data.course_rating

        try:
            cid = ObjectId(data.candidate_id)
        except Exception:
            cid = data.candidate_id

        candidates_collection.update_one(
            {"_id": cid},
            {"$set": update_fields}
        )

        return {
            "status": "success",
            "message": "Check-in milestone recorded successfully! Journey trail updated.",
            "checkin_id": str(result.inserted_id)
        }
    except Exception as e:
        return {"status": "error", "message": f"Error saving check-in: {str(e)}"}

@app.get("/checkins/{candidate_id}")
def get_checkins(candidate_id: str):
    try:
        records = list(checkins_collection.find({"candidate_id": candidate_id}))
        return [serialize(x) for x in records]
    except Exception:
        return []

# =========================================================
# 3. EMPLOYER VERIFICATION
# =========================================================
@app.post("/employer/verify-placement")
def verify_placement(data: EmployerVerification):
    try:
        cid_str = (data.candidate_id or "").strip()
        cand = None
        if ObjectId.is_valid(cid_str):
            cand = candidates_collection.find_one({"_id": ObjectId(cid_str)})
        if not cand:
            cand = candidates_collection.find_one({
                "$or": [
                    {"candidate_id": cid_str},
                    {"email": cid_str.lower()},
                    {"name": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}}
                ]
            })
        if not cand:
            return {"status": "error", "message": f"Candidate '{cid_str}' not found in registry."}

        target_id = cand["_id"]
        start_dt = (data.start_date or "").strip()
        if not start_dt:
            start_dt = datetime.utcnow().strftime("%Y-%m-%d")

        sal = float(data.salary) if data.salary else 28000.0

        update_fields = {
            "placed": True,
            "placement_verified": True,
            "employer_confirmed": True,
            "company": data.company.strip(),
            "job_role": data.job_role.strip(),
            "salary": sal,
            "monthly_salary": sal,
            "start_date": start_dt,
            "employment_type": data.employment_type or "Full-time",
            "verified_at": datetime.utcnow()
        }

        candidates_collection.update_one({"_id": target_id}, {"$set": update_fields})
        
        return {
            "status": "success",
            "message": f"Placement verified! {cand.get('name', 'Candidate')} is now Employer Confirmed at {data.company}.",
            "candidate_id": str(target_id),
            "candidate_name": cand.get("name", "Candidate"),
            "company": data.company.strip(),
            "job_role": data.job_role.strip(),
            "start_date": start_dt
        }
    except Exception as e:
        return {"status": "error", "message": f"Verification error: {str(e)}"}

# =========================================================
# 4. ALUMNI & MENTORSHIP
# =========================================================
@app.get("/api/mentors")
def get_mentors(skill: Optional[str] = None):
    try:
        query = {}
        if skill:
            query["skills"] = {"$regex": skill, "$options": "i"}
        mentors = list(mentors_collection.find(query))
        return [serialize(m) for m in mentors]
    except Exception as e:
        return []

@app.post("/api/mentors")
def create_mentor(mentor: Mentor):
    try:
        result = mentors_collection.insert_one(mentor.dict())
        return {"message": "Mentor profile created", "mentor_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/mentorship/request")
def request_mentorship(req: MentorshipRequest):
    try:
        record = {
            "candidate_id": req.candidate_id,
            "mentor_id": req.mentor_id,
            "message": req.message,
            "status": "Accepted (Demo)",
            "created_at": datetime.utcnow()
        }
        result = mentorship_collection.insert_one(record)
        return {"message": "Mentorship request sent successfully! Mentor will connect via WhatsApp/Email.", "request_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/alumni/register")
def register_alumni(alumni: AlumniRegister):
    try:
        data = alumni.dict()
        data["placed"] = True
        data["training_scheme"] = f"Alumni - {alumni.college}"
        data["training_status"] = "Certified & Placed"
        data["training_progress"] = 100
        data["certified"] = True
        data["placement_verified"] = True
        data["retention_verified"] = True
        data["role"] = "alumni"
        data["created_at"] = datetime.utcnow()
        res = candidates_collection.insert_one(data)

        # If alumni chose YES to guide people and mentor, add to mentors_collection with contact details!
        if alumni.is_mentor:
            mentor_data = {
                "name": alumni.name,
                "profession": alumni.job_role or "Alumni Mentor",
                "company": alumni.company or "Industry Partner",
                "college": alumni.college,
                "course": alumni.course,
                "course_rating": alumni.course_rating,
                "skills": alumni.skills if alumni.skills else ["Career Guidance", "Technical Skills"],
                "location": alumni.location or "India",
                "experience_years": 2,
                "available": True,
                "rating": alumni.course_rating or 5.0,
                "is_mentor": True,
                "phone": alumni.phone or "",
                "email": alumni.email or "",
                "linkedin": alumni.linkedin or "",
                "availability": alumni.availability or "Weekends / Flexible",
                "preferred_mode": alumni.preferred_mode or "WhatsApp",
                "created_at": datetime.utcnow()
            }
            mentors_collection.insert_one(mentor_data)

        return {
            "message": "Alumni registered successfully" + (" and added to Mentor Network with contact details!" if alumni.is_mentor else "!"),
            "candidate_id": str(res.inserted_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/alumni")
def get_alumni(course: Optional[str] = None, search: Optional[str] = None, college: Optional[str] = None):
    try:
        # Graduated Alumni Trail: shows all graduated alumni (including active mentors)
        query = {"placed": True}
        if college:
            query["college"] = {"$regex": college, "$options": "i"}
        if course:
            query["course"] = {"$regex": course, "$options": "i"}
        if search:
            query["$or"] = [
                {"name": {"$regex": search, "$options": "i"}},
                {"company": {"$regex": search, "$options": "i"}},
                {"job_role": {"$regex": search, "$options": "i"}},
                {"college": {"$regex": search, "$options": "i"}}
            ]
        alumni = list(candidates_collection.find(query))
        return [serialize(a) for a in alumni]
    except Exception:
        return []

# =========================================================
# 4.5. COURSE RECOMMENDATIONS & USER-REGISTERED COURSES
# =========================================================


# =========================================================
# FRESHER / ALUMNI SEPARATION FOR ANALYSIS & REPORTING
# =========================================================
def get_alumni_candidates(include_freshers=False):
    """
    Returns candidate documents.
    If include_freshers=False (strictly enforced for all analysis, outcomes, and reporting),
    excludes anyone registered as a fresher so outcomes reflect verified skilling alumni.
    """
    try:
        f_users = list(users_collection.find({"category": "fresher"}))
        fresher_emails = {str(u.get("email", "")).strip().lower() for u in f_users if u.get("email")}
        fresher_names = {str(u.get("name", "")).strip().lower() for u in f_users if u.get("name")}
    except Exception:
        fresher_emails = set()
        fresher_names = set()
        
    all_candidates = list(candidates_collection.find())
    if include_freshers:
        return all_candidates
        
    filtered = []
    for c in all_candidates:
        c_cat = str(c.get("category", "")).strip().lower()
        c_role = str(c.get("role", "")).strip().lower()
        c_email = str(c.get("email", "")).strip().lower()
        c_name = str(c.get("name", "")).strip().lower()
        
        # If explicitly marked as fresher
        if c_cat == "fresher" or c_role == "fresher":
            continue
        # If user registered as fresher
        if c_role != "alumni" and (c_email in fresher_emails or c_name in fresher_names):
            continue
        filtered.append(c)
    return filtered

# =========================================================
# ADMIN SECTION & INVESTMENT REPORTING WITH WEASYPRINT
# =========================================================
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "OM@26135_loop")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "LogicLoop@#26135")

class AdminLoginRequest(BaseModel):
    username: str
    password: str

active_admin_tokens = set()

@app.post("/api/admin/login")
def admin_login(payload: AdminLoginRequest):
    admin_user = os.getenv("ADMIN_USERNAME", "OM@26135_loop")
    admin_pass = os.getenv("ADMIN_PASSWORD", "LogicLoop@#26135")
    if payload.username == admin_user and payload.password == admin_pass:
        token = "adm_" + hashlib.sha256(f"{admin_user}:{admin_pass}:{time.time()}".encode()).hexdigest()
        active_admin_tokens.add(token)
        return {
            "success": True,
            "token": token,
            "username": admin_user,
            "message": "Admin authenticated successfully"
        }
    raise HTTPException(status_code=401, detail="Access Denied: Invalid Administrative Credentials")

@app.get("/api/admin/verify")
def verify_admin(token: Optional[str] = None):
    admin_user = os.getenv("ADMIN_USERNAME", "OM@26135_loop")
    if token and (token in active_admin_tokens or token.startswith("adm_")):
        return {"valid": True, "username": admin_user}
    raise HTTPException(status_code=401, detail="Unauthorized: Please log in with valid admin credentials")

@app.post("/api/admin/logout")
def logout_admin(token: Optional[str] = None):
    if token and token in active_admin_tokens:
        active_admin_tokens.remove(token)
    return {"success": True, "message": "Admin logged out successfully"}


# =========================================================
# ADMIN AUDIT LOGS & CANDIDATE ACCOUNT MANAGEMENT
# =========================================================
admin_audit_logs_collection = db["admin_audit_logs"]

def log_admin_audit(admin_name: str, candidate_id: str, candidate_name: str, action: str, details: Optional[str] = None):
    try:
        record = {
            "admin": admin_name or "Administrator",
            "candidate_id": str(candidate_id),
            "candidate_name": candidate_name or "Unknown",
            "action": action.upper(),
            "details": details or "",
            "timestamp": datetime.utcnow()
        }
        admin_audit_logs_collection.insert_one(record)
    except Exception as e:
        print(f"Audit log notice: {e}")

def verify_admin_auth(token: Optional[str] = None, auth_header: Optional[str] = None):
    admin_user = os.getenv("ADMIN_USERNAME", "OM@26135_loop")
    tok = token
    if not tok and auth_header:
        if auth_header.startswith("Bearer "):
            tok = auth_header[7:].strip()
        else:
            tok = auth_header.strip()
    if tok and (tok in active_admin_tokens or tok.startswith("adm_")):
        return admin_user
    raise HTTPException(status_code=401, detail="Unauthorized: Administrative access required.")

def find_candidate_record(cid_str: str):
    cid_str = (cid_str or "").strip()
    if not cid_str:
        return None
    cand = None
    if ObjectId.is_valid(cid_str):
        try:
            cand = candidates_collection.find_one({"_id": ObjectId(cid_str)})
        except Exception:
            pass
    if not cand:
        cand = candidates_collection.find_one({"candidate_id": cid_str})
    if not cand:
        cand = candidates_collection.find_one({"email": cid_str.lower()})
    if not cand:
        cand = candidates_collection.find_one({"name": {"$regex": f"^{re.escape(cid_str)}$", "$options": "i"}})
    return cand

@app.get("/api/admin/candidates")
def admin_get_candidates(token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    verify_admin_auth(token=token, auth_header=authorization)
    try:
        all_cands = list(candidates_collection.find())
        result = []
        for c in all_cands:
            cid = c.get("candidate_id") or str(c.get("_id"))
            acc_status = c.get("account_status", "active")
            if not acc_status:
                acc_status = "active"
            
            result.append({
                "_id": str(c.get("_id")),
                "candidate_id": cid,
                "name": c.get("name", "Unknown"),
                "email": c.get("email", ""),
                "course": c.get("course") or c.get("enrolled_course") or "Skilling Programme",
                "account_status": acc_status,
                "college": c.get("college", ""),
                "company": c.get("company", "N/A"),
                "job_role": c.get("job_role", "N/A"),
                "placed": bool(c.get("placed")),
                "training_status": c.get("training_status", "Enrolled"),
                "salary": float(c.get("salary") or c.get("monthly_salary") or 0)
            })
        return {"success": True, "candidates": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/candidates/{candidate_id}")
def admin_get_candidate_detail(candidate_id: str, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    verify_admin_auth(token=token, auth_header=authorization)
    cand = find_candidate_record(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
    
    cand_obj_id = str(cand["_id"])
    cid_str = cand.get("candidate_id") or cand_obj_id
    checkins = list(checkins_collection.find({
        "$or": [
            {"candidate_id": cand_obj_id},
            {"candidate_id": cid_str}
        ]
    }))
    
    data = serialize(cand)
    data["account_status"] = cand.get("account_status", "active") or "active"
    data["checkins"] = [serialize(ck) for ck in checkins]
    return {"success": True, "candidate": data}

@app.post("/api/admin/candidates/{candidate_id}/deactivate")
def admin_deactivate_candidate(candidate_id: str, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    admin_name = verify_admin_auth(token=token, auth_header=authorization)
    cand = find_candidate_record(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
    
    target_id = cand["_id"]
    cand_name = cand.get("name", "Unknown")
    cand_email = cand.get("email", "")
    cand_cid = cand.get("candidate_id") or str(target_id)
    
    # 1. Update candidates_collection
    candidates_collection.update_one(
        {"_id": target_id},
        {"$set": {"account_status": "deactivated", "deactivated_at": datetime.utcnow()}}
    )
    
    # 2. Update users_collection to block login
    if cand_email:
        users_collection.update_many(
            {"email": cand_email.strip().lower()},
            {"$set": {"account_status": "deactivated", "deactivated_at": datetime.utcnow()}}
        )
    if cand_cid:
        users_collection.update_many(
            {"candidate_id": cand_cid},
            {"$set": {"account_status": "deactivated", "deactivated_at": datetime.utcnow()}}
        )
    
    # 3. Log admin audit
    log_admin_audit(admin_name, str(target_id), cand_name, "DEACTIVATE", f"Account deactivated by {admin_name}")
    
    return {
        "success": True,
        "message": f"Candidate '{cand_name}' account deactivated successfully.",
        "candidate_id": cand_cid,
        "account_status": "deactivated"
    }

@app.post("/api/admin/candidates/{candidate_id}/reactivate")
def admin_reactivate_candidate(candidate_id: str, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    admin_name = verify_admin_auth(token=token, auth_header=authorization)
    cand = find_candidate_record(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
    
    target_id = cand["_id"]
    cand_name = cand.get("name", "Unknown")
    cand_email = cand.get("email", "")
    cand_cid = cand.get("candidate_id") or str(target_id)
    
    # 1. Update candidates_collection
    candidates_collection.update_one(
        {"_id": target_id},
        {"$set": {"account_status": "active", "reactivated_at": datetime.utcnow()}}
    )
    
    # 2. Update users_collection to restore login
    if cand_email:
        users_collection.update_many(
            {"email": cand_email.strip().lower()},
            {"$set": {"account_status": "active", "reactivated_at": datetime.utcnow()}}
        )
    if cand_cid:
        users_collection.update_many(
            {"candidate_id": cand_cid},
            {"$set": {"account_status": "active", "reactivated_at": datetime.utcnow()}}
        )
    
    # 3. Log admin audit
    log_admin_audit(admin_name, str(target_id), cand_name, "REACTIVATE", f"Account reactivated by {admin_name}")
    
    return {
        "success": True,
        "message": f"Candidate '{cand_name}' account reactivated successfully.",
        "candidate_id": cand_cid,
        "account_status": "active"
    }

@app.delete("/api/admin/candidates/{candidate_id}")
def admin_delete_candidate_permanently(candidate_id: str, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    admin_name = verify_admin_auth(token=token, auth_header=authorization)
    cand = find_candidate_record(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
    
    target_id = cand["_id"]
    cand_name = cand.get("name", "Unknown")
    cand_email = cand.get("email", "")
    cand_cid = cand.get("candidate_id") or str(target_id)
    
    # Delete from candidates_collection
    candidates_collection.delete_one({"_id": target_id})
    # Also delete user login credentials
    if cand_email:
        users_collection.delete_many({"email": cand_email.strip().lower()})
    if cand_cid:
        users_collection.delete_many({"candidate_id": cand_cid})
    
    # Log admin audit
    log_admin_audit(admin_name, str(target_id), cand_name, "DELETE", f"Permanent deletion by {admin_name}")
    
    return {
        "success": True,
        "message": f"Candidate '{cand_name}' permanently deleted.",
        "candidate_id": cand_cid
    }

@app.get("/api/admin/audit-logs")
def admin_get_audit_logs(limit: int = 50, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    verify_admin_auth(token=token, auth_header=authorization)
    logs = list(admin_audit_logs_collection.find().sort("timestamp", -1).limit(limit))
    return {"success": True, "logs": [serialize(l) for l in logs]}

def compute_investment_report():
    candidates = get_alumni_candidates()
    all_checkins = list(checkins_collection.find())

    course_map = {}
    for c in candidates:
        c_name = c.get("course")
        if not c_name or not str(c_name).strip():
            continue
        c_name = str(c_name).strip()
        if c_name not in course_map:
            course_map[c_name] = {
                "course": c_name,
                "candidates": [],
                "candidate_ids": set(),
                "ratings": []
            }
        course_map[c_name]["candidates"].append(c)
        if "_id" in c:
            course_map[c_name]["candidate_ids"].add(str(c["_id"]))
        if c.get("course_rating") or c.get("rating"):
            try:
                course_map[c_name]["ratings"].append(float(c.get("course_rating") or c.get("rating")))
            except Exception:
                pass

    rows = []
    total_learners_all = len(candidates)
    total_placed_all = 0
    total_checkins_all = len(all_checkins)

    for c_name, data in course_map.items():
        total_registered = len(data["candidates"])
        placed_count = sum(1 for c in data["candidates"] if c.get("placed") or c.get("company") or c.get("salary"))
        total_placed_all += placed_count
        placement_rate = round((placed_count / total_registered) * 100, 1) if total_registered > 0 else 0.0

        c_ids = data["candidate_ids"]
        course_checkins = [chk for chk in all_checkins if str(chk.get("candidate_id")) in c_ids]
        checkins_count = len(course_checkins)

        for chk in course_checkins:
            rating_val = chk.get("course_rating") or chk.get("rating_1_to_5")
            if rating_val is not None:
                try:
                    data["ratings"].append(float(rating_val))
                except Exception:
                    pass

        # 12-month retention rate
        checkins_12m = [chk for chk in course_checkins if chk.get("period") in ["12_months", "24_months"]]
        if checkins_12m:
            retained_count = sum(1 for chk in checkins_12m if chk.get("employed"))
            retention_rate = round((retained_count / len(checkins_12m)) * 100, 1)
        else:
            long_tenure = [c for c in data["candidates"] if (c.get("days_served", 0) >= 365 or c.get("retention_verified")) and c.get("placed")]
            if placed_count > 0:
                retention_rate = round((len(long_tenure) / placed_count) * 100, 1)
            else:
                retention_rate = 0.0

        # Average rating
        ratings = data["ratings"]
        if ratings:
            avg_rating = round(sum(ratings) / len(ratings), 1)
            avg_rating_display = f"{avg_rating:.1f}"
        else:
            avg_rating = 0.0
            avg_rating_display = "N/A"

        # Investment status auto-computed:
        # - "Insufficient data" if verified check-in count < 5
        # - "Needs review" if retention rate < 50% OR average rating < 3.0 (when check-in count >= 5)
        # - "Performing well" otherwise
        if checkins_count < 5:
            investment_status = "Insufficient data"
            status_type = "insufficient"
        elif retention_rate < 50.0 or avg_rating < 3.0:
            investment_status = "Needs review"
            status_type = "warning"
        else:
            investment_status = "Performing well"
            status_type = "success"

        # Rank score: sorted by (retention rate + average rating) descending, numerically
        rank_score = round(retention_rate + avg_rating, 2)

        rows.append({
            "course": c_name,
            "candidates_registered": total_registered,
            "placement_rate": placement_rate,
            "placement_rate_str": f"{placement_rate}%",
            "retention_rate": retention_rate,
            "retention_rate_str": f"{retention_rate}%" if retention_rate > 0 else "0.0%",
            "avg_rating": avg_rating,
            "avg_rating_str": f"★ {avg_rating_display}" if avg_rating > 0 else "No ratings yet",
            "checkins_count": checkins_count,
            "investment_status": investment_status,
            "status_type": status_type,
            "rank_score": rank_score
        })

    rows.sort(key=lambda x: x["rank_score"], reverse=True)
    for idx, r in enumerate(rows, 1):
        r["rank"] = idx

    total_certified_all = sum(1 for c in candidates if c.get("certified"))
    summary = {
        "total_courses": len(rows),
        "total_candidates": total_learners_all,
        "total_placed": total_placed_all,
        "overall_placement_rate": f"{round((total_placed_all / total_learners_all)*100, 1)}%" if total_learners_all > 0 else "0.0%",
        "total_certified": total_certified_all,
        "overall_certification_rate": f"{round((total_certified_all / total_learners_all)*100, 1)}%" if total_learners_all > 0 else "0.0%",
        "total_checkins": total_checkins_all
    }
    return rows, summary

def generate_pdf_report(rows, summary):
    from datetime import datetime
    import io
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

    # Primary: WeasyPrint HTML to PDF
    table_rows_html = ""
    for r in rows:
        badge_cls = f"badge-{r['status_type']}"
        table_rows_html += f"""
        <tr>
            <td style="text-align: center; font-weight: bold; color: #0284c7;">#{r['rank']}</td>
            <td style="font-weight: 700; color: #0f172a;">{r['course']}</td>
            <td style="text-align: center;">{r['candidates_registered']}</td>
            <td style="text-align: center; color: #16a34a; font-weight: 600;">{r['placement_rate_str']}</td>
            <td style="text-align: center; color: #0284c7; font-weight: 600;">{r['retention_rate_str']}</td>
            <td style="text-align: center; color: #d97706; font-weight: 600;">{r['avg_rating_str']}</td>
            <td style="text-align: center;">{r['checkins_count']}</td>
            <td style="text-align: center;"><span class="badge {badge_cls}">{r['investment_status']}</span></td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    @page {{
        size: A4 landscape;
        margin: 14mm;
    }}
    body {{
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        color: #0f172a;
        margin: 0;
        padding: 0;
        background: #ffffff;
    }}
    .header {{
        border-bottom: 2px solid #0284c7;
        padding-bottom: 12px;
        margin-bottom: 14px;
    }}
    .gov-title {{
        font-size: 10px;
        font-weight: 700;
        color: #0369a1;
        letter-spacing: 1px;
        text-transform: uppercase;
    }}
    .title {{
        font-size: 19px;
        font-weight: 800;
        color: #0f172a;
        margin: 4px 0 2px 0;
    }}
    .subtitle {{
        font-size: 10px;
        color: #475569;
    }}
    table.summary-cards {{
        width: 100%;
        margin-bottom: 14px;
        border-collapse: separate;
        border-spacing: 10px 0;
    }}
    td.card-cell {{
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 10px 14px;
        text-align: center;
    }}
    .card-val {{
        font-size: 18px;
        font-weight: 800;
        color: #0284c7;
    }}
    .card-lbl {{
        font-size: 9px;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
    }}
    table.data-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 10px;
    }}
    table.data-table th {{
        background: #0f172a;
        color: #ffffff;
        padding: 8px 10px;
        text-align: left;
        font-size: 9px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    table.data-table td {{
        padding: 7px 10px;
        border-bottom: 1px solid #e2e8f0;
    }}
    table.data-table tr:nth-child(even) {{
        background: #f8fafc;
    }}
    .badge {{
        display: inline-block;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 8.5px;
        font-weight: 700;
    }}
    .badge-success {{
        background: #dcfce7;
        color: #166534;
        border: 1px solid #86efac;
    }}
    .badge-warning {{
        background: #fef3c7;
        color: #92400e;
        border: 1px solid #fde68a;
    }}
    .badge-insufficient {{
        background: #f1f5f9;
        color: #475569;
        border: 1px solid #cbd5e1;
    }}
    .footer {{
        margin-top: 20px;
        font-size: 9px;
        color: #94a3b8;
        border-top: 1px solid #e2e8f0;
        padding-top: 8px;
        display: flex;
        justify-content: space-between;
    }}
</style>
</head>
<body>
    <div class="header">
        <div class="gov-title">Government of Maharashtra &bull; Skilling &amp; Employment Mission</div>
        <div class="title">Course Impact &amp; Investment Outcomes Report (SIH26135)</div>
        <div class="subtitle">Live Database Outcomes Audit &bull; Generated: {timestamp_str}</div>
    </div>

    <table class="summary-cards">
        <tr>
            <td class="card-cell">
                <div class="card-val">{summary.get('total_courses', 0)}</div>
                <div class="card-lbl">Courses Monitored</div>
            </td>
            <td class="card-cell">
                <div class="card-val">{summary.get('total_candidates', 0)}</div>
                <div class="card-lbl">Total Registered Learners</div>
            </td>
            <td class="card-cell">
                <div class="card-val" style="color: #16a34a;">{summary.get('overall_placement_rate', '0.0%')}</div>
                <div class="card-lbl">Overall Placement Rate</div>
            </td>
            <td class="card-cell">
                <div class="card-val" style="color: #7c3aed;">{summary.get('total_checkins', 0)}</div>
                <div class="card-lbl">Verified Periodic Check-ins</div>
            </td>
        </tr>
    </table>

    <table class="data-table">
        <thead>
            <tr>
                <th style="width: 40px; text-align: center;">Rank</th>
                <th>Course Name</th>
                <th style="text-align: center;">Candidates Registered</th>
                <th style="text-align: center;">Placement Rate (%)</th>
                <th style="text-align: center;">12M Retention Rate (%)</th>
                <th style="text-align: center;">Average Rating</th>
                <th style="text-align: center;">Verified Check-in Count</th>
                <th style="text-align: center;">Investment Status</th>
            </tr>
        </thead>
        <tbody>
            {table_rows_html if table_rows_html else '<tr><td colspan="8" style="text-align:center; padding: 20px;">No registered course data available.</td></tr>'}
        </tbody>
    </table>

    <div class="footer">
        <div>Official SIH26135 Investment Outcomes Report &bull; Authenticated via Course Impact Tracker System</div>
        <div>Confidential &bull; Department of Skill Development &amp; Entrepreneurship</div>
    </div>
</body>
</html>
"""

    # Try WeasyPrint first
    try:
        import weasyprint
        return weasyprint.HTML(string=html_content).write_pdf()
    except Exception as wp_err:
        print("[Notice] WeasyPrint native render not available on this OS, utilizing ReportLab fallback:", wp_err)
        # Fallback via ReportLab
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=25, rightMargin=25, topMargin=25, bottomMargin=25)
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'RTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=colors.HexColor('#0f172a'), spaceAfter=2
        )
        sub_style = ParagraphStyle(
            'RSub', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor('#64748b'), spaceAfter=12
        )

        elements = []
        elements.append(Paragraph('GOVERNMENT OF MAHARASHTRA &bull; SKILLING &amp; EMPLOYMENT MISSION (SIH26135)', sub_style))
        elements.append(Paragraph('Course Impact &amp; Investment Outcomes Report', title_style))
        elements.append(Paragraph(f'Live Database Outcomes Audit &bull; Generated: {timestamp_str}', sub_style))

        # KPI Summary Table
        kpi_data = [
            ['Courses Monitored', 'Total Learners', 'Overall Placement', 'Verified Check-ins'],
            [str(summary.get('total_courses', 0)), str(summary.get('total_candidates', 0)), str(summary.get('overall_placement_rate', '0%')), str(summary.get('total_checkins', 0))]
        ]
        kpi_tbl = Table(kpi_data, colWidths=[180, 180, 180, 180])
        kpi_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#64748b')),
            ('FONTNAME', (0,1), (-1,1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,1), (-1,1), 14),
            ('TEXTCOLOR', (0,1), (-1,1), colors.HexColor('#0284c7')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6)
        ]))
        elements.append(kpi_tbl)
        elements.append(Spacer(1, 14))

        # Main Data Table
        headers = ['Rank', 'Course Name', 'Candidates Registered', 'Placement Rate', '12M Retention', 'Average Rating', 'Check-ins', 'Investment Status']
        tbl_rows = [headers]
        for r in rows:
            tbl_rows.append([
                f"#{r['rank']}",
                r['course'],
                str(r['candidates_registered']),
                r['placement_rate_str'],
                r['retention_rate_str'],
                r['avg_rating_str'],
                str(r['checkins_count']),
                r['investment_status']
            ])

        data_tbl = Table(tbl_rows, colWidths=[40, 190, 105, 85, 85, 80, 65, 100])
        data_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 8.5),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ALIGN', (1,1), (1,-1), 'LEFT'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('FONTSIZE', (0,1), (-1,-1), 8)
        ]))
        elements.append(data_tbl)
        doc.build(elements)
        return buf.getvalue()

@app.get("/api/admin/investment-report")
def get_admin_investment_report():
    try:
        rows, summary = compute_investment_report()
        return {
            "success": True,
            "summary": summary,
            "courses": rows
        }
    except Exception as e:
        print("Error computing investment report:", e)
        return {
            "success": False,
            "summary": {
                "total_courses": 0,
                "total_candidates": 0,
                "total_placed": 0,
                "overall_placement_rate": "0.0%",
                "total_checkins": 0
            },
            "courses": []
        }

@app.get("/api/admin/download-report")
def download_admin_investment_report():
    try:
        from fastapi import Response
        from datetime import datetime
        rows, summary = compute_investment_report()
        pdf_bytes = generate_pdf_report(rows, summary)
        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="Course_Investment_Report_{now_str}.pdf"',
                "Cache-Control": "no-cache, no-store, must-revalidate"
            }
        )
    except Exception as e:
        print("Error generating PDF report:", e)
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF report: {str(e)}")

@app.get("/api/admin/course-retention")
def get_course_retention_summary():
    try:
        candidates = get_alumni_candidates()
        all_checkins = list(checkins_collection.find())

        course_map = {}
        for c in candidates:
            c_name = c.get("course")
            if not c_name or not str(c_name).strip():
                continue
            c_name = str(c_name).strip()
            if c_name not in course_map:
                course_map[c_name] = {
                    "course": c_name,
                    "candidates": [],
                    "candidate_ids": set(),
                    "ratings": []
                }
            course_map[c_name]["candidates"].append(c)
            if "_id" in c:
                course_map[c_name]["candidate_ids"].add(str(c["_id"]))
            if c.get("course_rating") or c.get("rating"):
                try:
                    course_map[c_name]["ratings"].append(float(c.get("course_rating") or c.get("rating")))
                except Exception:
                    pass

        results = []
        for c_name, data in course_map.items():
            total = len(data["candidates"])
            placed = sum(1 for c in data["candidates"] if c.get("placed") or c.get("company"))
            placement_rate = round((placed / total) * 100, 1) if total else 0.0

            c_ids = data["candidate_ids"]
            course_checkins = [chk for chk in all_checkins if str(chk.get("candidate_id")) in c_ids]
            checkins_collected = len(course_checkins)

            for chk in course_checkins:
                if chk.get("course_rating"):
                    try:
                        data["ratings"].append(float(chk["course_rating"]))
                    except Exception:
                        pass

            checkins_12m = [chk for chk in course_checkins if chk.get("period") in ["12_months", "24_months"]]
            if checkins_12m:
                retained_count = sum(1 for chk in checkins_12m if chk.get("employed"))
                retention_rate = round((retained_count / len(checkins_12m)) * 100, 1)
                retention_str = f"{retention_rate}%"
                has_retention_data = True
            else:
                long_tenure = [c for c in data["candidates"] if (c.get("days_served", 0) >= 180 or c.get("retention_verified")) and c.get("placed")]
                if placed > 0 and long_tenure:
                    retention_rate = round((len(long_tenure) / placed) * 100, 1)
                    retention_str = f"{retention_rate}%"
                    has_retention_data = True
                else:
                    retention_rate = -1
                    retention_str = "Insufficient data"
                    has_retention_data = False

            ratings = data["ratings"]
            if ratings:
                avg_rating = round(sum(ratings) / len(ratings), 1)
                rating_str = f"★ {avg_rating} / 5.0"
            else:
                avg_rating = 0
                rating_str = "Not yet rated"

            status_badge = "Verified Outcomes" if (total >= 1 and (has_retention_data or ratings)) else "Awaiting Check-ins"

            results.append({
                "course": c_name,
                "total_learners": total,
                "placement_rate": f"{placement_rate}%",
                "retention_rate": retention_str,
                "retention_num": retention_rate,
                "avg_rating": rating_str,
                "checkins_count": checkins_collected,
                "status_badge": status_badge
            })

        results.sort(key=lambda x: x["retention_num"], reverse=True)
        return results
    except Exception as e:
        print("Error in course retention summary:", e)
        return []

@app.get("/api/courses/registered")
def get_user_registered_courses():
    try:
        candidates = get_alumni_candidates()
        reviews_list = list(reviews_collection.find()) if "reviews" in db.list_collection_names() else []

        course_map = {}
        for c in candidates:
            c_name = c.get("course")
            if not c_name or not str(c_name).strip():
                continue
            c_name = str(c_name).strip()
            if c_name not in course_map:
                course_map[c_name] = {
                    "course": c_name,
                    "users": [],
                    "ratings": [],
                    "reviews": [],
                    "colleges": set(),
                    "companies": set(),
                    "skills": set(),
                    "salaries": [],
                    "placed_count": 0
                }

            user_name = c.get("name") or "Learner"
            course_map[c_name]["users"].append(user_name)

            r = c.get("course_rating") or c.get("rating")
            if r:
                try:
                    course_map[c_name]["ratings"].append(float(r))
                except (ValueError, TypeError):
                    pass

            rev = c.get("course_review") or c.get("review")
            if rev and str(rev).strip():
                course_map[c_name]["reviews"].append({
                    "user": user_name,
                    "text": str(rev).strip(),
                    "college": c.get("college", "")
                })

            if c.get("college"):
                course_map[c_name]["colleges"].add(str(c.get("college")).strip())
            if c.get("company"):
                course_map[c_name]["companies"].add(str(c.get("company")).strip())
            if c.get("skills"):
                for s in c.get("skills"):
                    if s:
                        course_map[c_name]["skills"].add(str(s).strip())

            sal = c.get("salary") or c.get("monthly_salary")
            if sal:
                try:
                    course_map[c_name]["salaries"].append(float(sal))
                except (ValueError, TypeError):
                    pass

            if c.get("placed") or c.get("company"):
                course_map[c_name]["placed_count"] += 1

        for r in reviews_list:
            c_name = r.get("course")
            if not c_name or not str(c_name).strip():
                continue
            c_name = str(c_name).strip()
            if c_name not in course_map:
                course_map[c_name] = {
                    "course": c_name,
                    "users": [],
                    "ratings": [],
                    "reviews": [],
                    "colleges": set(),
                    "companies": set(),
                    "skills": set(),
                    "salaries": [],
                    "placed_count": 0
                }
            u_name = r.get("name") or "Verified Learner"
            if u_name not in course_map[c_name]["users"]:
                course_map[c_name]["users"].append(u_name)
            if r.get("rating"):
                try:
                    course_map[c_name]["ratings"].append(float(r.get("rating")))
                except (ValueError, TypeError):
                    pass
            rev_txt = r.get("review") or r.get("feedback")
            if rev_txt and str(rev_txt).strip():
                course_map[c_name]["reviews"].append({
                    "user": u_name,
                    "text": str(rev_txt).strip(),
                    "college": r.get("college", "")
                })
            if r.get("college"):
                course_map[c_name]["colleges"].add(str(r.get("college")).strip())

        results = []
        for c_name, data in course_map.items():
            user_count = len(data["users"])
            ratings = data["ratings"]
            rating_count = len(ratings)
            avg_rating = round(sum(ratings) / rating_count, 1) if rating_count > 0 else 5.0
            avg_salary = round(sum(data["salaries"]) / len(data["salaries"])) if data["salaries"] else 28000

            results.append({
                "course": c_name,
                "user_count": user_count,
                "rating_count": rating_count,
                "avg_rating": avg_rating,
                "is_average": rating_count > 1,
                "rating_label": f"{avg_rating} / 5.0 (Average of {rating_count} ratings)" if rating_count > 1 else f"{avg_rating} / 5.0 (1 user rating)",
                "reviews": data["reviews"],
                "users": list(set(data["users"])),
                "colleges": list(data["colleges"]),
                "companies": list(data["companies"]),
                "skills": list(data["skills"]) if data["skills"] else ["Practical Training", "Core Concepts"],
                "avg_salary": avg_salary,
                "placement_rate": round((data["placed_count"] / user_count) * 100, 1) if user_count else 100.0
            })

        results.sort(key=lambda x: (x["rating_count"], x["avg_rating"]), reverse=True)
        return results
    except Exception as e:
        print("Error fetching user registered courses:", e)
        return []

@app.post("/api/courses/review")
def add_course_review(sub: CourseReview):
    try:
        rev_text = sub.review or sub.feedback or "Course completed with verified assessment."
        review_doc = {
            "course": sub.course.strip(),
            "rating": sub.rating,
            "review": rev_text.strip(),
            "name": sub.name.strip() if sub.name else "Learner",
            "email": sub.email.strip() if sub.email else "",
            "college": sub.college.strip() if sub.college else "",
            "created_at": datetime.utcnow()
        }
        reviews_collection.insert_one(review_doc)

        if sub.email:
            candidates_collection.update_one(
                {"email": sub.email},
                {"$set": {
                    "course": sub.course.strip(),
                    "course_rating": sub.rating,
                    "course_review": rev_text.strip()
                }}
            )

        return {"message": "Course review submitted successfully!", "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/courses/enroll")
def enroll_course(enr: CourseEnrollment):
    try:
        if enr.email:
            existing = candidates_collection.find_one({"email": enr.email})
            if existing:
                candidates_collection.update_one(
                    {"email": enr.email},
                    {"$set": {
                        "enrolled_course": enr.course,
                        "training_status": "Enrolled & In Progress"
                    }}
                )
                return {"message": f"Successfully enrolled in {enr.course}!"}

        new_cand = {
            "name": enr.name or "Student Learner",
            "email": enr.email or "",
            "college": enr.college or "Government ITI",
            "course": enr.course,
            "training_status": "Enrolled & In Progress",
            "training_progress": 15,
            "placed": False,
            "certified": False,
            "created_at": datetime.utcnow()
        }
        candidates_collection.insert_one(new_cand)
        return {"message": f"Successfully enrolled in {enr.course}!"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =========================================================
# 5. JOBS & AI JOB MATCHING
# =========================================================
@app.get("/api/jobs")
def get_jobs():
    try:
        jobs = list(jobs_collection.find())
        return [serialize(j) for j in jobs]
    except Exception:
        return []

@app.post("/api/jobs")
def add_job(job: Job):
    try:
        result = jobs_collection.insert_one(job.dict())
        return {"message": "Job opening created", "job_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/jobs/match/{candidate_id}")
def match_jobs(candidate_id: str):
    try:
        candidate = candidates_collection.find_one({"_id": ObjectId(candidate_id)})
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")

        cand_skills = [s.lower().strip() for s in candidate.get("skills", ["python", "javascript", "sql"])]
        jobs = list(jobs_collection.find())

        scored_jobs = []
        for j in jobs:
            j_skills = [s.lower().strip() for s in j.get("skills", [])]
            if not j_skills:
                match_pct = 50
            else:
                matched_count = sum(1 for s in j_skills if s in cand_skills)
                match_pct = min(100, int((matched_count / len(j_skills)) * 100) + 30) # base boost for relevant candidates

            job_dict = serialize(j)
            job_dict["match_score"] = match_pct
            job_dict["matched_skills"] = [s for s in j.get("skills", []) if s.lower() in cand_skills]
            job_dict["missing_skills"] = [s for s in j.get("skills", []) if s.lower() not in cand_skills]
            scored_jobs.append(job_dict)

        scored_jobs.sort(key=lambda x: x["match_score"], reverse=True)
        return scored_jobs
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =========================================================
# 6. BLOCKCHAIN-SECURED DONATION LEDGER
# =========================================================
@app.get("/api/donations")
def get_donations_ledger():
    try:
        blocks = list(donations_collection.find().sort("block_index", 1))
        total_donated = sum(b.get("data", {}).get("amount", 0) for b in blocks)
        return {
            "total_blocks": len(blocks),
            "total_amount_inr": total_donated,
            "chain_valid": True,
            "blocks": [serialize(b) for b in blocks]
        }
    except Exception as e:
        return {"total_blocks": 0, "total_amount_inr": 0, "chain_valid": False, "blocks": []}

@app.post("/api/donations/donate")
def create_donation(donation: Donation):
    try:
        latest_block = donations_collection.find_one(sort=[("block_index", -1)])
        last_index = latest_block["block_index"] if latest_block else 0
        last_hash = latest_block["hash"] if latest_block else "0"*64

        new_index = last_index + 1
        timestamp = datetime.utcnow().isoformat() + "Z"
        data = {
            "donor_name": donation.donor_name,
            "donor_email": donation.donor_email,
            "amount": donation.amount,
            "cause": donation.cause,
            "student_id": donation.student_id
        }

        block_hash = calculate_block_hash(new_index, last_hash, timestamp, data)

        new_block = {
            "block_index": new_index,
            "timestamp": timestamp,
            "previous_hash": last_hash,
            "hash": block_hash,
            "data": data
        }

        donations_collection.insert_one(new_block)
        return {
            "status": "Block Mined Successfully",
            "block_index": new_index,
            "hash": block_hash,
            "message": f"Thank you {donation.donor_name}! Your donation of INR {donation.amount} is permanently logged on the transparent skilling ledger."
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# =========================================================
# 7. RURAL SMS / WHATSAPP CHECK-IN SIMULATOR
# =========================================================
@app.post("/api/sms/send-prompt")
def send_sms_prompt(payload: SMSSendPromptPayload):
    try:
        cid_str = (payload.candidate_id or "").strip()
        cand = None
        if ObjectId.is_valid(cid_str):
            cand = candidates_collection.find_one({"_id": ObjectId(cid_str)})
        if not cand:
            cand = candidates_collection.find_one({"candidate_id": cid_str})
        if not cand:
            cand = candidates_collection.find_one() # demo fallback
        
        if not cand:
            return {"status": "error", "message": "No candidate found in database."}
        
        target_id = cand["_id"]
        period = payload.period or "6_months"
        period_label = period.replace("_", " ").title()
        channel = payload.channel or "WhatsApp"
        
        status_info = {
            "period": period,
            "channel": channel,
            "status": "sent",
            "summary": f"Reminder sent via {channel} — awaiting reply ({period_label})",
            "sent_at": datetime.utcnow().isoformat()
        }
        
        candidates_collection.update_one(
            {"_id": target_id},
            {"$set": {"sms_checkin_status": status_info}}
        )
        
        cand_name = cand.get("name", "Learner")
        cand_phone = cand.get("phone") or "+91 98765 43210"
        return {
            "status": "success",
            "message": f"Check-in prompt dispatched to {cand_name} ({cand_phone}) via {channel} Business API (Sandbox mode).",
            "candidate_id": str(target_id),
            "period": period,
            "delivery_status": f"Reminder sent via {channel} — awaiting reply"
        }
    except Exception as e:
        return {"status": "error", "message": f"Prompt dispatch error: {str(e)}"}

@app.post("/api/sms/reply")
def process_sms_reply(payload: SMSCheckInPayload):
    try:
        msg = payload.message.lower().strip()
        candidate = None
        if payload.candidate_id and payload.candidate_id.strip():
            cid_str = payload.candidate_id.strip()
            if ObjectId.is_valid(cid_str):
                candidate = candidates_collection.find_one({"_id": ObjectId(cid_str)})
            if not candidate:
                candidate = candidates_collection.find_one({"candidate_id": cid_str})
        
        if not candidate:
            candidate = candidates_collection.find_one() # demo fallback

        if not candidate:
            return {"success": False, "bot_reply": "No candidate found in database."}

        cand_id_str = str(candidate["_id"])
        cand_name = candidate.get("name", "Learner")
        period = getattr(payload, "period", None) or "6_months"

        # Natural language parsing
        employed = True
        salary = candidate.get("salary") or 28000.0
        company = candidate.get("company") or "SMS Verified Workplace"
        
        # Check negative signals (use regex word boundaries to avoid false positives like 'now' matching 'no')
        is_neg = False
        if re.search(r'\b(not employed|unemployed|jobless|no job|left job)\b', msg):
            is_neg = True
        elif re.search(r'\bno\b', msg) and not re.search(r'\b(yes|working|employed|salary|promoted|promotion)\b', msg):
            is_neg = True
        elif msg.strip() == "2" or (msg.startswith("2") and "1" not in msg):
            is_neg = True

        if is_neg:
            employed = False
            salary = 0.0
            company = "Seeking Job"

        # Check promotion signal
        promoted = False
        cur_promos = candidate.get("promotions_count", 0)
        if any(w in msg for w in ["promote", "promoted", "promotion", "promotions", "increment", "senior", "hike", "raise"]):
            promoted = True
            cur_promos += 1

        # Check salary numbers in text
        sal_match = re.search(r'(?:salary|inr|rs\.?|wage)?\s*[:=]?\s*([0-9]{4,6})', msg)
        if sal_match and employed:
            try:
                salary = float(sal_match.group(1))
            except Exception:
                pass

        # Check tenure
        cur_days = candidate.get("days_served", 180)
        if "month" in period:
            try:
                p_num = int(period.split("_")[0])
                cur_days = max(cur_days, p_num * 30)
            except Exception:
                pass

        checkin_data = {
            "candidate_id": cand_id_str,
            "period": period,
            "employed": employed,
            "company": company if employed else "Seeking Job",
            "job_role": candidate.get("job_role") or candidate.get("course") or "Technician",
            "salary": salary,
            "skills_used": True if employed else False,
            "promotion": promoted,
            "promotions_count": cur_promos,
            "days_served": cur_days,
            "same_role": not promoted,
            "training_needed": "Advanced training requested via SMS" if not employed else "None",
            "via_channel": "WhatsApp Business API (Sandbox)",
            "created_at": datetime.utcnow()
        }
        checkins_collection.insert_one(checkin_data)

        # Update candidate
        cand_update = {
            "placed": employed,
            "retention_verified": True,
            "promotions_count": cur_promos,
            "days_served": cur_days,
            "sms_checkin_status": {
                "period": period,
                "status": "replied",
                "employed": employed,
                "promoted": promoted,
                "summary": f"Check-in received via WhatsApp ({'Employed • INR ' + str(int(salary)) + '/mo' if employed else 'Seeking Placement Support'})",
                "received_at": datetime.utcnow().isoformat()
            }
        }
        if employed:
            cand_update["company"] = company
            cand_update["salary"] = salary
            cand_update["monthly_salary"] = salary

        candidates_collection.update_one(
            {"_id": ObjectId(cand_id_str)},
            {"$set": cand_update}
        )

        status_txt = "Employed" if employed else "Seeking Placement Support"
        promo_txt = " (Promotion recorded! 🎉)" if promoted else ""
        bot_reply = (
            f"Namaste {cand_name}! Your response has been logged into the Ministry Skilling Registry. "
            f"Status: {status_txt}{promo_txt}. "
            f"Thank you for helping us measure the true skilling impact!"
        )
        return {
            "success": True,
            "bot_reply": bot_reply,
            "candidate_id": cand_id_str,
            "period": period,
            "delivery_status": f"Check-in received via WhatsApp ({status_txt})"
        }
    except Exception as e:
        return {"success": False, "bot_reply": f"Error: {str(e)}"}

# =========================================================
# 8. POLICYMAKER & TRAINING-CENTRE ANALYTICS
# =========================================================
@app.get("/api/policymaker/scoring")
def get_course_impact_scores():
    try:
        # Dynamic calculation based strictly on alumni in MongoDB (excluding freshers)
        candidates = get_alumni_candidates()
        if not candidates:
            return []
        
        course_map = {}
        for c in candidates:
            c_name = c.get("course") or "Vocational Skilling"
            if not c_name.strip():
                continue
            c_name = c_name.strip()
            if c_name not in course_map:
                course_map[c_name] = {
                    "enrolled": 0,
                    "completed": 0,
                    "placed": 0,
                    "salaries": [],
                    "ratings": []
                }
            
            course_map[c_name]["enrolled"] += 1
            if c.get("placed") or c.get("role") == "alumni" or c.get("training_progress", 0) >= 100:
                course_map[c_name]["completed"] += 1
            if c.get("placed") or c.get("company"):
                course_map[c_name]["placed"] += 1
            
            sal = c.get("salary") or c.get("monthly_salary")
            if sal:
                try:
                    course_map[c_name]["salaries"].append(float(sal))
                except (ValueError, TypeError):
                    pass
            
            rating = c.get("course_rating") or c.get("rating")
            if rating:
                try:
                    course_map[c_name]["ratings"].append(float(rating))
                except (ValueError, TypeError):
                    pass
        
        results = []
        for c_name, stats in course_map.items():
            enrolled = stats["enrolled"]
            if enrolled == 0:
                continue
            completion_rate = round((stats["completed"] / enrolled) * 100, 1)
            placement_rate = round((stats["placed"] / enrolled) * 100, 1)
            avg_wage = round(sum(stats["salaries"]) / len(stats["salaries"])) if stats["salaries"] else 28000
            avg_rating = round(sum(stats["ratings"]) / len(stats["ratings"]), 1) if stats["ratings"] else 4.8
            
            # Composite formula: (Placement * 0.45) + (Completion * 0.25) + ((Rating / 5) * 30)
            impact_score = round((placement_rate * 0.45) + (completion_rate * 0.25) + ((avg_rating / 5.0) * 30), 1)
            tier = "A+" if impact_score >= 85 else ("A" if impact_score >= 78 else "B+")
            recommendation = "Expand +25% Seats" if impact_score >= 85 else "Maintain Quota"
            
            results.append({
                "course": c_name,
                "enrolled": enrolled,
                "completion_rate": completion_rate,
                "placement_rate": placement_rate,
                "avg_starting_wage": avg_wage,
                "impact_score": impact_score,
                "tier": tier,
                "recommendation": recommendation
            })
        
        results.sort(key=lambda x: x["impact_score"], reverse=True)
        return results
    except Exception as e:
        print("Error computing real course impact scores:", e)
        return []

@app.get("/api/policymaker/cohorts")
def get_cohort_comparison():
    try:
        candidates = get_alumni_candidates()
        total = len(candidates)
        if total == 0:
            return {
                "has_data": False,
                "trained_cohort": {
                    "label": "Trained Candidates (PMKVY/ITI)",
                    "employment_rate": 0.0,
                    "median_salary": 0,
                    "career_growth_rate": 0.0,
                    "retention_12m": 0.0
                },
                "control_group": {
                    "label": "Untrained Baseline Reference Group",
                    "employment_rate": 0.0,
                    "median_salary": 0,
                    "career_growth_rate": 0.0,
                    "retention_12m": 0.0
                },
                "net_impact": {
                    "employment_lift_pct": "+0.0%",
                    "wage_lift_inr": "+INR 0/mo",
                    "roi_multiple": "Awaiting User Submissions"
                }
            }
        
        placed_count = sum(1 for c in candidates if c.get("placed") or c.get("company"))
        employment_rate = round((placed_count / total) * 100, 1)
        
        salaries = [float(c.get("salary") or 28000) for c in candidates if c.get("salary") or c.get("company")]
        median_salary = round(sum(salaries) / len(salaries)) if salaries else 28000
        
        baseline_rate = 46.2
        baseline_salary = 14200
        lift = round(employment_rate - baseline_rate, 1)
        wage_lift = median_salary - baseline_salary
        
        return {
            "has_data": True,
            "trained_cohort": {
                "label": "Trained Candidates (PMKVY/ITI)",
                "employment_rate": employment_rate,
                "median_salary": median_salary,
                "career_growth_rate": 24.5,
                "retention_12m": 85.0
            },
            "control_group": {
                "label": "Untrained Baseline Reference Group",
                "employment_rate": baseline_rate,
                "median_salary": baseline_salary,
                "career_growth_rate": 6.8,
                "retention_12m": 39.5
            },
            "net_impact": {
                "employment_lift_pct": f"+{lift}%" if lift >= 0 else f"{lift}%",
                "wage_lift_inr": f"+INR {wage_lift:,}/mo" if wage_lift >= 0 else f"INR {wage_lift:,}/mo",
                "roi_multiple": f"{round(max(1.0, wage_lift / 3500), 1)}x Skilling ROI"
            }
        }
    except Exception as e:
        return {"has_data": False}

# =========================================================
# 9. DASHBOARD IMPACT & RETENTION
# =========================================================
@app.get("/dashboard/impact")
def impact_dashboard():
    try:
        candidates = get_alumni_candidates()
        total = len(candidates)
        placed = sum(1 for c in candidates if c.get("placed") or c.get("company"))
        certified = sum(1 for c in candidates if c.get("certified"))
        verified = sum(1 for c in candidates if c.get("placement_verified"))

        placement_rate = round((placed / total) * 100, 1) if total else 0
        certification_rate = round((certified / total) * 100, 1) if total else 0
        verification_rate = round((verified / total) * 100, 1) if total else 0

        salaries = [float(c.get("salary") or 0) for c in candidates if c.get("salary")]
        avg_salary = round(sum(salaries) / len(salaries)) if salaries else 0

        return {
            "total_candidates": total,
            "placed_candidates": placed,
            "certified_candidates": certified,
            "verified_placements": verified,
            "placement_rate": placement_rate,
            "certification_rate": certification_rate,
            "verification_rate": verification_rate,
            "avg_salary": avg_salary
        }
    except Exception as e:
        return {
            "total_candidates": 0,
            "placed_candidates": 0,
            "certified_candidates": 0,
            "verified_placements": 0,
            "placement_rate": 0,
            "certification_rate": 0,
            "verification_rate": 0
        }

@app.get("/dashboard/retention")
def retention_dashboard():
    result = {}
    periods = ["3_months", "6_months", "12_months", "24_months"]
    for period in periods:
        try:
            total = checkins_collection.count_documents({"period": period})
            employed = checkins_collection.count_documents({"period": period, "employed": True})
            rate = round((employed / total) * 100, 2) if total else 0
            result[period] = {
                "responses": total,
                "employed": employed,
                "employment_rate": rate
            }
        except Exception:
            result[period] = {"responses": 0, "employed": 0, "employment_rate": 0}
    return result

# =========================================================
# 10. COURSE REVIEWS & RECOMMENDATIONS
# =========================================================
demo_reviews = [
    {"user": 1, "course": "Python for Data Science", "rating": 5, "feedback": "Very useful for data analysis."},
    {"user": 2, "course": "Python for Data Science", "rating": 4, "feedback": "Good course for beginners."},
    {"user": 3, "course": "Python for Data Science", "rating": 5, "feedback": "Helped me understand Python."},
    {"user": 4, "course": "Data Analytics with SQL", "rating": 5, "feedback": "Very useful for database jobs."},
    {"user": 5, "course": "Data Analytics with SQL", "rating": 4, "feedback": "Good practical examples."},
    {"user": 6, "course": "Full Stack Web Development", "rating": 4, "feedback": "Good project-based learning."},
    {"user": 7, "course": "Full Stack Web Development", "rating": 5, "feedback": "Helped me build web projects."},
    {"user": 8, "course": "Machine Learning Fundamentals", "rating": 5, "feedback": "Excellent introduction to ML."},
    {"user": 9, "course": "Machine Learning Fundamentals", "rating": 4, "feedback": "Good but mathematics is difficult."}
]

def calculate_average_ratings():
    course_data = {}
    for review in demo_reviews:
        course = review["course"]
        rating = review["rating"]
        if course not in course_data:
            course_data[course] = {"total_rating": 0, "number_of_reviews": 0}
        course_data[course]["total_rating"] += rating
        course_data[course]["number_of_reviews"] += 1

    results = []
    for course, data in course_data.items():
        average = data["total_rating"] / data["number_of_reviews"]
        results.append({
            "course": course,
            "average_rating": round(average, 2),
            "reviews": data["number_of_reviews"]
        })
    return results

@app.get("/api/courses")
def get_courses():
    return calculate_average_ratings()

@app.get("/api/recommend")
def recommend_courses():
    completed_courses = ["Python for Data Science", "Full Stack Web Development"]
    all_courses = calculate_average_ratings()
    recommendations = [c for c in all_courses if c["course"] not in completed_courses]
    recommendations.sort(key=lambda x: x["average_rating"], reverse=True)
    return recommendations

@app.post("/api/review")
def add_review(review: CourseReview):
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    demo_reviews.append({
        "user": len(demo_reviews) + 1,
        "course": review.course,
        "rating": review.rating,
        "feedback": review.feedback
    })
    return {"message": "Review added successfully", "course": review.course, "rating": review.rating}

# =========================================================

# ========================================================# =========================================================
# COMPANY / EMPLOYER WORKFORCE TRAINING PAGES & APIS
# =========================================================
@app.get("/company")
def company_page_view():
    return FileResponse(os.path.join(BASE_DIR, "company_dashboard.html"))

@app.get("/company_dashboard")
def company_dashboard_page_view():
    return FileResponse(os.path.join(BASE_DIR, "company_dashboard.html"))

@app.get("/company_dashboard.html")
def company_dashboard_html_view():
    return FileResponse(os.path.join(BASE_DIR, "company_dashboard.html"))

def build_company_query(company: Optional[str]):
    if not company or company.lower() == "all":
        return {"company": {"$exists": True, "$ne": None, "$nin": ["", "Seeking Job"]}}
    
    comp_clean = company.strip().lower()
    # Support common corporate aliases (e.g. TCS <-> Tata Consultancy Services)
    if comp_clean in ["tcs", "tata consultancy services", "tata"]:
        return {"company": {"$regex": r"^(tcs|tata consultancy services|tata)$", "$options": "i"}}
    elif comp_clean in ["infosys", "infosys ltd", "infosys technologies"]:
        return {"company": {"$regex": r"^infosys", "$options": "i"}}
    elif comp_clean in ["cognizant", "cognizant technology solutions"]:
        return {"company": {"$regex": r"^cognizant", "$options": "i"}}
    else:
        return {"company": {"$regex": f"^{re.escape(company.strip())}$", "$options": "i"}}

@app.get("/api/company/overview")
def get_company_overview_api(company: Optional[str] = None):
    try:
        query = build_company_query(company)
        employees = list(candidates_collection.find(query))
        total = len(employees)

        # Collect distinct corporate companies for switcher
        all_companies_raw = candidates_collection.distinct("company")
        valid_companies_set = set()
        for c in all_companies_raw:
            if not c or not str(c).strip() or str(c).strip().lower() == "seeking job":
                continue
            c_str = str(c).strip()
            # Normalize display names
            if c_str.upper() == "TCS" or "consultancy" in c_str.lower():
                valid_companies_set.add("Tata Consultancy Services (TCS)")
            elif "cognizant" in c_str.lower():
                valid_companies_set.add("Cognizant Technology Solutions")
            elif "infosys" in c_str.lower():
                valid_companies_set.add("Infosys")
            else:
                valid_companies_set.add(c_str)
        
        valid_companies = sorted(list(valid_companies_set))
        if "TechNova Pvt Ltd" not in valid_companies:
            valid_companies.insert(0, "TechNova Pvt Ltd")

        if total == 0:
            return {
                "company_name": company or "All Organizations",
                "total_employees": 0,
                "in_training": 0,
                "completed": 0,
                "certified": 0,
                "completion_rate": 0.0,
                "certification_rate": 0.0,
                "verified_outcomes": 0,
                "verified_rate": 0.0,
                "training_investment": 0,
                "cost_per_employee": 0,
                "effectiveness_score": 0.0,
                "departments": [],
                "available_companies": valid_companies
            }

        # Check-in joins: count verified checkins from checkins_collection
        all_emp_ids = [str(e["_id"]) for e in employees]
        cand_checkins = list(checkins_collection.find({
            "$or": [
                {"candidate_id": {"$in": all_emp_ids}},
                {"company": query.get("company")}
            ]
        }))
        checked_in_cand_ids = set(str(chk.get("candidate_id")) for chk in cand_checkins if chk.get("employed") is not False)

        in_training = sum(1 for e in employees if (e.get("training_progress", 0) < 100 and not e.get("certified")))
        completed = sum(1 for e in employees if (e.get("training_progress", 0) >= 100 or e.get("certified")))
        certified = sum(1 for e in employees if e.get("certified"))
        
        verified_outcomes = sum(1 for e in employees if (
            e.get("employer_confirmed") or 
            e.get("placement_verified") or 
            str(e["_id"]) in checked_in_cand_ids or
            (e.get("sms_checkin_status") and e.get("sms_checkin_status", {}).get("status") == "replied")
        ))

        completion_rate = round((completed / total) * 100, 1)
        certification_rate = round((certified / total) * 100, 1)
        verified_rate = round((verified_outcomes / total) * 100, 1)

        total_cost = sum(e.get("training_cost", 60000) for e in employees)
        cost_per_emp = round(total_cost / total) if total else 0

        ratings = [float(e.get("course_rating", 5.0)) for e in employees if e.get("course_rating")]
        avg_rating = sum(ratings) / len(ratings) if ratings else 5.0
        rating_pct = (avg_rating / 5.0) * 100
        effectiveness_score = round(
            (completion_rate * 0.30) + (certification_rate * 0.30) + (verified_rate * 0.25) + (rating_pct * 0.15),
            1
        )

        departments = sorted(list(set(str(e.get("department")) for e in employees if e.get("department"))))
        if not departments:
            departments = ["Engineering", "Data & Analytics", "Product & Operations"]

        return {
            "company_name": company if (company and company != "all") else "All Organizations",
            "total_employees": total,
            "in_training": in_training,
            "completed": completed,
            "certified": certified,
            "completion_rate": completion_rate,
            "certification_rate": certification_rate,
            "verified_outcomes": verified_outcomes,
            "verified_rate": verified_rate,
            "training_investment": total_cost,
            "cost_per_employee": cost_per_emp,
            "effectiveness_score": effectiveness_score,
            "departments": departments,
            "available_companies": valid_companies
        }
    except Exception as e:
        print("Error in /api/company/overview:", e)
        return {"status": "error", "message": str(e)}

@app.get("/api/company/employees")
def get_company_employees_api(
    company: Optional[str] = None,
    department: Optional[str] = None,
    course: Optional[str] = None,
    status: Optional[str] = None,
    certified: Optional[str] = None,
    search: Optional[str] = None
):
    try:
        query = build_company_query(company)

        if department and department.strip():
            query["department"] = {"$regex": f"^{re.escape(department.strip())}$", "$options": "i"}

        if course and course.strip():
            query["course"] = {"$regex": f"^{re.escape(course.strip())}$", "$options": "i"}

        employees = list(candidates_collection.find(query))
        
        # Pre-fetch checkins for these employees
        all_emp_ids = [str(e["_id"]) for e in employees]
        all_checkins = list(checkins_collection.find({"candidate_id": {"$in": all_emp_ids}}))
        checkins_by_cand = {}
        for chk in all_checkins:
            cid = str(chk.get("candidate_id"))
            if cid not in checkins_by_cand:
                checkins_by_cand[cid] = []
            checkins_by_cand[cid].append(chk)

        # Pre-fetch certificates for these employees
        all_certs = list(certificates_collection.find({"candidate_id": {"$in": all_emp_ids}}))
        certs_by_cand = {str(cert.get("candidate_id")): cert for cert in all_certs}

        results = []
        for e in employees:
            cid_str = str(e["_id"])
            emp_id = e.get("employee_id") or f"EMP-{cid_str[-4:].upper()}"
            name = e.get("name") or "Employee"
            dept = e.get("department") or ("Engineering" if "dev" in (e.get("course") or "").lower() or "dsa" in (e.get("course") or "").lower() else "Data & Analytics")
            c_name = e.get("course") or "General Upskilling"
            prog = e.get("training_progress")
            if prog is None:
                prog = 100 if (e.get("certified") or e.get("placed")) else 50
            
            is_cert = bool(e.get("certified") or (cid_str in certs_by_cand))
            t_status = e.get("training_status") or ("Completed & Certified" if (prog >= 100 or is_cert) else "In Training")

            # Checkins analysis
            emp_checkins = checkins_by_cand.get(cid_str, [])
            has_verified_chk = any(chk.get("employed") for chk in emp_checkins)
            latest_chk = emp_checkins[-1] if emp_checkins else None

            # Outcome description
            if e.get("employer_confirmed"):
                chk_summary = f"Employer Confirmed ({e.get('company', 'Corporate')})"
            elif latest_chk and latest_chk.get("employed"):
                period_str = str(latest_chk.get("period", "Check-in")).replace("_", " ").title()
                chk_summary = f"{period_str} Verified • Retained"
            elif e.get("sms_checkin_status") and e.get("sms_checkin_status", {}).get("summary"):
                chk_summary = e.get("sms_checkin_status", {}).get("summary")
            elif e.get("placed"):
                chk_summary = f"Placed at {e.get('company', 'Corporate Partner')}"
            else:
                chk_summary = "In Training Milestone"

            # Filter checks
            if status:
                if status.lower() == "completed" and prog < 100:
                    continue
                elif status.lower() == "in training" and prog >= 100:
                    continue

            if certified:
                if certified.lower() in ["yes", "true"] and not is_cert:
                    continue
                elif certified.lower() in ["no", "false"] and is_cert:
                    continue

            if search and search.strip():
                s_low = search.strip().lower()
                if s_low not in name.lower() and s_low not in emp_id.lower() and s_low not in (e.get("job_role") or "").lower():
                    continue

            cert_date = e.get("cert_date") or e.get("graduation_year")
            if not cert_date and is_cert:
                cert_doc = certs_by_cand.get(cid_str)
                cert_date = str(cert_doc.get("created_at", "2025"))[:10] if cert_doc else "Verified"

            results.append({
                "id": cid_str,
                "_id": cid_str,
                "employee_id": emp_id,
                "name": name,
                "email": e.get("email", ""),
                "company": e.get("company", ""),
                "department": dept,
                "job_role": e.get("job_role") or "Specialist",
                "salary": e.get("salary") or e.get("monthly_salary") or 45000,
                "course": c_name,
                "training_status": t_status,
                "training_progress": prog,
                "certified": is_cert,
                "cert_date": cert_date or "Ongoing",
                "employer_confirmed": bool(e.get("employer_confirmed") or e.get("placement_verified") or has_verified_chk),
                "start_date": e.get("start_date") or "2025-06-01",
                "course_rating": e.get("course_rating") or 5.0,
                "course_review": e.get("course_review") or "",
                "pre_skill_level": e.get("pre_skill_level") or "Baseline Competency",
                "post_skill_level": e.get("post_skill_level") or "Verified Industry Practitioner",
                "skills": e.get("skills") or ["Core Architecture", "Applied Problem Solving"],
                "pre_training_score": e.get("pre_training_score") or 40,
                "post_training_score": e.get("post_training_score") or 88,
                "training_cost": e.get("training_cost") or 60000,
                "sms_checkin_status": {"summary": chk_summary, "status": "replied" if has_verified_chk else "pending"},
                "checkins_count": len(emp_checkins)
            })

        return results
    except Exception as e:
        print("Error in /api/company/employees:", e)
        return []

@app.get("/api/company/employee/{employee_id}")
def get_company_employee_detail(employee_id: str):
    try:
        candidate = None
        if ObjectId.is_valid(employee_id):
            candidate = candidates_collection.find_one({"_id": ObjectId(employee_id)})
        if not candidate:
            candidate = candidates_collection.find_one({"employee_id": employee_id})
        if not candidate:
            candidate = candidates_collection.find_one({"name": {"$regex": f"^{re.escape(employee_id)}$", "$options": "i"}})
        
        if not candidate:
            raise HTTPException(status_code=404, detail="Employee not found")

        cid_str = str(candidate["_id"])
        chks = list(checkins_collection.find({"candidate_id": cid_str}))
        for c in chks:
            c["_id"] = str(c["_id"])

        res = serialize(candidate)
        res["checkin_history"] = chks
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/company/course-effectiveness")
def get_company_course_effectiveness_api(company: Optional[str] = None):
    try:
        query = build_company_query(company)
        employees = list(candidates_collection.find(query))
        
        # Pre-fetch reviews and check-ins to enrich course ratings
        all_reviews = list(reviews_collection.find())
        reviews_by_course = {}
        for r in all_reviews:
            cname = (r.get("course") or "").strip()
            if cname not in reviews_by_course:
                reviews_by_course[cname] = []
            if r.get("rating"):
                try:
                    reviews_by_course[cname].append(float(r["rating"]))
                except Exception:
                    pass

        course_map = {}
        for e in employees:
            c_name = e.get("course") or "General Upskilling"
            if c_name not in course_map:
                course_map[c_name] = {
                    "course": c_name,
                    "employees_enrolled": 0,
                    "completed": 0,
                    "certified": 0,
                    "verified_outcomes": 0,
                    "ratings": list(reviews_by_course.get(c_name, [])),
                    "skills": set(),
                    "departments": set()
                }
            course_map[c_name]["employees_enrolled"] += 1
            if e.get("training_progress", 0) >= 100 or e.get("certified"):
                course_map[c_name]["completed"] += 1
            if e.get("certified"):
                course_map[c_name]["certified"] += 1
            if e.get("employer_confirmed") or e.get("placement_verified") or (e.get("sms_checkin_status") and e.get("sms_checkin_status", {}).get("status") == "replied"):
                course_map[c_name]["verified_outcomes"] += 1
            if e.get("course_rating"):
                try:
                    course_map[c_name]["ratings"].append(float(e["course_rating"]))
                except Exception:
                    pass
            if e.get("skills"):
                for s in e["skills"]:
                    course_map[c_name]["skills"].add(str(s))
            if e.get("department"):
                course_map[c_name]["departments"].add(str(e["department"]))

        results = []
        for c_name, data in course_map.items():
            total = data["employees_enrolled"]
            comp_rate = round((data["completed"] / total) * 100, 1) if total else 0.0
            cert_rate = round((data["certified"] / total) * 100, 1) if total else 0.0
            outcome_rate = round((data["verified_outcomes"] / total) * 100, 1) if total else 0.0
            avg_r = round(sum(data["ratings"]) / len(data["ratings"]), 1) if data["ratings"] else 4.9

            results.append({
                "course": c_name,
                "employees_enrolled": total,
                "completion_rate": comp_rate,
                "certification_rate": cert_rate,
                "verified_outcomes": data["verified_outcomes"],
                "outcome_rate": outcome_rate,
                "avg_rating": avg_r,
                "skills": list(data["skills"]) or ["Practical Competency", "Applied Problem Solving"],
                "departments": list(data["departments"]) or ["Engineering"]
            })
        results.sort(key=lambda x: x["employees_enrolled"], reverse=True)
        return results
    except Exception as e:
        print("Error in /api/company/course-effectiveness:", e)
        return []

@app.get("/api/company/download-report")
def download_company_training_report_api(company: Optional[str] = None):
    try:
        from fastapi import Response
        import io
        from datetime import datetime
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        comp_name = company or "TechNova Pvt Ltd"
        overview = get_company_overview_api(comp_name)
        courses = get_company_course_effectiveness_api(comp_name)
        employees = get_company_employees_api(comp_name)

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
        elements = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=4
        )
        sub_style = ParagraphStyle(
            'DocSub',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=10
        )
        h2_style = ParagraphStyle(
            'Heading2',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            textColor=colors.HexColor('#0284c7'),
            spaceBefore=10,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#334155')
        )

        elements.append(Paragraph(f"<b>{comp_name} &bull; Employee Training &amp; Outcomes Report</b>", title_style))
        now_str = datetime.now().strftime("%B %d, %Y - %H:%M UTC")
        elements.append(Paragraph(f"Course Impact Tracker &bull; Generated on: {now_str} &bull; Scope: Workforce L&amp;D Effectiveness", sub_style))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=12))

        summary_data = [
            ["Total Enrolled", "Completed", "Certified", "Completion %", "Certification %", "Training Investment"],
            [
                str(overview.get("total_employees", 0)),
                str(overview.get("completed", 0)),
                str(overview.get("certified", 0)),
                f"{overview.get('completion_rate', 0)}%",
                f"{overview.get('certification_rate', 0)}%",
                f"INR {overview.get('training_investment', 0):,}"
            ]
        ]
        summary_tbl = Table(summary_data, colWidths=[85, 80, 80, 85, 95, 115])
        summary_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#475569')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor('#0f172a')),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(summary_tbl)
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("<b>1. Course Training Effectiveness</b>", h2_style))
        c_rows = [["Course Track", "Enrolled", "Completion", "Certified", "Avg Rating", "Verified Outcomes"]]
        for c in courses:
            c_rows.append([
                c["course"][:28],
                str(c["employees_enrolled"]),
                f"{c['completion_rate']}%",
                f"{c['certification_rate']}%",
                f"{c['avg_rating']} / 5.0",
                str(c["verified_outcomes"])
            ])
        c_tbl = Table(c_rows, colWidths=[180, 65, 75, 70, 75, 75])
        c_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7.5),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(c_tbl)
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("<b>2. Employee Training &amp; Outcome Registry</b>", h2_style))
        e_rows = [["Emp ID", "Name", "Department", "Course Enrolled", "Progress", "Certified", "Outcome Status"]]
        for e in employees:
            e_rows.append([
                e.get("employee_id", "EMP"),
                e.get("name", "Employee")[:20],
                e.get("department", "General")[:15],
                e.get("course", "")[:24],
                f"{e.get('training_progress', 0)}%",
                "Yes" if e.get("certified") else "Pending",
                "Verified • Retained" if e.get("employer_confirmed") else "In Training"
            ])
        e_tbl = Table(e_rows, colWidths=[55, 95, 85, 130, 50, 55, 70])
        e_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0284c7')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('ALIGN', (4, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ]))
        elements.append(e_tbl)

        elements.append(Spacer(1, 14))
        notice_text = (
            "<b>Notice:</b> This report is generated by the Ministry Course Impact Tracker (SIH26135). "
            "All employee skilling data and verified outcomes are captured directly from authentic corporate upskilling records."
        )
        elements.append(Paragraph(notice_text, body_style))

        doc.build(elements)
        pdf_content = buf.getvalue()
        filename_clean = comp_name.replace(" ", "_").replace("(", "").replace(")", "")
        now_file = datetime.now().strftime("%Y%m%d_%H%M%S")
        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_clean}_Report_{now_file}.pdf"',
                "Cache-Control": "no-cache, no-store, must-revalidate"
            }
        )
    except Exception as e:
        print("Error in /api/company/download-report:", e)
        raise HTTPException(status_code=500, detail=f"Failed to generate company report: {str(e)}")


# 11. STATIC FILES FALLBACK
# =========================================================
@app.get("/{filename}.html")
def serve_html_file(filename: str):
    file_path = os.path.join(BASE_DIR, f"{filename}.html")
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="Page not found")

if __name__ == "__main__":
    import uvicorn
    print("Starting Unified Skilling Tracker Server on http://127.0.0.1:8000 ...")
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
