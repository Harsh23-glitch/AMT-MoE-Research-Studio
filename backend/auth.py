import os
from datetime import datetime, timedelta, timezone
from typing import Literal
import jwt
from pwdlib import PasswordHash
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import Account, Experiment, get_db

router = APIRouter(prefix="/api")
passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
dummy_hash = passwords.hash("unused-account-verification")
def secret():
    key = os.getenv("JWT_SECRET", "")
    if len(key) < 32:
        raise HTTPException(503, "Authentication not configured")
    return key

class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=1, max_length=128)

@router.post("/auth/login")
def login(data: Login, db: Session = Depends(get_db)):
    key = secret()
    user = db.scalar(select(Account).where(Account.username == data.username.lower()))
    valid = passwords.verify(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid or not user.active:
        raise HTTPException(401, "Invalid credentials")
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub":str(user.id),"iat":now,"exp":now+timedelta(minutes=15),"aud":"research-studio","iss":"research-studio"},key,algorithm="HS256")
    return {"access_token":token,"token_type":"bearer"}

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    key = secret()
    try:
        if credentials is None:
            raise ValueError()
        claims = jwt.decode(credentials.credentials,key,algorithms=["HS256"],audience="research-studio",issuer="research-studio",options={"require":["sub","iat","exp"]})
        user = db.get(Account,int(claims["sub"]))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401,"Invalid or expired token")
    if not user or not user.active:
        raise HTTPException(401,"Account unavailable")
    return user

def require_roles(*roles):
    def guard(user: Account = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(403,"Insufficient permissions")
        return user
    return guard

@router.get("/auth/me")
def me(user: Account = Depends(current_user)):
    return {"id":user.id,"username":user.username,"role":user.role}

class ExperimentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1,max_length=120)

@router.post("/experiments", status_code=201)
def create_experiment(data: ExperimentInput, user: Account = Depends(require_roles("researcher","administrator")), db: Session = Depends(get_db)):
    item = Experiment(owner_id=user.id,title=data.title)
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id":item.id,"title":item.title}

@router.get("/experiments")
def list_experiments(user: Account = Depends(require_roles("researcher","administrator")), db: Session = Depends(get_db)):
    query = select(Experiment).order_by(Experiment.id.desc()).limit(100)
    if user.role != "administrator":
        query = query.where(Experiment.owner_id == user.id)
    return [{"id":x.id,"title":x.title} for x in db.scalars(query)]
