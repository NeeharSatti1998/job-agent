from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()


DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_async_engine(DATABASE_URL, echo=False)

Base = declarative_base()

async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Application(Base):
    __tablename__ = "applications"

    id                      = Column(Integer, primary_key= True, autoincrement= True)
    job_title               = Column(String, nullable=False)
    company                 = Column(String, nullable=False)
    job_url                 = Column(String, nullable=True)
    tailored_resume         = Column(Text, nullable=False)
    cover_letter            = Column(Text, nullable=True)
    critic_score            = Column(Float, nullable=False)
    critic_feedback         = Column(Text, nullable=True)
    iteration_count         = Column(Integer, nullable=False)
    created_at              = Column(DateTime, default=datetime.utcnow)

async def init_db():
    """Creates the table if it doesn't exist"""

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def save_application(state: dict):
    """Saves a completed pipeline run to the database."""
    posting = state["postings"][state["current_idx"]]

    application = Application(
        job_title           = posting["title"],
        company             = posting["company"],
        job_url             = posting["url"],
        tailored_resume     = state["tailored_resume"],
        cover_letter        = state["cover_letter"],
        critic_score        = state["critic_score"],
        critic_feedback     = state["critic_feedback"],
        iteration_count     = state["iteration_count"]
    )


    async with async_session() as session:
        async with session.begin():
            session.add(application)

    
    print(f"[DB] saved application for {posting['title']} at {posting['company']}")




if __name__ == "__main__":
    import asyncio

    async def test():
        await init_db()
        print("[DB] tables created")

        fake_state = {
            "postings": [{
                "title": "AI Engineer",
                "company": "OrcaWorks AI",
                "url": "https://example.com",
                "jd_text": "LLM solutions...",
                "fit_score": 0.9,
                "requires_cover_letter": True
            }],
            "current_idx": 0,
            "tailored_resume": "Neehar Satti resume text...",
            "cover_letter": "Dear OrcaWorks...",
            "critic_score": 7.5,
            "critic_feedback": "Good alignment",
            "iteration_count": 1
        }

        await save_application(fake_state)
        print("[DB] test application saved")

    asyncio.run(test())

