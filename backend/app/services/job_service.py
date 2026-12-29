import logging
import json
import re
from typing import Dict, Any
from app.agents.rag_workflow import call_llm

logger = logging.getLogger(__name__)

class JobService:
    def analyze_job_text(self, job_text: str, title: str = "Target Job Description") -> Dict[str, Any]:
        prompt = (
            "Analyze the following job description text and extract structured details into JSON.\n\n"
            f"JOB TEXT:\n{job_text}\n\n"
            "Return JSON matching exact format:\n"
            "{\n"
            '  "title": "Software Engineer",\n'
            '  "required_skills": ["Python", "FastAPI", "Docker"],\n'
            '  "preferred_skills": ["AWS", "Kubernetes", "Redis"],\n'
            '  "experience_requirements": "1-3 years of full-stack development experience",\n'
            '  "education_requirements": "Bachelor\'s degree in Computer Science or equivalent",\n'
            '  "technologies": ["Python", "React", "PostgreSQL"],\n'
            '  "responsibilities": ["Design and build scalable APIs", "Collaborate with cross-functional team"]\n'
            "}"
        )

        response_str = call_llm(prompt, "You are a tech recruiter parsing job postings into JSON.")

        parsed = None
        if response_str:
            try:
                json_match = re.search(r'\{.*\}', response_str, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group(0))
            except Exception as e:
                logger.error(f"Error parsing LLM job JSON: {e}")

        if not parsed:
            parsed = self._extract_fallback(job_text, title)

        return parsed

    def _extract_fallback(self, text: str, default_title: str) -> Dict[str, Any]:
        tech_keywords = [
            "Python", "JavaScript", "TypeScript", "React", "Node.js", "Java", "C++", "Docker",
            "Kubernetes", "AWS", "FastAPI", "SQL", "MongoDB", "PostgreSQL", "Git", "System Design",
            "GraphQL", "Redis", "REST API", "Microservices"
        ]
        found = [t for t in tech_keywords if re.search(r'\b' + re.escape(t) + r'\b', text, re.IGNORECASE)]

        req_skills = found[:5] if len(found) >= 5 else (found + ["Problem Solving", "Data Structures"])
        pref_skills = found[5:] if len(found) > 5 else ["AWS Cloud", "CI/CD Pipelines", "Docker Containers"]

        return {
            "title": default_title,
            "required_skills": req_skills,
            "preferred_skills": pref_skills,
            "experience_requirements": "0-2 years of software engineering experience or relevant internships",
            "education_requirements": "B.Tech / B.E. / B.S. in Computer Science, IT, or related technical field",
            "technologies": found if found else ["Python", "React", "FastAPI", "Docker"],
            "responsibilities": [
                "Develop high-performance RESTful APIs and modern frontend interfaces.",
                "Participate in code reviews, testing, and continuous integration.",
                "Collaborate with engineering leadership to optimize system performance."
            ]
        }

job_service = JobService()
