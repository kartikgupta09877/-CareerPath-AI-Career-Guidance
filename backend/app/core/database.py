import logging
import uuid
import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.core.config import settings

logger = logging.getLogger(__name__)

# Fallback persistent storage if MongoDB is unavailable
class FileOrInMemoryStore:
    def __init__(self, storage_dir: str = "local_storage"):
        self.storage_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), storage_dir)
        os.makedirs(self.storage_dir, exist_ok=True)
        self.data: Dict[str, Dict[str, Dict[str, Any]]] = {
            "users": {},
            "documents": {},
            "conversations": {},
            "messages": {},
            "resumes": {},
            "jobs": {},
            "skill_gaps": {},
            "interviews": {},
            "user_profiles": {},
            "job_listings": {},
            "job_matches": {},
            "applications": {},
            "generated_documents": {},
            "roadmaps": {},
            "agent_tasks": {},
            "interview_sessions": {},
            "notifications": {}
        }
        self._load_all()

    def _get_file_path(self, collection_name: str) -> str:
        return os.path.join(self.storage_dir, f"{collection_name}.json")

    def _load_all(self):
        for col in self.data.keys():
            path = self._get_file_path(col)
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        self.data[col] = json.load(f)
                except Exception as e:
                    logger.error(f"Error loading local store {col}: {e}")

    def _save_col(self, collection_name: str):
        path = self._get_file_path(collection_name)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.data.get(collection_name, {}), f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving local store {collection_name}: {e}")

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        col_data = self.data.get(collection, {})
        for item in col_data.values():
            match = True
            for k, v in query.items():
                if k in ("id", "_id"):
                    if item.get("id") != v and item.get("_id") != v:
                        match = False
                        break
                elif item.get(k) != v:
                    match = False
                    break
            if match:
                return dict(item)
        return None

    def find(self, collection: str, query: Dict[str, Any], sort_key: Optional[str] = None, reverse: bool = False) -> List[Dict[str, Any]]:
        col_data = self.data.get(collection, {})
        results = []
        for item in col_data.values():
            match = True
            for k, v in query.items():
                if k in ("id", "_id"):
                    if item.get("id") != v and item.get("_id") != v:
                        match = False
                        break
                elif item.get(k) != v:
                    match = False
                    break
            if match:
                results.append(dict(item))
        if sort_key:
            results.sort(key=lambda x: str(x.get(sort_key, "")), reverse=reverse)
        return results

    def insert_one(self, collection: str, document: Dict[str, Any]) -> Dict[str, Any]:
        if collection not in self.data:
            self.data[collection] = {}
        if "id" not in document and "_id" not in document:
            document["id"] = str(uuid.uuid4())
        doc_id = str(document.get("id") or document.get("_id"))
        document["_id"] = doc_id
        document["id"] = doc_id
        if "created_at" not in document:
            document["created_at"] = datetime.utcnow().isoformat()
        self.data[collection][doc_id] = document
        self._save_col(collection)
        return document

    def update_one(self, collection: str, query: Dict[str, Any], update: Dict[str, Any]) -> bool:
        doc = self.find_one(collection, query)
        if not doc:
            return False
        doc_id = doc["_id"]
        set_data = update.get("$set", update)
        for k, v in set_data.items():
            doc[k] = v
        doc["updated_at"] = datetime.utcnow().isoformat()
        self.data[collection][doc_id] = doc
        self._save_col(collection)
        return True

    def delete_one(self, collection: str, query: Dict[str, Any]) -> bool:
        doc = self.find_one(collection, query)
        if not doc:
            return False
        doc_id = doc["_id"]
        if doc_id in self.data.get(collection, {}):
            del self.data[collection][doc_id]
            self._save_col(collection)
            return True
        return False

    def count_documents(self, collection: str, query: Dict[str, Any]) -> int:
        return len(self.find(collection, query))

local_db = FileOrInMemoryStore()

db_client = None
mongo_db = None
is_mongo_connected = False

