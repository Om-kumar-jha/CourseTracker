# Course Impact Tracker (SIH26135)
### Skilling & Vocational Outcomes Platform — Government of Maharashtra

Course Impact Tracker is an end-to-end skilling verification, candidate lifecycle tracking, and investment analytics platform designed for the Smart India Hackathon (SIH26135). It replaces unverified initial placement claims with evidence-based, 24-month post-skilling career retention and wage progression tracking.


### 6. 🏢 Company / Employer Workforce Training Module (`company_dashboard.html`)
- **Core Purpose**: Enables organizations to track whether corporate training investments made for their employees produced verified competencies, course completions, industry certifications, and measurable workplace retention.
- **Key Capabilities**:
  - **Company Overview**: Real-time KPI cards for enrolled employees, active trainees, completions, certifications, and verified outcomes.
  - **Employee Training Table**: Multi-filter searchable registry across department, course track, training status, and certification.
  - **Training Effectiveness**: Chart.js analytics tracking syllabus completion vs official certification, plus Before vs After training skill competency uplift benchmarks.
  - **Training Investment Analysis**: Budget tracking, cost per trained employee, and weighted Training Effectiveness Index.
  - **Employee Detail Modal**: Full 5-stage candidate lifecycle view (`journey.html` integration), pre/post skill profile, and milestone check-in trail.
  - **Course Effectiveness Matrix**: Course-wise comparison across enrolled workforce, completion rate, certification rate, and star reviews.
  - **Official PDF Report**: Downloadable workforce training summary generated via ReportLab (`/api/company/download-report`).
  - **Demo Organization**: Pre-seeded with **TechNova Pvt Ltd** (`EMP001`–`EMP004`) and multi-tenant support for **Tata Consultancy Services**.

---

## 👥 Multi-Role Portals & Access Control

The platform features tailored experiences and role-based access control for four distinct user archetypes and an administrative tier:

1. **🎓 Fresher (Student / Job Seeker)**
   - **Entry**: `index1.html` (Select *Fresher*)
   - **Destinations**: `profile.html`, `courses.html`
   - **Capabilities**: Profile setup, education history, browsing AI-recommended courses, enrolling in PMKVY 4.0 voucher tracks, and submitting peer course reviews.
   - **Data Policy**: Enrolled freshers are strictly excluded from alumni placement rates, certification rates, and investment analysis until they graduate.

2. **🏛️ Alumni (Graduated Learner)**
   - **Entry**: `index1.html` (Select *Alumni*)
   - **Destinations**: `alumni_details.html`, `alumni.html`, `journey.html`, `profile.html`
   - **Capabilities**: Register graduation credentials, mentor freshers with direct in-platform chat, update salary, track full Employment History across past & current companies, dynamic service duration calculation without overlapping double-counts, promotion tracking with progression history, interactive chronological career timeline, view verified career report modal, and download professional PDF resume.

3. **📋 Official / Training Centre Staff**
   - **Entry**: `index1.html` (Select *Official / Centre*)
   - **Protected Destination**: `admin.html` (Skilling & Course Impact Analysis)
   - **Access Control**: Strict server-side and client-side authentication guard. Unauthorized users are immediately redirected to `index1.html`.
   - **Audit Scoping**: Officials review candidate progression in read-only **Official Inspection Mode** (candidate progress editing is restricted).

4. **💼 Employer (Corporate Placement Partner)**
   - **Entry**: `index1.html` (Select *Employer*)
   - **Destination**: `employer.html` (Employer Placement Verification Portal)
   - **Capabilities**: Endorse and confirm candidate placements via direct invite links (`?candidate_id=...`) or registry search. Submits company name, designation, monthly starting wage, start date, and appointment category. Writing this endorsement transitions Stage 4 on `journey.html` to **Employer Confirmed**.

5. **🛡️ Administrative Reporting Tier**
   - **Entry**: `admin_login.html` (Top-right navigation on all pages)
   - **Credentials**: Username `OM@26135_loop`, Password `LogicLoop@#26135`
   - **Destination**: `admin_dashboard.html`
   - **Capabilities**: Live course ranking by retention rate and star ratings, automated investment status ("Performing well", "Needs review", "Insufficient data"), and official PDF report generation.

---

## ⚖️ Hackathon Feature Matrix: Live (Production) vs. Mocked (Sandbox)

To provide complete transparency to hackathon judges and evaluators, this table outlines which components are fully wired to live infrastructure versus simulated in sandbox mode:

