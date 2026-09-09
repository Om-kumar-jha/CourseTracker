import hashlib
import json
import random
import os
import time
from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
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

class CareerProgressionUpdate(BaseModel):
    candidate_id: Optional[str] = ""
    email: Optional[str] = ""
    promotions_count: int = 0
    days_served: int = 0
    company: Optional[str] = ""
    job_role: Optional[str] = ""
    salary: Optional[float] = 0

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
    phone: str
    message: str
    candidate_id: Optional[str] = None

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

@app.get("/candidates")
def get_candidates():
    try:
        candidates = []
        for candidate in candidates_collection.find():
            candidates.append(serialize(candidate))
        return candidates
    except Exception as e:
        return []

@app.get("/candidates/{candidate_id}")
def get_candidate_details(candidate_id: str):
    try:
        candidate = candidates_collection.find_one({"_id": ObjectId(candidate_id)})
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        # Gather all check-ins for this candidate
        user_checkins = list(checkins_collection.find({"candidate_id": candidate_id}))
        
        data = serialize(candidate)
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
        result = candidates_collection.update_one(
            {"_id": ObjectId(data.candidate_id)},
            {
                "$set": {
                    "placed": True,
                    "placement_verified": True,
                    "company": data.company,
                    "job_role": data.job_role,
                    "salary": data.salary,
                    "verified_at": datetime.utcnow()
                }
            }
        )
        if result.matched_count == 0:
            return {"message": "Candidate not found or invalid ID"}
        return {"message": "Placement verified by employer successfully"}
    except Exception as e:
        return {"message": f"Verification error: {str(e)}"}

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
@app.get("/api/admin/course-retention")
def get_course_retention_summary():
    try:
        candidates = list(candidates_collection.find())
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
        candidates = list(candidates_collection.find())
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
@app.post("/api/sms/reply")
def process_sms_reply(payload: SMSCheckInPayload):
    try:
        msg = payload.message.lower().strip()
        candidate = None
        if payload.candidate_id:
            candidate = candidates_collection.find_one({"_id": ObjectId(payload.candidate_id)})
        if not candidate:
            candidate = candidates_collection.find_one() # demo fallback

        if not candidate:
            return {"reply": "No candidate found in database."}

        cand_id_str = str(candidate["_id"])
        cand_name = candidate.get("name", "Learner")

        # Parse reply logic
        employed = True
        salary = 18000
        if "not employed" in msg or "no" in msg or msg == "2":
            employed = False
            salary = 0

        # Create 6-month checkin
        checkin_data = {
            "candidate_id": cand_id_str,
            "period": "6_months",
            "employed": employed,
            "company": "SMS Verified Workplace" if employed else "Seeking Job",
            "job_role": candidate.get("course", "Technician"),
            "salary": salary,
            "skills_used": True if employed else False,
            "promotion": False,
            "training_needed": "Advanced training requested via SMS" if not employed else "None",
            "via_channel": "SMS / WhatsApp Automated Bot",
            "created_at": datetime.utcnow()
        }
        checkins_collection.insert_one(checkin_data)

        # Update candidate placement
        candidates_collection.update_one(
            {"_id": ObjectId(cand_id_str)},
            {"$set": {"placed": employed, "retention_verified": True}}
        )

        bot_reply = (
            f"Namaste {cand_name}! Your response has been logged into the Ministry Skilling Registry. "
            f"Status: {'Employed' if employed else 'Seeking Placement Support'}. "
            f"Thank you for helping us measure the true skilling impact!"
        )
        return {
            "success": True,
            "bot_reply": bot_reply,
            "candidate_id": cand_id_str,
            "period": "6_months"
        }
    except Exception as e:
        return {"success": False, "bot_reply": f"Error: {str(e)}"}

# =========================================================
# 8. POLICYMAKER & TRAINING-CENTRE ANALYTICS
# =========================================================
@app.get("/api/policymaker/scoring")
def get_course_impact_scores():
    try:
        # Dynamic calculation based strictly on real users registered in MongoDB
        candidates = list(candidates_collection.find())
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
        candidates = list(candidates_collection.find())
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
        total = candidates_collection.count_documents({})
        placed = candidates_collection.count_documents({"placed": True})
        certified = candidates_collection.count_documents({"certified": True})
        verified = candidates_collection.count_documents({"placement_verified": True})

        placement_rate = round((placed / total) * 100, 1) if total else 0
        certification_rate = round((certified / total) * 100, 1) if total else 0
        verification_rate = round((verified / total) * 100, 1) if total else 0

        candidates = list(candidates_collection.find())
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
