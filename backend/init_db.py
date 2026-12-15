import argparse
import getpass
import re
from sqlalchemy import select
from database import Base, engine, Session, Account
from auth import passwords

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--role", choices=["participant","clinician","researcher","administrator"], required=True)
    args = parser.parse_args()
    if engine is None:
        parser.error("DATABASE_URL is required")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,64}",args.username):
        parser.error("Invalid username")
    password = getpass.getpass("Password: ")
    if not 12 <= len(password) <= 128:
        parser.error("Password must contain 12 to 128 characters")
    Base.metadata.create_all(engine)
    with Session() as db:
        if db.scalar(select(Account).where(Account.username == args.username.lower())):
            parser.error("Account already exists")
        db.add(Account(username=args.username.lower(),password_hash=passwords.hash(password),role=args.role))
        db.commit()

if __name__ == "__main__":
    main()
