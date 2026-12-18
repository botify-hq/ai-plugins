# A minimal app that signs users in with Botify (OAuth 2.1, PKCE) and lists their projects.
# Save it as app.py, then:
#
#   pip install fastapi uvicorn httpx itsdangerous
#   BOTIFY_CLIENT_ID=... SESSION_SECRET=... uvicorn app:app --port 8000
#
# then open http://localhost:8000/login
import base64
import hashlib
import os
import secrets
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

ISSUER = "https://app.botify.com"
BOTIFY_API = "https://api.botify.com"
CLIENT_ID = os.environ["BOTIFY_CLIENT_ID"]
REDIRECT_URI = "http://localhost:8000/callback"

app = FastAPI()
# Signed, not encrypted: a production app keeps tokens on its server instead.
app.add_middleware(SessionMiddleware, secret_key=os.environ["SESSION_SECRET"])


@app.get("/login")
def login(request: Request) -> RedirectResponse:
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(16)
    request.session.update(verifier=verifier, state=state)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    params = httpx.QueryParams(
        response_type="code",
        client_id=CLIENT_ID,
        redirect_uri=REDIRECT_URI,
        scope="read_write",
        state=state,
        code_challenge=challenge,
        code_challenge_method="S256",
    )
    return RedirectResponse(f"{ISSUER}/oauth/authorize?{params}")


@app.get("/callback")
def callback(request: Request, code: str, state: str) -> RedirectResponse:
    if state != request.session.pop("state", None):
        raise HTTPException(400, "Invalid state")
    response = httpx.post(
        f"{ISSUER}/oauth/token/",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "client_id": CLIENT_ID,
            "code_verifier": request.session.pop("verifier"),
        },
        timeout=30,
    )
    response.raise_for_status()
    request.session["access_token"] = response.json()["access_token"]
    return RedirectResponse("/projects")


@app.get("/projects", response_model=None)
def projects(request: Request) -> list[dict[str, Any]] | RedirectResponse:
    token = request.session.get("access_token")
    if token is None:
        return RedirectResponse("/login")
    headers = {"Authorization": f"Bearer {token}"}
    profile = httpx.get(
        f"{BOTIFY_API}/v1/authentication/profile", headers=headers, timeout=30
    )
    profile.raise_for_status()
    username = profile.json()["username"]
    response = httpx.get(
        f"{BOTIFY_API}/v1/users/{username}/projects",
        headers=headers,
        params={"fields": "slug,name,organization"},
        timeout=30,
    )
    response.raise_for_status()
    return [
        {
            "organization": project["organization"]["slug"],
            "project": project["slug"],
            "name": project["name"],
        }
        for project in response.json()
    ]
