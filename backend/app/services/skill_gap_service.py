import logging
from typing import Dict, Any, List
from app.services.resume_service import resume_service
from app.services.job_service import job_service

logger = logging.getLogger(__name__)

class SkillGapService:
    def analyze_gap(self, resume_data: Dict[str, Any], job_data: Dict[str, Any]) -> Dict[str, Any]:
        user_skills = [s.lower() for s in (resume_data.get("skills", []) + resume_data.get("technologies", []))]
        
        required = job_data.get("required_skills", [])
        preferred = job_data.get("preferred_skills", [])

        all_target_skills = []
        for s in required:
            all_target_skills.append((s, "High"))
        for s in preferred:
            if s not in required:
                all_target_skills.append((s, "Medium"))

        if not all_target_skills:
            all_target_skills = [
                ("Python", "High"),
                ("React", "High"),
                ("Docker", "Medium"),
                ("AWS", "Medium"),
                ("System Design", "High"),
                ("SQL / Databases", "High")
            ]

        matrix = []
        matched_count = 0

        for skill_name, importance in all_target_skills:
            s_lower = skill_name.lower()
            
            # Check match status
            is_direct = any(s_lower in u or u in s_lower for u in user_skills)
            
            if is_direct:
                status = "✓ Strong"
                evidence = f"Demonstrated proficiency in {skill_name} listed in resume projects/experience."
                recommendation = f"Maintain strength by building production projects using {skill_name}."
                matched_count += 1
            else:
                # Check moderate match
                is_partial = any(w in " ".join(user_skills) for w in s_lower.split())
                if is_partial:
                    status = "⚠ Moderate"
                    evidence = f"Basic context or related concepts present, but missing dedicated {skill_name} projects."
                    recommendation = f"Build a focused 1-week project showcasing hands-on {skill_name} integration."
                    matched_count += 0.5
                else:
                    status = "✗ Missing"
                    evidence = f"No mention of {skill_name} found in resume skills, experience, or projects."
                    recommendation = f"High priority: Complete targeted tutorial and add a project incorporating {skill_name}."

            matrix.append({
                "skill": skill_name,
                "status": status,
                "importance": importance,
                "evidence": evidence,
                "recommendation": recommendation
            })

        total = len(all_target_skills) or 1
        overall_match = int((matched_count / total) * 100)

        # Learning Plan
        learning_plan = [
            {
                "week": "Week 1: Core Missing Skills",
                "focus": [m["skill"] for m in matrix if "Missing" in m["status"]][:2],
                "action": "Study fundamentals, complete hands-on labs, and create small demo repository."
            },
            {
                "week": "Week 2: Moderate Skill Reinforcement",
                "focus": [m["skill"] for m in matrix if "Moderate" in m["status"]][:2],
                "action": "Integrate missing & moderate skills into a comprehensive full-stack capstone project."
            },
            {
                "week": "Week 3: System Design & Mock Interviews",
                "focus": ["System Design", "Behavioral & Tech Interview Prep"],
                "action": "Practice mock interviews using CareerPath prep generator and refine resume highlights."
            }
        ]

        return {
            "skills_matrix": matrix,
            "learning_plan": learning_plan,
            "overall_match_percentage": min(100, max(10, overall_match))
        }

skill_gap_service = SkillGapService()
