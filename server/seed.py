import asyncio
import uuid
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import AsyncSessionLocal, engine, Base
from migrations import migrate_schema
from models.models import Project, Requirement, Link, TracingRun


async def seed():
    print("🌱 Starting database seeding...")

    async with engine.begin() as conn:
        await conn.run_sync(migrate_schema)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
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
            )
            db.add(new_project)
            await db.commit()
            await db.refresh(new_project)
            project_id = new_project.id
        else:
            print("📁 Project already exists. Wiping old requirements...")
            project_id = project.id
            await db.execute(
                Requirement.__table__.delete().where(
                    Requirement.project_id == project_id
                )
            )
            await db.execute(
                Link.__table__.delete().where(Link.project_id == project_id)
            )
            await db.execute(
                TracingRun.__table__.delete().where(TracingRun.project_id == project_id)
            )
            await db.commit()

        print("📄 Generating realistic software requirements...")
        reqs_data = [
            (
                "SEC-01",
                "The system shall encrypt all user passwords using bcrypt.",
                "Security",
            ),
            (
                "SEC-02",
                "Users must be automatically logged out after 15 minutes of inactivity.",
                "Security",
            ),
            (
                "SEC-03",
                "The mobile app shall authenticate users via biometric scanning (FaceID/TouchID).",
                "Security",
            ),
            ("SEC-04", "All API traffic must be encrypted using TLS 1.3.", "Security"),
            (
                "SEC-05",
                "The system shall lock a user account after 5 failed login attempts.",
                "Security",
            ),
            (
                "SEC-06",
                "A risk-based authentication engine must flag logins from unusual IP addresses.",
                "Security",
            ),
            (
                "SEC-07",
                "The app shall implement certificate pinning to prevent Man-in-the-Middle attacks.",
                "Security",
            ),
            ("SEC-08", "Admin passwords must be rotated every 60 days.", "Security"),
            (
                "SEC-09",
                "The system shall scrub sensitive data from application logs.",
                "Security",
            ),
            (
                "SEC-10",
                "Multi-Factor Authentication (MFA) via SMS or Authenticator App is mandatory for transfers over $500.",
                "Security",
            ),
            (
                "AUTH-01",
                "The backend API shall validate JSON Web Tokens for all protected routes.",
                "Authentication",
            ),
            (
                "AUTH-02",
                "Users shall be able to reset their password via an email link.",
                "Authentication",
            ),
            (
                "AUTH-03",
                "A JWT must expire exactly 60 minutes after generation.",
                "Authentication",
            ),
            (
                "AUTH-04",
                "The system shall support OAuth2 login via Google and Apple.",
                "Authentication",
            ),
            (
                "AUTH-05",
                "Users must verify their phone number via OTP during registration.",
                "Authentication",
            ),
            (
                "TXN-01",
                "The system shall allow users to transfer funds between internal accounts instantly.",
                "Transactions",
            ),
            (
                "TXN-02",
                "External bank transfers must be processed through the SWIFT network.",
                "Transactions",
            ),
            (
                "TXN-03",
                "A transfer limit of $10,000 per day shall be enforced for standard accounts.",
                "Transactions",
            ),
            (
                "TXN-04",
                "The system shall allow scheduling recurring monthly payments.",
                "Transactions",
            ),
            (
                "TXN-05",
                "International transfers must include real-time currency conversion rates.",
                "Transactions",
            ),
            (
                "TXN-06",
                "A 2% fee shall be applied to all international SWIFT transfers.",
                "Transactions",
            ),
            (
                "TXN-07",
                "Transactions marked as fraudulent shall be placed in a 'Pending Review' state.",
                "Transactions",
            ),
            (
                "TXN-08",
                "Users shall be able to download an account statement in PDF format.",
                "Transactions",
            ),
            (
                "TXN-09",
                "The system must deduct transfer fees before crediting the destination account.",
                "Transactions",
            ),
            (
                "TXN-10",
                "Users can cancel scheduled transactions up to 24 hours before execution.",
                "Transactions",
            ),
            (
                "UI-01",
                "The dashboard shall display the user's current balance in their local currency.",
                "UI/UX",
            ),
            (
                "UI-02",
                "The transaction history page must support infinite scrolling.",
                "UI/UX",
            ),
            (
                "UI-03",
                "A biometric prompt should appear when opening the app.",
                "UI/UX",
            ),
            (
                "UI-04",
                "The app shall fully support Dark Mode based on system settings.",
                "UI/UX",
            ),
            (
                "UI-05",
                "Negative balances shall be displayed in bold red text.",
                "UI/UX",
            ),
            (
                "UI-06",
                "The main navigation bar must be accessible at the bottom of the screen.",
                "UI/UX",
            ),
            (
                "UI-07",
                "Input fields for credit cards must format the number with spaces every 4 digits.",
                "UI/UX",
            ),
            (
                "UI-08",
                "A loading skeleton shall be displayed while fetching account data.",
                "UI/UX",
            ),
            (
                "NOTIF-01",
                "Users shall receive a push notification for any transaction exceeding $1,000.",
                "Notifications",
            ),
            (
                "NOTIF-02",
                "The system shall send an email confirmation when a password reset is requested.",
                "Notifications",
            ),
            (
                "NOTIF-03",
                "An SMS alert must be sent when a new payee is added.",
                "Notifications",
            ),
            (
                "NOTIF-04",
                "Weekly spending summaries shall be sent via email on Sunday evenings.",
                "Notifications",
            ),
            (
                "NOTIF-05",
                "Push notifications must be delivered within 3 seconds of a transaction.",
                "Notifications",
            ),
            (
                "DB-01",
                "All financial transactions must be recorded in an append-only ledger table.",
                "Database",
            ),
            (
                "DB-02",
                "The database shall maintain ACID compliance for all fund transfers.",
                "Database",
            ),
            (
                "DB-03",
                "Database backups must be taken automatically every 12 hours.",
                "Database",
            ),
            (
                "DB-04",
                "The ledger table must be partitioned by year to optimize read queries.",
                "Database",
            ),
            (
                "DB-05",
                "User profile pictures must be stored in encrypted S3 buckets.",
                "Database",
            ),
            (
                "DB-06",
                "The system shall retain transaction history for a minimum of 7 years.",
                "Database",
            ),
            (
                "AUD-01",
                "The system shall comply with PCI-DSS standards for card data.",
                "Compliance",
            ),
            (
                "AUD-02",
                "An audit log must record the IP address of every successful login.",
                "Compliance",
            ),
            (
                "AUD-03",
                "Users must accept the Terms of Service before opening an account.",
                "Compliance",
            ),
            (
                "AUD-04",
                "The system shall generate AML (Anti-Money Laundering) reports for transactions over $10,000.",
                "Compliance",
            ),
            (
                "AUD-05",
                "Audit logs must not be modifiable by system administrators.",
                "Compliance",
            ),
            (
                "AUD-06",
                "GDPR data deletion requests must be processed within 30 days.",
                "Compliance",
            ),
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
                structured_data=structure_requirement(text),
            )
            req_objects.append(req)

        db.add_all(req_objects)
        await db.commit()

        print("🔗 Generating ground-truth traceability links...")

        def find_req_id(cid):
            for r in req_objects:
                if r.custom_id == cid:
                    return r.id
            return None

        links_data = [
            ("SEC-01", "AUTH-01"),
            ("SEC-05", "AUTH-05"),
            ("SEC-10", "TXN-03"),
            ("SEC-03", "UI-03"),
            ("SEC-06", "AUD-02"),
            ("AUTH-02", "NOTIF-02"),
            ("TXN-01", "DB-01"),
            ("TXN-02", "DB-01"),
            ("TXN-01", "DB-02"),
            ("TXN-06", "DB-01"),
            ("TXN-03", "NOTIF-01"),
            ("TXN-02", "NOTIF-01"),
            ("TXN-08", "UI-02"),
            ("AUD-01", "DB-02"),
            ("AUD-04", "TXN-03"),
            ("AUD-05", "DB-01"),
            ("AUD-06", "DB-06"),
            ("NOTIF-04", "UI-01"),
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
                    is_applied=True,
                )
                link_objects.append(link)

        db.add_all(link_objects)
        await db.commit()

        print("✅ Seeding complete! Open the project workspace to view the demo data.")


if __name__ == "__main__":
    asyncio.run(seed())
