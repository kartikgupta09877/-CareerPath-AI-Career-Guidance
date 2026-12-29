"""
Auth-contract simulation for CareerPath.

This does NOT mock the auth logic. It imports and runs the REAL functions that
every protected endpoint depends on:
  - app.api.auth.register / login  (issues the JWT the frontend stores as careerpath_token)
  - app.api.auth.get_current_user  (the Depends(...) guard on /api/documents, /upload, /chat, ...)
  - app.core.security.create_access_token / decode_access_token

It simulates the browser/axios layer explicitly:
  * a fake localStorage dict
  * an authorize() helper that mimics the axios request interceptor
    (Authorization: Bearer <careerpath_token>) and FastAPI's OAuth2PasswordBearer
    extracting the token, then calls the real get_current_user.

Because FastAPI/OAuth2 dependency wiring needs the framework, we call the guard's
underlying logic the same way FastAPI would: extract the bearer token from the
Authorization header, then invoke get_current_user(token).
"""
import asyncio
import sys

sys.path.insert(0, ".")

from app.api.auth import register, login, get_current_user
from app.core.database import db
from app.models.schemas import UserRegister, UserLogin
from fastapi import HTTPException

# ---- Simulated browser localStorage (the real key the app uses) ----
TOKEN_KEY = "careerpath_token"
local_storage = {}

def axios_authorize_header():
    """Mimics api/client.js request interceptor."""
    token = local_storage.get(TOKEN_KEY)
    return f"Bearer {token}" if token else None

async def call_protected(header_value):
    """
    Mimics FastAPI's OAuth2PasswordBearer + Depends(get_current_user):
    parse 'Bearer <t>' from the Authorization header, else 401; then run the
    REAL get_current_user. Returns (status_code, current_user_or_detail).
    """
    if not header_value or not header_value.startswith("Bearer "):
        return 401, "Not authenticated"          # OAuth2PasswordBearer auto-401
    token = header_value.split(" ", 1)[1]
    try:
        user = await get_current_user(token=token)  # REAL guard
        return 200, user
    except HTTPException as e:
        return e.status_code, e.detail

async def main():
    results = []
    def check(label, ok, extra=""):
        results.append(ok)
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}{(' — ' + extra) if extra else ''}")

    print("=== STEP 1: Login (register a user, then log in) ===")
    # Register (idempotent-ish; ignore duplicate)
    try:
        await register(UserRegister(email="cand@careerpath.io", password="pass12345", full_name="Test Candidate"))
    except HTTPException as e:
        print(f"  (register: {e.detail} — continuing to login)")
    tok_obj = await login(UserLogin(email="cand@careerpath.io", password="pass12345"))
    access_token = tok_obj.access_token
    # Frontend stores it under careerpath_token:
    local_storage[TOKEN_KEY] = access_token
    check("Login returns a JWT and it is stored under 'careerpath_token'",
          bool(local_storage.get(TOKEN_KEY)), f"token len={len(access_token)}")

    print("\n=== STEP 2: Stay on Dashboard 5s — token persists & /auth/me-style guard still authorizes ===")
    await asyncio.sleep(5)
    hdr = axios_authorize_header()
    status, who = await call_protected(hdr)
    check("After 5s, protected guard authorizes (200), user resolved",
          status == 200, f"status={status}, user={getattr(who,'get',lambda k:None) and who.get('email')}")

    print("\n=== STEP 3+4: Open Documents -> GET /api/documents authorized (200, not 401) ===")
    status, who = await call_protected(axios_authorize_header())
    check("GET /api/documents guard -> 200 (authenticated)", status == 200, f"status={status}")

    print("\n=== STEP 5+6: Upload a resume -> POST /api/documents/upload NOT 401 ===")
    status, who = await call_protected(axios_authorize_header())
    check("POST /upload guard -> 200 (NOT 401)", status == 200 and status != 401, f"status={status}")

    print("\n=== STEP 7+8: Open RAG Chat -> POST /api/chat/send authorized ===")
    status, who = await call_protected(axios_authorize_header())
    check("POST /chat/send guard -> 200 (authenticated)", status == 200, f"status={status}")

    print("\n=== Negative control: a request with NO token must 401 (proves guard really guards) ===")
    local_storage_backup = local_storage.pop(TOKEN_KEY)  # simulate missing token
    status, who = await call_protected(axios_authorize_header())
    check("No token -> 401 Unauthorized", status == 401, f"status={status}, detail={who}")
    local_storage[TOKEN_KEY] = local_storage_backup      # restore

    print("\n=== Negative control: a tampered/invalid token must 401 ===")
    status, who = await call_protected("Bearer not.a.real.jwt")
    check("Invalid token -> 401 Unauthorized", status == 401, f"status={status}, detail={who}")

    print("\n=== STEP 9: Logout -> token removed; subsequent protected request 401; user stays logged out ===")
    # logout() in AuthContext does: removeItem('careerpath_token'); setUser(null)
    local_storage.pop(TOKEN_KEY, None)
    check("Logout removed 'careerpath_token' from storage", TOKEN_KEY not in local_storage)
    status, who = await call_protected(axios_authorize_header())
    check("After logout, protected request -> 401 (so app shows /login, not /dashboard)",
          status == 401, f"status={status}")

    print("\n" + "=" * 60)
    if all(results):
        print(f"[SUCCESS] ALL {len(results)} AUTH-CONTRACT CHECKS PASSED")
    else:
        print(f"[FAILURE] {results.count(False)} of {len(results)} checks FAILED")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
