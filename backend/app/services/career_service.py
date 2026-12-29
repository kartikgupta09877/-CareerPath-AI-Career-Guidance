import math
import re
from typing import Any, Dict, List

from app.rag.embedder import embedder


SKILL_TERMS = [
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI", "Django",
    "SQL", "PostgreSQL", "MongoDB", "Docker", "Kubernetes", "AWS", "Azure",
    "GCP", "Git", "REST", "GraphQL", "Redis", "LangChain", "Machine Learning",
    "TensorFlow", "PyTorch", "Java", "C++", "System Design", "CI/CD",
]


def extract_skills(text: str) -> List[str]:
    return [term for term in SKILL_TERMS if re.search(r"\b" + re.escape(term) + r"\b", text or "", re.IGNORECASE)]


def _cosine(left: List[float], right: List[float]) -> float:
    product = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left)) or 1.0
    right_norm = math.sqrt(sum(value * value for value in right)) or 1.0
    return product / (left_norm * right_norm)


class CareerService:
    def match_job(self, resume: Dict[str, Any], job: Dict[str, Any]) -> Dict[str, Any]:
        candidate_skills = {skill.lower(): skill for skill in resume.get("skills", []) + resume.get("technologies", [])}
        job_skills = job.get("required_skills") or extract_skills(job.get("description", ""))
        job_skill_lookup = {skill.lower(): skill for skill in job_skills}
        matching = [display for key, display in job_skill_lookup.items() if key in candidate_skills]
        missing = [display for key, display in job_skill_lookup.items() if key not in candidate_skills]

        skill_score = round((len(matching) / max(1, len(job_skill_lookup))) * 100)
        resume_text = " ".join(resume.get("skills", []) + resume.get("technologies", []) + [
            project.get("description", "") for project in resume.get("projects", []) if isinstance(project, dict)
        ])
        job_text = f"{job.get('title', '')} {job.get('description', '')}"
        semantic_score = round(max(0.0, _cosine(embedder.embed_query(resume_text), embedder.embed_query(job_text))) * 100)
        compatibility_score = round((skill_score * 0.7) + (semantic_score * 0.3))
        actions = [f"Add evidence of {skill} only if you have actual experience with it." for skill in missing[:3]]
        explanation = (
            f"{len(matching)} of {len(job_skill_lookup)} extracted required skills match your saved resume profile. "
            f"The semantic score compares your resume content with this job description."
        )
        return {
            "compatibility_score": compatibility_score,
            "semantic_score": semantic_score,
            "skill_score": skill_score,
            "matching_skills": matching,
            "missing_skills": missing,
            "recommended_actions": actions,
            "explanation": explanation,
        }

    def truthful_document(self, resume: Dict[str, Any], job: Dict[str, Any], document_type: str, question: str = "") -> str:
        name = resume.get("full_name") or "Candidate"
        skills = resume.get("skills", []) + resume.get("technologies", [])
        job_skills = job.get("required_skills") or extract_skills(job.get("description", ""))
        relevant = [skill for skill in skills if skill.lower() in {item.lower() for item in job_skills}]
        projects = [project.get("name", "a project") for project in resume.get("projects", []) if isinstance(project, dict)]
        evidence = ", ".join(relevant[:5]) or "the experience documented in my resume"
        project_text = ", ".join(projects[:2]) or "my documented projects"

        if document_type == "resume_summary":
            return f"{name} is a candidate with documented experience in {evidence}. Relevant resume evidence includes {project_text}."
        if document_type == "application_answers":
            return f"Draft response to: {question or 'application question'}\n\nBased on my resume, I can speak to {evidence}, including work documented in {project_text}. I will provide further detail only from my verified experience."
        return (
            f"Dear Hiring Team,\n\nI am applying for the {job.get('title', 'role')} at {job.get('company', 'your company')}. "
            f"My resume documents experience with {evidence}, including {project_text}. "
            "I would welcome the opportunity to discuss how this verified experience relates to the role.\n\n"
            f"Sincerely,\n{name}\n\nReview required: edit this draft to ensure every statement is accurate before sending."
        )


career_service = CareerService()
