from langchain_anthropic import ChatAnthropic
from agents.state import AgentState
from dotenv import load_dotenv
import json
import datetime



load_dotenv()

today = datetime.date.today().strftime("%B %Y")
llm = ChatAnthropic(model="claude-sonnet-4-20250514")

async def critic_node(state: AgentState) -> dict:

    posting = state["postings"][state["current_idx"]]
    tailored_resume = state["tailored_resume"]
    cover_letter = state["cover_letter"]

    prompt = f""" You are a hiring manager reviewing a tailord resume and who has a knowledge if its fabricated exactly based on job description
                  and you will reject if its fabricated exactly. Today's date is {today}. Do not flag future dates as fabricated if they are within the current year.

                  job:{posting['title']} at {posting['company']}

job description: {posting['jd_text'][:600]}

tailored resume: {tailored_resume[:3000]}

cover letter: {cover_letter[:600] if cover_letter else "No cover letter required"}

score the resume on a scale of 1-10 based on:
1. keyword alignment based on job description
2. Quantified achievements present
3. No fabrication of experience
4. cover letter addresses this specific role
5. does the resume for experience and projects follow google xyz format
6. does the skills section has all necessary skills required for this role
7. are the skills assigned based on appropriate sections and no new sections are added  


Return ONLY valid JSON with exactly these keys:
-"score": float 0-10
-"feedback": specific string explanation on what has to be improved or what went wrong 
 -"passed": boolean, true if score >= 7

"""
    
    response = llm.invoke(prompt, config={"max_tokens": 1000})
    raw = response.content.strip()
    if raw.startswith("```"):
        raw=raw.split("```")[1]
        if raw.startswith("json"):
            raw=raw[4:]
    result = json.loads(raw.strip())

    score = result["score"]
    feedback = result["feedback"]

    return{
        "critic_score": score,
        "critic_feedback": feedback,
        "status": "done" if result["passed"] else "retrying"
    }

if __name__ == "__main__":
    import asyncio

    async def test():
        fake_state = {
        "postings": [{
            "title": "AI Engineer",
            "company": "OrcaWorks AI",
            "url": "https://example.com",
            "jd_text": "We are looking for an AI Engineer with Python, LLMs, FastAPI experience to build production ML systems.",
            "fit_score": 0.9,
            "requires_cover_letter": True
        }],
        "current_idx": 0,
        "user_profile": "Neehar Satti - Data Scientist with 3 years experience in Python, ML, FastAPI, XGBoost, fraud detection, RAG systems.",
        "critic_feedback": "",
        "iteration_count": 0,
        "tailored_resume": """Neehar Satti - AI Engineer
            Experience: 3 years in Python, ML, FastAPI, XGBoost, fraud detection, RAG systems.
            Built fraud detection system with 92% accuracy using XGBoost.
            Developed RAG chatbot using LangChain and ChromaDB deployed on AWS EC2.""",

        "cover_letter": """Dear OrcaWorks AI Team,
        I am excited to apply for the AI Engineer role. My 3 years of experience building 
        production ML systems with Python, LLMs and FastAPI makes me a strong fit.
        I have built RAG systems and fraud detection models serving real-time predictions.""",

        "critic_score": 0.0,
        "status": "",
        "messages": [],
        "job_roles": []
    }
        result = await critic_node(fake_state)


        print("critic_score:", result["critic_score"])
        print("critic_feedback", result["critic_feedback"])
        print("Status:", result["status"])

    asyncio.run(test())