from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# --- Auth Schemas ---
class UserRegister(BaseModel):
    email: EmailStr
    # BCrypt only processes the first 72 bytes; reject longer passwords instead
    # of silently treating two distinct passwords as equivalent.
    password: str = Field(..., min_length=6, max_length=72)
    full_name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# --- Document Schemas ---
class DocumentResponse(BaseModel):
    id: str
    user_id: str
    filename: str
    file_type: str
    document_type: str
    file_size: int
    status: str # Uploading, Processing, Indexed, Failed
    chunk_count: int = 0
    upload_date: str
    error_message: Optional[str] = None

class DocumentChunkSchema(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: Optional[int] = None
    text: str
    chunk_index: int

class DocumentDetailResponse(DocumentResponse):
    chunks: List[DocumentChunkSchema] = []

# --- Chat & RAG Schemas ---
class CitationSchema(BaseModel):
    document_id: str
    filename: str
    page_number: Optional[int] = None
    chunk_id: Optional[str] = None
    snippet: str
    score: Optional[float] = None

class ChatQueryRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str
    document_ids: Optional[List[str]] = None
    document_type: Optional[str] = None

class ChatMessageResponse(BaseModel):
    id: str
    conversation_id: str
    sender: str # user or assistant
    text: str
    citations: List[CitationSchema] = []
    created_at: str

class ChatResponse(BaseModel):
    conversation_id: str
    message: ChatMessageResponse
    intent: Optional[str] = None

class ConversationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0

# --- Resume & Job Analysis Schemas ---
class ResumeAnalysisResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    filename: str
    skills: List[str] = []
    education: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    experience: List[Dict[str, Any]] = []
    certifications: List[str] = []
    achievements: List[str] = []
    technologies: List[str] = []
    created_at: str

class JobAnalysisRequest(BaseModel):
    job_title: Optional[str] = "Target Job Description"
    job_text: Optional[str] = None
    document_id: Optional[str] = None

class JobAnalysisResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    title: str
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    experience_requirements: str = ""
    education_requirements: str = ""
    technologies: List[str] = []
    responsibilities: List[str] = []
    created_at: str

# --- Skill Gap Matrix ---
class SkillGapItem(BaseModel):
    skill: str
    status: str # Strong, Moderate, Missing
    importance: str # High, Medium, Low
    evidence: str
    recommendation: str

class SkillGapRequest(BaseModel):
    resume_document_id: Optional[str] = None
    job_document_id: Optional[str] = None
    job_text: Optional[str] = None

class SkillGapResponse(BaseModel):
    skills_matrix: List[SkillGapItem] = []
    learning_plan: List[Dict[str, Any]] = []
    overall_match_percentage: int = 0

# --- Interview Prep ---
class InterviewQuestionItem(BaseModel):
    category: str # HR, Technical, Project, DSA, CS Fundamentals, Behavioral
    question: str
    answer_guidance: str
    source_citation: Optional[CitationSchema] = None

class InterviewPrepRequest(BaseModel):
    job_description: Optional[str] = None
    focus_areas: Optional[List[str]] = None

class InterviewPrepResponse(BaseModel):
    questions: List[InterviewQuestionItem] = []
    preparation_tips: List[str] = []

# --- Career Recommendations ---
class RoleRecommendationItem(BaseModel):
    role_title: str
    match_score: int
    why_suitable: str
    missing_skills: List[str] = []
    learning_priorities: List[str] = []

class CareerRecommendationResponse(BaseModel):
    recommendations: List[RoleRecommendationItem] = []

# --- Admin / Debug ---
class SystemStatusResponse(BaseModel):
    backend_status: str = "healthy"
    database: str
    vector_store: str
    total_documents: int
    total_chunks: int
    total_users: int
    total_conversations: int
    embedding_model: str
    llm_model: str

class RetrievalTestRequest(BaseModel):
    query: str
    top_k: int = 5

class RetrievalTestResponse(BaseModel):
    query: str
    chunks_found: int
    results: List[Dict[str, Any]]
    latency_ms: float

# --- CareerPath 2.0 ---
class JobListingCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    company: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=20, max_length=30000)
    location: Optional[str] = None
    salary: Optional[str] = None
    experience_level: Optional[str] = None
    employment_type: Optional[str] = None
    application_url: Optional[str] = None
    posted_date: Optional[str] = None
    expiration_date: Optional[str] = None
    external_id: Optional[str] = None

