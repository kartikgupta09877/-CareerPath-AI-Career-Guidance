import os
import sys
import asyncio
import tempfile
import uuid

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import db
from app.core.security import get_password_hash
from app.rag.chunker import document_chunker
from app.rag.embedder import embedder
from app.core.vector_store import vector_store
from app.agents.rag_workflow import rag_agent_workflow
from app.services.resume_service import resume_service
from app.services.job_service import job_service
from app.services.skill_gap_service import skill_gap_service

async def run_tests():
    test_user_id = f"test_user_{uuid.uuid4().hex}"
    test_doc_id = f"doc_resume_{uuid.uuid4().hex}"
    print("=== 1. Testing Database & User Auth ===")
    user_doc = {
        "id": test_user_id,
        "email": f"test-{uuid.uuid4().hex}@example.com",
        "password_hash": get_password_hash("password123"),
        "full_name": "Test Candidate"
    }
    await db.insert_one("users", user_doc)
    fetched_user = await db.find_one("users", {"email": user_doc["email"]})
    assert fetched_user is not None
    print("[OK] User Registration & DB Storage Verified!")

    print("\n=== 2. Testing Document Ingestion & Chunking ===")
    sample_resume_text = """
    ALEX RIVERS
    Software Engineer | alex@university.edu
    
    SKILLS:
    Python, FastAPI, React, JavaScript, SQL, Git, Data Structures & Algorithms.
    
    EXPERIENCE:
    Full-Stack Developer Intern - Tech Solutions Inc. (6 months)
    - Developed high-performance REST APIs using Python FastAPI and React frontend.
    - Optimized database queries reducing page load times by 40%.
    
    PROJECTS:
    CareerPath AI Assistant: Built a Retrieval-Augmented Generation system using Qdrant vector database and LangGraph.
    
    EDUCATION:
    B.Tech Computer Science, State University (2020-2024).
    """
    
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", encoding="utf-8", delete=False) as f:
        test_doc_path = f.name
        f.write(sample_resume_text)

    chunks = document_chunker.chunk_document(
        file_path=test_doc_path,
        user_id=test_user_id,
        document_id=test_doc_id,
        filename="Resume.txt",
        document_type="resume"
    )
    assert len(chunks) > 0
    print(f"[OK] Document chunked into {len(chunks)} chunks!")

    print("\n=== 3. Testing Embedding & Qdrant Vector Store ===")
    texts = [c["text"] for c in chunks]
    embeddings = embedder.embed_texts(texts)
    assert len(embeddings) == len(chunks)

    success = vector_store.upsert_chunks(
        vectors=embeddings,
        payloads=chunks,
        ids=[c["chunk_id"] for c in chunks]
    )
    assert success is True
    print("[OK] Vector embeddings successfully indexed in Qdrant!")

    print("\n=== 4. Testing Retrieval & LangGraph RAG Agent Workflow ===")
    query = "What projects did Alex build and what technologies were used?"
    rag_res = rag_agent_workflow.run(
        query=query,
        user_id=test_user_id
    )
    
    print(f"Query: {query}")
    print(f"Answer:\n{rag_res.get('generated_answer')}")
    print(f"Citations: {rag_res.get('citations')}")
    assert len(rag_res.get('citations', [])) > 0 or "CareerPath" in rag_res.get('generated_answer', '')
    print("[OK] LangGraph RAG Workflow successfully retrieved chunks & generated answer with citations!")

    print("\n=== 5. Testing Grounding Fallback when Info Missing ===")
    missing_query = "What is Alex's driver's license number?"
    rag_missing = rag_agent_workflow.run(
        query=missing_query,
        user_id=test_user_id
    )
    print(f"Query: {missing_query}")
    print(f"Answer: {rag_missing.get('generated_answer')}")
    assert "couldn't find this information" in rag_missing.get('generated_answer', '').lower()
    print("[OK] Strict Grounding Fallback verified!")

    print("\n=== 6. Testing Resume, Job Analysis & Skill Gap ===")
    parsed_res = resume_service.analyze_resume_text(sample_resume_text)
    parsed_job = job_service.analyze_job_text("Software Engineer with Python, React, Docker, AWS, System Design")
    gap_res = skill_gap_service.analyze_gap(parsed_res, parsed_job)
    print(f"Skill Gap Matrix Count: {len(gap_res['skills_matrix'])}")
    print(f"Match Score: {gap_res['overall_match_percentage']}%")
    assert gap_res['overall_match_percentage'] > 0
    print("[OK] Skill Gap Analysis verified!")

    if os.path.exists(test_doc_path):
        os.remove(test_doc_path)
    vector_store.delete_document_chunks(user_id=test_user_id, document_id=test_doc_id)
    await db.delete_one("users", {"id": test_user_id})

    print("\n[SUCCESS] ALL BACKEND END-TO-END TESTS PASSED CLEANLY!")

if __name__ == "__main__":
    asyncio.run(run_tests())