| Feature / Subsystem | Implementation Status | Technical Details |
| :--- | :---: | :--- |
| **User & Role Authentication** | 🟢 **LIVE / PRODUCTION** | Full multi-role login/signup with MongoDB Atlas session management, role-based routing, and route access guards. |
| **Employer Placement Confirmation** | 🟢 **LIVE / PRODUCTION** | `POST /employer/verify-placement` updates candidate records with company, role, salary, and start date; reflects immediately in candidate lifecycle. |
| **Candidate Lifecycle (5 Stages)** | 🟢 **LIVE / PRODUCTION** | Progression tracked live: Enrolment &rarr; Training &rarr; Certification &rarr; Placement &rarr; 24-Month Follow-ups, with promotions and tenure tracking. |
| **Investment Analytics & KPIs** | 🟢 **LIVE / PRODUCTION** | `/dashboard/impact`, `/api/admin/course-retention`, and `/api/policymaker/scoring` aggregate real MongoDB candidate and check-in records. |
| **Fresher Exclusion Policy** | 🟢 **LIVE / PRODUCTION** | Programmatic filtering (`get_alumni_candidates()`) strictly excludes enrolled freshers from placement rates, certification rates, and wage averages. |
| **Dynamic Course Peer Ratings** | 🟢 **LIVE / PRODUCTION** | `/api/courses/registered` computes live crowdsourced average star ratings and learner counts across user submissions. |
| **Official PDF Report Generation** | 🟢 **LIVE / PRODUCTION** | `/api/admin/download-report` generates high-fidelity investment outcome reports using WeasyPrint (HTML-to-PDF) with an automated ReportLab fallback. |
| **Blockchain Scholarship Ledger** | 🟢 **LIVE / PRODUCTION** | SHA-256 cryptographic block hashing (`/api/donations/donate`) creating an immutable donation and scholarship grant audit trail. |
| **DigiLocker / Aadhaar Verification** | 🟡 **MOCKED / SANDBOX** | Simulates DigiLocker OAuth / consent handshake with visual status feedback for hackathon demo purposes. |
| **WhatsApp & SMS Outreach Bot** | 🟡 **SANDBOX INTEGRATION** | End-to-end two-way webhook integration: `/api/sms/send-prompt` dispatches prompts; `/api/sms/reply` parses natural language replies ("employed", "promoted", salary) and writes verified check-in documents to MongoDB. |
| **Untrained Baseline Control Group** | 🔵 **MODELED BENCHMARK** | NSSO Periodic Labour Force Survey (PLFS 2023-24) vocational control cohort (46.2% employment, INR 14,200/mo wage, 39.5% retention) used as documented reference dataset for counterfactual net lift calculations. |

---

## 🚀 Quick Hackathon Demo Credentials

For rapid evaluation, use these pre-configured demo credentials on `index1.html`:

- **Official / Training Centre**:
  - Email: `official@skilling.gov.in`
  - Password: `Official@123`
  - Role: `Official / Centre` &rarr; Opens `admin.html`
- **Company / Employer L&D (TechNova Pvt Ltd)**:
  - Email: `hr@technova.com`
  - Password: `Company@123`
  - Role: `Employer` &rarr; Opens `company_dashboard.html`
- **Employer / Corporate Recruiter (Tata Consultancy Services)**:
  - Email: `recruiter@tcs.com`
  - Password: `Employer@123`
  - Role: `Employer` &rarr; Opens `employer.html`
- **Super Administrator**:
  - Portal: Click **`🛡️ Admin`** in the top navigation bar
  - Username: `OM@26135_loop`
  - Password: `LogicLoop@#26135`
  - Portal &rarr; Opens `admin_dashboard.html`

---

## 🛠️ Local Development & Deployment

### Requirements
- Python 3.10+
- MongoDB Atlas (or local MongoDB 6.0+)
- Pip packages: `fastapi`, `uvicorn`, `pymongo`, `pydantic`, `python-dotenv`, `reportlab`, `weasyprint`

### Running the Application
```bash
# Clone the repository
git clone https://github.com/Om-kumar-jha/CourseTracker.git
cd CourseTracker/skilling-tracker-main

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn main:app --reload --port 8000
```
Open [http://127.0.0.1:8000/index1.html](http://127.0.0.1:8000/index1.html) in your browser.

---

## 🌐 Live Production Deployment
- **Deployment URL**: [https://coursetracker-xsw3.onrender.com/](https://coursetracker-xsw3.onrender.com/)
- **Repository**: [https://github.com/Om-kumar-jha/CourseTracker](https://github.com/Om-kumar-jha/CourseTracker)