class JobListingResponse(JobListingCreate):
    id: str
    user_id: str
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    created_at: str

class JobSearchRequest(BaseModel):
    query: Optional[str] = None
    location: Optional[str] = None
    experience_level: Optional[str] = None
    employment_type: Optional[str] = None
    limit: int = Field(default=25, ge=1, le=100)

class JobDiscoveryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)
    location: Optional[str] = Field(default=None, max_length=200)
    country: Optional[str] = Field(default=None, min_length=2, max_length=2)
    page: int = Field(default=1, ge=1, le=20)

class JobMatchResponse(BaseModel):
    id: str
    job_id: str
    compatibility_score: int
    semantic_score: int
    skill_score: int
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_actions: List[str] = []
    explanation: str

class ApplicationCreate(BaseModel):
    job_id: str
    notes: str = Field(default="", max_length=5000)
    status: str = "Saved"
    follow_up_date: Optional[str] = None

class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=5000)
    follow_up_date: Optional[str] = None

class ApplicationResponse(BaseModel):
    id: str
    job_id: str
    status: str
    notes: str = ""
    follow_up_date: Optional[str] = None
    applied_date: Optional[str] = None
    created_at: str
    job: Optional[JobListingResponse] = None

class ApplicationDocumentRequest(BaseModel):
    job_id: str
    document_type: str = Field(pattern="^(cover_letter|resume_summary|application_answers)$")
    question: Optional[str] = Field(default=None, max_length=2000)

class GeneratedDocumentResponse(BaseModel):
    id: str
    job_id: str
    document_type: str
    content: str
    status: str
    created_at: str

class CareerAgentRequest(BaseModel):
    instruction: str = Field(..., min_length=10, max_length=4000)
    approve_saves: bool = False

class CareerAgentResponse(BaseModel):
    id: str
    status: str
    plan: List[str]
    results: List[Dict[str, Any]]
    requires_approval: bool = False

class RoadmapResponse(BaseModel):
    id: str
    target_role: str
    items: List[Dict[str, Any]]
    created_at: str

class ProfileUpdate(BaseModel):
    target_roles: List[str] = Field(default_factory=list, max_length=10)
    preferred_locations: List[str] = Field(default_factory=list, max_length=10)
    experience_level: Optional[str] = Field(default=None, max_length=100)
    employment_types: List[str] = Field(default_factory=list, max_length=10)
    skills: List[str] = Field(default_factory=list, max_length=50)
    salary_expectation: Optional[str] = Field(default=None, max_length=100)
    email_notifications: bool = False
    in_app_notifications: bool = True

class ProfileResponse(ProfileUpdate):
    id: str
    user_id: str
    created_at: str

class NotificationResponse(BaseModel):
    id: str
    title: str
    message: str
    type: str
    scheduled_for: Optional[str] = None
    read: bool = False
    created_at: str

class MockInterviewStartRequest(BaseModel):
    job_id: Optional[str] = None
    role: Optional[str] = Field(default=None, max_length=200)

class MockInterviewStartResponse(BaseModel):
    id: str
    role: str
    questions: List[str]
    created_at: str

class MockInterviewAnswerRequest(BaseModel):
    question_index: int = Field(ge=0, le=20)
    answer: str = Field(..., min_length=10, max_length=10000)

class MockInterviewFeedbackResponse(BaseModel):
    relevance_score: int
    completeness_score: int
    clarity_score: int
    overall_score: int
    feedback: List[str]
