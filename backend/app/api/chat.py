import uuid
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.models.schemas import (
    ChatQueryRequest, ChatResponse, ChatMessageResponse,
    ConversationResponse, CitationSchema
)
from app.core.database import db
from app.agents.rag_workflow import rag_agent_workflow

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])

@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    convs = await db.find_many("conversations", {"user_id": user_id}, sort_key="updated_at", reverse=True)
    
    result = []
    for c in convs:
        msg_count = await db.count("messages", {"conversation_id": c["id"]})
        result.append(ConversationResponse(
            id=c["id"],
            user_id=user_id,
            title=c.get("title", "New Conversation"),
            created_at=c.get("created_at", ""),
            updated_at=c.get("updated_at", c.get("created_at", "")),
            message_count=msg_count
        ))
    return result

@router.get("/conversations/{conversation_id}/messages", response_model=List[ChatMessageResponse])
async def get_messages(conversation_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    conv = await db.find_one("conversations", {"id": conversation_id, "user_id": user_id})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = await db.find_many("messages", {"conversation_id": conversation_id}, sort_key="created_at", reverse=False)
    
    return [
        ChatMessageResponse(
            id=m["id"],
            conversation_id=conversation_id,
            sender=m["sender"],
            text=m["text"],
            citations=[CitationSchema(**c) for c in m.get("citations", [])],
            created_at=m.get("created_at", "")
        )
        for m in messages
    ]

@router.post("/send", response_model=ChatResponse)
async def send_message(payload: ChatQueryRequest, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    
    # 1. Get or Create Conversation
    conv_id = payload.conversation_id
    if not conv_id:
        conv_id = str(uuid.uuid4())
        title_text = payload.message[:35] + ("..." if len(payload.message) > 35 else "")
        await db.insert_one("conversations", {
            "id": conv_id,
            "user_id": user_id,
            "title": title_text,
            "updated_at": datetime.utcnow().isoformat()
        })
    else:
        conv = await db.find_one("conversations", {"id": conv_id, "user_id": user_id})
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        await db.update_one("conversations", {"id": conv_id}, {"updated_at": datetime.utcnow().isoformat()})

    # 2. Save User Message
    user_msg_id = str(uuid.uuid4())
    user_msg_doc = {
        "id": user_msg_id,
        "conversation_id": conv_id,
        "user_id": user_id,
        "sender": "user",
        "text": payload.message,
        "citations": [],
        "created_at": datetime.utcnow().isoformat()
    }
    await db.insert_one("messages", user_msg_doc)

    # 3. Retrieve recent conversation history for multi-turn context
    recent_msgs = await db.find_many("messages", {"conversation_id": conv_id}, sort_key="created_at", reverse=True, limit=6)
    recent_msgs.reverse()
    history = [{"sender": m["sender"], "text": m["text"]} for m in recent_msgs if m["id"] != user_msg_id]

    # 4. Invoke LangGraph RAG Agent Workflow
    rag_result = rag_agent_workflow.run(
        query=payload.message,
        user_id=user_id,
        conversation_history=history,
        document_ids=payload.document_ids,
        document_type=payload.document_type
    )

    answer_text = rag_result.get("generated_answer", "I couldn't find this information in your uploaded documents.")
    citations = rag_result.get("citations", [])

    # 5. Save Assistant Response Message
    asst_msg_id = str(uuid.uuid4())
    asst_msg_doc = {
        "id": asst_msg_id,
        "conversation_id": conv_id,
        "user_id": user_id,
        "sender": "assistant",
        "text": answer_text,
        "citations": citations,
        "intent": rag_result.get("intent"),
        "created_at": datetime.utcnow().isoformat()
    }
    await db.insert_one("messages", asst_msg_doc)

    return ChatResponse(
        conversation_id=conv_id,
        intent=rag_result.get("intent"),
        message=ChatMessageResponse(
            id=asst_msg_id,
            conversation_id=conv_id,
            sender="assistant",
            text=answer_text,
            citations=[CitationSchema(**c) for c in citations],
            created_at=asst_msg_doc["created_at"]
        )
    )

@router.delete("/conversations/{conversation_id}")
async def clear_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user.get("id") or current_user.get("_id"))
    conv = await db.find_one("conversations", {"id": conversation_id, "user_id": user_id})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    await db.delete_one("conversations", {"id": conversation_id, "user_id": user_id})
    # Delete messages
    msgs = await db.find_many("messages", {"conversation_id": conversation_id})
    for m in msgs:
        await db.delete_one("messages", {"id": m["id"]})

    return {"message": "Conversation cleared successfully"}
