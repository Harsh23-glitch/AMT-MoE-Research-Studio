import os
from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database import Base, Account, get_db
from auth import passwords
from main import app

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-not-for-deployment-123456")
    url = os.getenv("TEST_DATABASE_URL")
    engine = create_engine(url) if url else create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    # Only use a dedicated disposable test database.
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        for name, role in [("alice","researcher"),("bob","researcher"),("guest","participant"),("admin","administrator")]:
            db.add(Account(username=name,role=role,password_hash=passwords.hash("test-password-only")))
        db.commit()
    def override():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_db,None)
        Base.metadata.drop_all(engine)
        engine.dispose()

def login(client,name):
    r=client.post("/api/auth/login",json={"username":name,"password":"test-password-only"})
    assert r.status_code==200
    return {"Authorization":"Bearer "+r.json()["access_token"]}

def test_login_and_profile(client):
    assert client.get("/api/auth/me").status_code==401
    assert client.post("/api/auth/login",json={"username":"alice","password":"wrong"}).status_code==401
    assert client.get("/api/auth/me",headers=login(client,"alice")).json()["role"]=="researcher"

def test_permissions_and_isolation(client):
    alice,bob,guest,admin=[login(client,n) for n in ["alice","bob","guest","admin"]]
    assert client.post("/api/experiments",headers=guest,json={"title":"Demo"}).status_code==403
    assert client.get("/api/experiments",headers=guest).status_code==403
    assert client.post("/api/experiments",headers=alice,json={"title":"Demo"}).status_code==201
    assert len(client.get("/api/experiments",headers=alice).json())==1
    assert client.get("/api/experiments",headers=bob).json()==[]
    assert len(client.get("/api/experiments",headers=admin).json())==1

def test_expired_token(client):
    now=datetime.now(timezone.utc)
    token=jwt.encode({"sub":"1","iat":now-timedelta(hours=1),"exp":now-timedelta(minutes=1),"aud":"research-studio","iss":"research-studio"},os.environ["JWT_SECRET"],algorithm="HS256")
    assert client.get("/api/auth/me",headers={"Authorization":"Bearer "+token}).status_code==401
