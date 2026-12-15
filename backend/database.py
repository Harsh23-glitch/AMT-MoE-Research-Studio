import os
from sqlalchemy import create_engine, String, Boolean, DateTime, ForeignKey, CheckConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

class Base(DeclarativeBase):
    pass

class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (CheckConstraint("role in ('participant','clinician','researcher','administrator')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="participant")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())

class Experiment(Base):
    __tablename__ = "experiments"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())

url = os.getenv("DATABASE_URL")
if url and url.startswith(("postgres://", "postgresql://")):
    url = "postgresql+psycopg://" + url.split("://", 1)[1]
engine = create_engine(url, pool_pre_ping=True) if url else None
Session = sessionmaker(bind=engine) if engine else None

def get_db():
    from fastapi import HTTPException
    if Session is None:
        raise HTTPException(503, "Database not configured")
    with Session() as db:
        yield db