async def init_db():
    global db_client, mongo_db, is_mongo_connected
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        db_client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=2000)
        await db_client.admin.command('ping')
        mongo_db = db_client[settings.MONGODB_DB_NAME]
        # Ownership and duplicate-prevention indexes for CareerPath 2.0 collections.
        await mongo_db["job_listings"].create_index([("user_id", 1), ("external_id", 1)], sparse=True)
        await mongo_db["job_listings"].create_index([("user_id", 1), ("application_url", 1)], sparse=True)
        await mongo_db["applications"].create_index([("user_id", 1), ("job_id", 1)], unique=True)
        await mongo_db["job_matches"].create_index([("user_id", 1), ("job_id", 1)], unique=True)
        await mongo_db["notifications"].create_index([("user_id", 1), ("read", 1), ("scheduled_for", 1)])
        is_mongo_connected = True
        logger.info("Connected to MongoDB successfully!")
    except Exception as e:
        logger.warning(f"MongoDB connection failed: {e}. Using local JSON/In-Memory database store.")
        is_mongo_connected = False

def get_db_service():
    """Unified Database Service supporting MongoDB or Local File Store"""
    class DBService:
        def _prepare_mongo_query(self, query: dict) -> dict:
            try:
                from bson.objectid import ObjectId
            except ImportError:
                return query

            new_query = {}
            for k, v in query.items():
                if k in ("id", "_id") and isinstance(v, str):
                    conditions = [{"id": v}, {"_id": v}]
                    if ObjectId.is_valid(v):
                        conditions.append({"_id": ObjectId(v)})
                    new_query["$or"] = conditions
                else:
                    new_query[k] = v
            return new_query

        async def find_one(self, collection: str, query: dict):
            if is_mongo_connected and mongo_db is not None:
                m_query = self._prepare_mongo_query(query)
                doc = await mongo_db[collection].find_one(m_query)
                if doc:
                    doc["_id"] = str(doc["_id"])
                    if "id" not in doc:
                        doc["id"] = doc["_id"]
                return doc
            return local_db.find_one(collection, query)

        async def find_many(self, collection: str, query: dict, sort_key: str = None, reverse: bool = True, limit: int = 100):
            if is_mongo_connected and mongo_db is not None:
                m_query = self._prepare_mongo_query(query)
                cursor = mongo_db[collection].find(m_query)
                if sort_key:
                    cursor = cursor.sort(sort_key, -1 if reverse else 1)
                if limit:
                    cursor = cursor.limit(limit)
                docs = await cursor.to_list(length=limit)
                for d in docs:
                    d["_id"] = str(d["_id"])
                    if "id" not in d:
                        d["id"] = d["_id"]
                return docs
            return local_db.find(collection, query, sort_key=sort_key, reverse=reverse)[:limit]

        async def insert_one(self, collection: str, document: dict):
            if is_mongo_connected and mongo_db is not None:
                if "id" not in document:
                    document["id"] = str(uuid.uuid4())
                if "created_at" not in document:
                    document["created_at"] = datetime.utcnow().isoformat()
                res = await mongo_db[collection].insert_one(document)
                document["_id"] = str(res.inserted_id)
                document["id"] = str(document.get("id") or res.inserted_id)
                return document
            return local_db.insert_one(collection, document)

        async def update_one(self, collection: str, query: dict, update: dict):
            if is_mongo_connected and mongo_db is not None:
                m_query = self._prepare_mongo_query(query)
                # Ensure update query uses $set for MongoDB
                if not any(k.startswith("$") for k in update.keys()):
                    update_payload = {"$set": update}
                else:
                    update_payload = update
                await mongo_db[collection].update_one(m_query, update_payload)
                return True
            return local_db.update_one(collection, query, update)

        async def delete_one(self, collection: str, query: dict):
            if is_mongo_connected and mongo_db is not None:
                m_query = self._prepare_mongo_query(query)
                res = await mongo_db[collection].delete_one(m_query)
                return res.deleted_count > 0
            return local_db.delete_one(collection, query)

        async def count(self, collection: str, query: dict):
            if is_mongo_connected and mongo_db is not None:
                m_query = self._prepare_mongo_query(query)
                return await mongo_db[collection].count_documents(m_query)
            return local_db.count_documents(collection, query)

    return DBService()

db = get_db_service()
