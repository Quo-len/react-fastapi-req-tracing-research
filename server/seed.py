import asyncio
import uuid
import sys
import os

# Ensure the server directory is in sys.path if run directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, Base
from models.models import User, Project, Requirement, Link
from auth import get_password_hash

async def seed():
    print("🌱 Starting database seeding...")
    
    # Initialize DB schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async with SessionLocal() as db:
        # Create a demo user
        test_username = "demo"
        user_res = await db.execute(
            User.__table__.select().where(User.username == test_username)
        )
        user = user_res.fetchone()
        
        if not user:
            print("👤 Creating demo user (demo / password123)...")
            new_user = User(
                id=str(uuid.uuid4()),
                username=test_username,
                hashed_password=get_password_hash("password123"),
                is_active=True
            )
            db.add(new_user)
            await db.commit()
            await db.refresh(new_user)
            user_id = new_user.id
        else:
            print("👤 Demo user already exists.")
            user_id = user.id

        # Create a demo project
        project_name = "E-Banking Mobile Application"
        project_res = await db.execute(
            Project.__table__.select().where(Project.name == project_name)
        )
        project = project_res.fetchone()
        
        if not project:
            print("📁 Creating project 'E-Banking Mobile Application'...")
            new_project = Project(
                id=str(uuid.uuid4()),
                name=project_name,
                description="A comprehensive traceability analysis of an online banking system's core features.",
                owner_id=user_id
            )
            db.add(new_project)
            await db.commit()
            await db.refresh(new_project)
            project_id = new_project.id
        else:
            print("📁 Project already exists. Wiping old requirements...")
            project_id = project.id
            await db.execute(Requirement.__table__.delete().where(Requirement.project_id == project_id))
            await db.execute(Link.__table__.delete().where(Link.project_id == project_id))
            await db.commit()

        # Seed Requirements
        print("📄 Generating realistic software requirements...")
        reqs_data = [
            ("SEC-01", "The system shall encrypt all user passwords using bcrypt.", "Security"),
            ("SEC-02", "Users must be automatically logged out after 15 minutes of inactivity.", "Security"),
            ("SEC-03", "The mobile app shall authenticate users via biometric scanning (FaceID/TouchID).", "Security"),
            ("AUTH-01", "The backend API shall validate JSON Web Tokens for all protected routes.", "Authentication"),
            ("AUTH-02", "Users shall be able to reset their password via an email link.", "Authentication"),
            ("TXN-01", "The system shall allow users to transfer funds between internal accounts instantly.", "Transactions"),
            ("TXN-02", "External bank transfers must be processed through the SWIFT network.", "Transactions"),
            ("TXN-03", "A transfer limit of $10,000 per day shall be enforced for standard accounts.", "Transactions"),
            ("UI-01", "The dashboard shall display the user's current balance in their local currency.", "UI/UX"),
            ("UI-02", "The transaction history page must support infinite scrolling.", "UI/UX"),
            ("UI-03", "A biometric prompt should appear when opening the app.", "UI/UX"),
            ("NOTIF-01", "Users shall receive a push notification for any transaction exceeding $1,000.", "Notifications"),
            ("NOTIF-02", "The system shall send an email confirmation when a password reset is requested.", "Notifications"),
            ("DB-01", "All financial transactions must be recorded in an append-only ledger table.", "Database"),
            ("DB-02", "The database shall maintain ACID compliance for all fund transfers.", "Database")
        ]

        req_objects = []
        for custom_id, text, category in reqs_data:
            req = Requirement(
                id=str(uuid.uuid4()),
                project_id=project_id,
                custom_id=custom_id,
                text=text,
                file_name="SEED",
                category=category,
                priority="High"
            )
            req_objects.append(req)
            
        db.add_all(req_objects)
        await db.commit()

        # Create Ground Truth Links
        print("🔗 Generating ground-truth traceability links...")
        
        def find_req_id(cid):
            for r in req_objects:
                if r.custom_id == cid:
                    return r.id
            return None

        links_data = [
            ("SEC-01", "AUTH-01"), # Password encryption <-> JWT validation context
            ("SEC-03", "UI-03"),   # Biometric scanning <-> Biometric prompt UI
            ("AUTH-02", "NOTIF-02"), # Reset password <-> Reset email
            ("TXN-01", "DB-01"),   # Internal transfer <-> Ledger table
            ("TXN-02", "DB-01"),   # External transfer <-> Ledger table
            ("TXN-01", "DB-02"),   # Internal transfer <-> ACID compliance
            ("TXN-03", "NOTIF-01") # Transfer limit <-> Large transaction notification context
        ]

        link_objects = []
        for src, tgt in links_data:
            src_id = find_req_id(src)
            tgt_id = find_req_id(tgt)
            if src_id and tgt_id:
                link = Link(
                    id=str(uuid.uuid4()),
                    source_id=src_id,
                    target_id=tgt_id,
                    similarity_score=1.0,
                    method="Manual",
                    project_id=project_id,
                    is_manual=True,
                    is_applied=True
                )
                link_objects.append(link)
                
        db.add_all(link_objects)
        await db.commit()

        print("✅ Seeding complete! You can now log in with 'demo' / 'password123'")

if __name__ == "__main__":
    asyncio.run(seed())
