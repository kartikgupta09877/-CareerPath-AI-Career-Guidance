import unittest

from app.services.career_service import career_service
import app.services.career_service as service_module


class CareerServiceTests(unittest.TestCase):
    def setUp(self):
        self.original_embed = service_module.embedder.embed_query
        service_module.embedder.embed_query = lambda text: [1.0, 0.0] if "Python" in text else [0.0, 1.0]
        self.resume = {
            "full_name": "Test Candidate",
            "skills": ["Python", "React"],
            "technologies": [],
            "projects": [{"name": "Verified Project", "description": "Python application"}],
        }
        self.job = {
            "title": "Python Engineer",
            "company": "Example Co",
            "description": "Build Python services with Docker",
            "required_skills": ["Python", "Docker"],
        }

    def tearDown(self):
        service_module.embedder.embed_query = self.original_embed

    def test_match_is_explainable(self):
        result = career_service.match_job(self.resume, self.job)
        self.assertIn("Python", result["matching_skills"])
        self.assertIn("Docker", result["missing_skills"])
        self.assertGreaterEqual(result["compatibility_score"], 0)
        self.assertLessEqual(result["compatibility_score"], 100)

    def test_cover_letter_is_review_required_and_uses_resume_evidence(self):
        draft = career_service.truthful_document(self.resume, self.job, "cover_letter")
        self.assertIn("Review required", draft)
        self.assertIn("Python", draft)
        self.assertIn("Verified Project", draft)


if __name__ == "__main__":
    unittest.main()
