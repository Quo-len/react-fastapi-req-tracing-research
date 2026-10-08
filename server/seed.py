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
            # Security (10)
            ("SEC-01", "The system shall encrypt all user passwords using bcrypt.", "Security"),
            ("SEC-02", "Users must be automatically logged out after 15 minutes of inactivity.", "Security"),
            ("SEC-03", "The mobile app shall authenticate users via biometric scanning (FaceID/TouchID).", "Security"),
            ("SEC-04", "All API traffic must be encrypted using TLS 1.3.", "Security"),
            ("SEC-05", "The system shall lock a user account after 5 failed login attempts.", "Security"),
            ("SEC-06", "A risk-based authentication engine must flag logins from unusual IP addresses.", "Security"),
            ("SEC-07", "The app shall implement certificate pinning to prevent Man-in-the-Middle attacks.", "Security"),
            ("SEC-08", "Admin passwords must be rotated every 60 days.", "Security"),
            ("SEC-09", "The system shall scrub sensitive data from application logs.", "Security"),
            ("SEC-10", "Multi-Factor Authentication (MFA) via SMS or Authenticator App is mandatory for transfers over $500.", "Security"),

            # Authentication (5)
            ("AUTH-01", "The backend API shall validate JSON Web Tokens for all protected routes.", "Authentication"),
            ("AUTH-02", "Users shall be able to reset their password via an email link.", "Authentication"),
            ("AUTH-03", "A JWT must expire exactly 60 minutes after generation.", "Authentication"),
            ("AUTH-04", "The system shall support OAuth2 login via Google and Apple.", "Authentication"),
            ("AUTH-05", "Users must verify their phone number via OTP during registration.", "Authentication"),

            # Transactions (10)
            ("TXN-01", "The system shall allow users to transfer funds between internal accounts instantly.", "Transactions"),
            ("TXN-02", "External bank transfers must be processed through the SWIFT network.", "Transactions"),
            ("TXN-03", "A transfer limit of $10,000 per day shall be enforced for standard accounts.", "Transactions"),
            ("TXN-04", "The system shall allow scheduling recurring monthly payments.", "Transactions"),
            ("TXN-05", "International transfers must include real-time currency conversion rates.", "Transactions"),
            ("TXN-06", "A 2% fee shall be applied to all international SWIFT transfers.", "Transactions"),
            ("TXN-07", "Transactions marked as fraudulent shall be placed in a 'Pending Review' state.", "Transactions"),
            ("TXN-08", "Users shall be able to download an account statement in PDF format.", "Transactions"),
            ("TXN-09", "The system must deduct transfer fees before crediting the destination account.", "Transactions"),
            ("TXN-10", "Users can cancel scheduled transactions up to 24 hours before execution.", "Transactions"),

            # User Interface (UX/UI) (8)
            ("UI-01", "The dashboard shall display the user's current balance in their local currency.", "UI/UX"),
            ("UI-02", "The transaction history page must support infinite scrolling.", "UI/UX"),
            ("UI-03", "A biometric prompt should appear when opening the app.", "UI/UX"),
            ("UI-04", "The app shall fully support Dark Mode based on system settings.", "UI/UX"),
            ("UI-05", "Negative balances shall be displayed in bold red text.", "UI/UX"),
            ("UI-06", "The main navigation bar must be accessible at the bottom of the screen.", "UI/UX"),
            ("UI-07", "Input fields for credit cards must format the number with spaces every 4 digits.", "UI/UX"),
            ("UI-08", "A loading skeleton shall be displayed while fetching account data.", "UI/UX"),

            # Notifications (5)
            ("NOTIF-01", "Users shall receive a push notification for any transaction exceeding $1,000.", "Notifications"),
            ("NOTIF-02", "The system shall send an email confirmation when a password reset is requested.", "Notifications"),
            ("NOTIF-03", "An SMS alert must be sent when a new payee is added.", "Notifications"),
            ("NOTIF-04", "Weekly spending summaries shall be sent via email on Sunday evenings.", "Notifications"),
            ("NOTIF-05", "Push notifications must be delivered within 3 seconds of a transaction.", "Notifications"),

            # Database / Storage (6)
            ("DB-01", "All financial transactions must be recorded in an append-only ledger table.", "Database"),
            ("DB-02", "The database shall maintain ACID compliance for all fund transfers.", "Database"),
            ("DB-03", "Database backups must be taken automatically every 12 hours.", "Database"),
            ("DB-04", "The ledger table must be partitioned by year to optimize read queries.", "Database"),
            ("DB-05", "User profile pictures must be stored in encrypted S3 buckets.", "Database"),
            ("DB-06", "The system shall retain transaction history for a minimum of 7 years.", "Database"),

            # Audit & Compliance (6)
            ("AUD-01", "The system shall comply with PCI-DSS standards for card data.", "Compliance"),
            ("AUD-02", "An audit log must record the IP address of every successful login.", "Compliance"),
            ("AUD-03", "Users must accept the Terms of Service before opening an account.", "Compliance"),
            ("AUD-04", "The system shall generate AML (Anti-Money Laundering) reports for transactions over $10,000.", "Compliance"),
            ("AUD-05", "Audit logs must not be modifiable by system administrators.", "Compliance"),
            ("AUD-06", "GDPR data deletion requests must be processed within 30 days.", "Compliance")
        ]

        from logic.structuring import structure_requirement
        req_objects = []
        for custom_id, text, category in reqs_data:
            req = Requirement(
                id=str(uuid.uuid4()),
                project_id=project_id,
                custom_id=custom_id,
                text=text,
                file_name="SEED",
                category=category,
                priority="High",
                structured_data=structure_requirement(text)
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
            # Security -> Auth
            ("SEC-01", "AUTH-01"), # Password encryption <-> JWT validation context
            ("SEC-05", "AUTH-05"), # Account lock <-> Registration OTP (auth flow)
            ("SEC-10", "TXN-03"),  # MFA for >$500 <-> Transfer limit $10,000
            
            # Security -> UI
            ("SEC-03", "UI-03"),   # Biometric scanning <-> Biometric prompt UI
            ("SEC-06", "AUD-02"),  # Risk-based auth <-> Audit log IP address
            
            # Auth -> Notif
            ("AUTH-02", "NOTIF-02"), # Reset password <-> Reset email
            
            # Transactions -> DB
            ("TXN-01", "DB-01"),   # Internal transfer <-> Ledger table
            ("TXN-02", "DB-01"),   # External transfer <-> Ledger table
            ("TXN-01", "DB-02"),   # Internal transfer <-> ACID compliance
            ("TXN-06", "DB-01"),   # 2% fee SWIFT <-> Ledger table
            
            # Transactions -> Notif
            ("TXN-03", "NOTIF-01"), # Transfer limit <-> Large transaction notification context
            ("TXN-02", "NOTIF-01"), # External transfer <-> Large transaction notification
            
            # Transactions -> UI
            ("TXN-08", "UI-02"),   # Download statement PDF <-> Transaction history UI
            
            # Compliance -> DB
            ("AUD-01", "DB-02"),   # PCI-DSS <-> ACID compliance
            ("AUD-04", "TXN-03"),  # AML report for $10k <-> Transfer limit $10k
            ("AUD-05", "DB-01"),   # Immutable audit <-> Append-only ledger
            ("AUD-06", "DB-06"),   # GDPR deletion <-> 7-year retention constraint
            
            # Notif -> UI
            ("NOTIF-04", "UI-01")  # Weekly summary <-> Dashboard current balance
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
