from langchain_anthropic import ChatAnthropic
from agents.state import AgentState, JobPosting
from tools.scraper import scrape_jobs
from dotenv import load_dotenv
import os
import json

load_dotenv()

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")

async def researcher_node(state: AgentState) -> dict:

    job_roles = state["job_roles"]
    user_profile = state["user_profile"]

    raw_jobs = await scrape_jobs(job_roles)

    jobs_text = ""
    for i, job in enumerate(raw_jobs):
        jobs_text += f"Job {i}: {job['title']} at {job['company']}\n"
        jobs_text += f"Description: {job['jd_text'][:300]}\n\n"

    prompt =  f"""You are evaluating job postings for a candidate.

                Candidate profile:
                {user_profile}

                Job postings:
                {jobs_text}

                For each job return a JSON array with:
                - index: the job number
                - fit_score: 0.0 to 1.0 float
                - requires_cover_letter: boolean

                Return ONLY valid JSON array, no explanation, no markdown backticks."""


    response = llm.invoke(prompt)
    raw = response.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1] 
        if raw.startswith("json"):
            raw = raw[4:]  
    scores = json.loads(raw.strip())

    postings = []
    for score_data in scores:
        i = score_data["index"]
        job = raw_jobs[i]
        postings.append({
            "title": job["title"],
            "company": job["company"],
            "url": job["url"],
            "jd_text": job["jd_text"],
            "fit_score": score_data["fit_score"],
            "requires_cover_letter": score_data["requires_cover_letter"]
        })


    postings.sort(key=lambda x: x["fit_score"], reverse=True)
    
    return {
        "postings": postings,
        "current_idx": 0,
        "status": "tailoring"
    }

    
if __name__ == "__main__":
    import asyncio

    async def test():
        fake_state = {
            "job_roles": ["AI Engineer"],
            "user_profile": "Neehar Satti - Data Scientist with 3 years experience in ML, Python, FastAPI, XGBoost, fraud detection, RAG systems.",
            "postings": [],
            "current_idx": 0,
            "tailored_resume": "",
            "cover_letter": "",
            "critic_score": 0.0,
            "critic_feedback": "",
            "iteration_count": 0,
            "status": "",
            "messages": []
        }
        result = await researcher_node(fake_state)
        print(f"\nFound {len(result['postings'])} postings\n")
        for p in result["postings"]:
            print(f"Title    : {p['title']}")
            print(f"Company  : {p['company']}")
            print(f"Fit score: {p['fit_score']}")
            print(f"Cover ltr: {p['requires_cover_letter']}")
            print("---")

    asyncio.run(test())

