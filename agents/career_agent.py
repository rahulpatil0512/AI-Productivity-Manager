import logging
import os
from datetime import datetime
from config import RESUMES_FILE, DATA_DIR
from storage.json_store import read_data, write_data
from services.llm_service import ask_llm, ask_llm_json

CAREER_APPS_FILE = os.path.join(DATA_DIR, "career_applications.json")

logger = logging.getLogger(__name__)

MOCK_JOB_LISTINGS = [
    {
        "id": "job_001",
        "title": "Software Engineering Intern",
        "company": "TechCorp GmbH",
        "location": "Berlin, Germany (Hybrid)",
        "link": "https://techcorp.example.com/jobs/001",
        "type": "internship",
        "skills": ["Python", "FastAPI", "REST APIs", "Git"],
        "description": "Work on backend systems with a modern Python stack.",
    },
    {
        "id": "job_002",
        "title": "Data Science Intern",
        "company": "AnalyticsAG",
        "location": "Munich, Germany (Remote)",
        "link": "https://analyticsag.example.com/jobs/ds01",
        "type": "internship",
        "skills": ["Python", "Pandas", "ML", "SQL"],
        "description": "Apply ML models to real-world business data.",
    },
    {
        "id": "job_003",
        "title": "Junior Backend Developer",
        "company": "StartupX",
        "location": "Stuttgart, Germany",
        "link": "https://startupx.example.com/careers",
        "type": "full-time",
        "skills": ["Python", "Django", "PostgreSQL", "Docker"],
        "description": "Build scalable APIs for a B2B SaaS platform.",
    },
    {
        "id": "job_004",
        "title": "AI Research Intern",
        "company": "ResearchLab EU",
        "location": "Remote",
        "link": "https://researchlab.example.com/ai-intern",
        "type": "internship",
        "skills": ["Python", "PyTorch", "LLMs", "Research"],
        "description": "Explore cutting-edge NLP and generative AI research.",
    },
    {
        "id": "job_005",
        "title": "DevOps Intern",
        "company": "CloudBase",
        "location": "Frankfurt, Germany",
        "link": "https://cloudbase.example.com/jobs",
        "type": "internship",
        "skills": ["Docker", "Kubernetes", "CI/CD", "Linux"],
        "description": "Maintain and improve deployment pipelines.",
    },
]


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("search", "find", "get", "list", "look"):
        return _search_jobs(entities, user_message)
    elif action in ("apply", "track"):
        return _track_application(entities, user_message)
    elif action in ("status", "applications"):
        return _application_status()
    else:
        return _search_jobs(entities, user_message)


def _search_jobs(entities: dict, user_message: str) -> str:
    """Search and rank jobs based on the user's resume."""
    resumes = read_data(RESUMES_FILE)
    resume_skills = []
    if isinstance(resumes, list) and resumes:
        # Use the most recently added resume's skills
        latest = resumes[-1]
        resume_skills = latest.get("skills", [])

    job_type = entities.get("type") or entities.get("job_type") or ""
    keyword = (entities.get("title") or entities.get("keyword") or "").lower()

    listings = MOCK_JOB_LISTINGS.copy()

    # Filter by type/keyword
    if job_type:
        listings = [j for j in listings if job_type.lower() in j["type"].lower()]
    if keyword:
        listings = [j for j in listings if keyword in j["title"].lower() or keyword in j["description"].lower()]

    # Score jobs by skill overlap
    scored = []
    for job in listings:
        job_skills = [s.lower() for s in job.get("skills", [])]
        user_skills_lower = [s.lower() for s in resume_skills]
        overlap = len(set(job_skills) & set(user_skills_lower))
        score = round((overlap / max(len(job_skills), 1)) * 100)
        scored.append({**job, "match_score": score, "skill_overlap": overlap})

    scored.sort(key=lambda x: x["match_score"], reverse=True)

    if not scored:
        return "No jobs found. Try different keywords."

    lines = ["🔍 *Top job matches for you:*\n"]
    for job in scored[:4]:
        bar = "█" * (job["match_score"] // 20) + "░" * (5 - job["match_score"] // 20)
        lines.append(
            f"*{job['title']}* — {job['company']}\n"
            f"📍 {job['location']} | 🎯 Match: {bar} {job['match_score']}%\n"
            f"🔗 {job['link']}\n"
        )

    return "\n".join(lines)


def _track_application(entities: dict, user_message: str) -> str:
    """Record a job application."""
    applications = read_data(CAREER_APPS_FILE)
    if not isinstance(applications, list):
        applications = []

    company = entities.get("company") or entities.get("title") or user_message[:50]
    application = {
        "id": f"app_{int(datetime.now().timestamp())}",
        "company": company,
        "applied_at": datetime.now().isoformat(),
        "status": "applied",
    }
    applications.append(application)
    write_data(CAREER_APPS_FILE, applications)
    return f"📝 Tracked application to *{company}*. Good luck! 🤞"


def _application_status() -> str:
    """Show all tracked applications."""
    applications = read_data(CAREER_APPS_FILE)
    if not isinstance(applications, list) or not applications:
        return "No applications tracked yet. Use 'apply to [company]' to track one."

    lines = ["📊 *Your applications:*"]
    for app in applications[-8:]:
        status_icon = {"applied": "📤", "interview": "🎤", "offer": "🎉", "rejected": "❌"}.get(
            app.get("status", "applied"), "📤"
        )
        lines.append(f"{status_icon} {app['company']} — {app.get('status', 'applied')}")
    return "\n".join(lines)


def get_top_jobs(limit: int = 3) -> list[dict]:
    """Public helper: return top job listings."""
    return MOCK_JOB_LISTINGS[:limit]
