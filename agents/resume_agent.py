import logging
from datetime import datetime
from config import RESUMES_FILE
from storage.json_store import read_data, write_data
from services.llm_service import ask_llm, ask_llm_json

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("add", "upload", "parse", "save"):
        return _parse_and_save(user_message)
    elif action in ("list", "show", "view"):
        return _list_resumes()
    elif action in ("skills",):
        return _show_skills()
    else:
        return _list_resumes()


def _parse_and_save(resume_text: str) -> str:
    """Parse resume text and store structured data."""
    if len(resume_text) < 50:
        return (
            "Please paste your resume text so I can parse it. "
            "Or send it as a message starting with 'Resume:'"
        )

    parsed = ask_llm_json(
        f"""Parse this resume and extract structured info:

{resume_text[:3000]}

Respond with JSON:
{{
  "name": "...",
  "email": "...",
  "skills": ["skill1", "skill2"],
  "experience": [{{"role": "...", "company": "...", "duration": "..."}}],
  "projects": [{{"name": "...", "description": "...", "tech": ["..."]}}],
  "education": [{{"degree": "...", "institution": "...", "year": "..."}}]
}}""",
        system="You are a resume parser. Extract structured data from resume text. JSON only.",
        max_tokens=1500,
    )

    if not parsed:
        return "Couldn't parse the resume. Please make sure it's readable text."

    resumes = read_data(RESUMES_FILE)
    if not isinstance(resumes, list):
        resumes = []

    entry = {
        "id": f"res_{int(datetime.now().timestamp())}",
        "created_at": datetime.now().isoformat(),
        "raw_text": resume_text[:5000],
        **parsed,
    }
    resumes.append(entry)
    write_data(RESUMES_FILE, resumes)

    skills_str = ", ".join(parsed.get("skills", [])[:8])
    projects_count = len(parsed.get("projects", []))
    exp_count = len(parsed.get("experience", []))

    return (
        f"✅ Resume saved for *{parsed.get('name', 'you')}*\n"
        f"🛠 Skills: {skills_str}\n"
        f"💼 Experience: {exp_count} role(s) | Projects: {projects_count}"
    )


def _list_resumes() -> str:
    """List stored resumes."""
    resumes = read_data(RESUMES_FILE)
    if not isinstance(resumes, list) or not resumes:
        return "No resumes saved yet. Send your resume text and I'll parse it."

    lines = [f"📄 *{len(resumes)} resume(s) saved:*"]
    for r in resumes:
        name = r.get("name", "Unknown")
        skills = len(r.get("skills", []))
        created = r.get("created_at", "")[:10]
        lines.append(f"• {name} | {skills} skills | Added {created}")
    return "\n".join(lines)


def _show_skills() -> str:
    """Show skills from the latest resume."""
    resumes = read_data(RESUMES_FILE)
    if not isinstance(resumes, list) or not resumes:
        return "No resume found. Add your resume first."
    latest = resumes[-1]
    skills = latest.get("skills", [])
    if not skills:
        return "No skills found in your resume."
    return f"🛠 *Your skills:*\n" + "\n".join(f"• {s}" for s in skills)


def get_latest_resume() -> dict:
    """Public helper: return the most recent resume."""
    resumes = read_data(RESUMES_FILE)
    if isinstance(resumes, list) and resumes:
        return resumes[-1]
    return {}
