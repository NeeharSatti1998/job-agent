from langchain_anthropic import ChatAnthropic
from agents.state import AgentState
from dotenv import load_dotenv
import os
import json

load_dotenv()

llm=ChatAnthropic(model="claude-sonnet-4-20250514")

async def tailor_node(state: AgentState) -> dict:

    posting = state["postings"][state["current_idx"]]
    user_profile = state["user_profile"]
    feedback = state["critic_feedback"]
    iteration = state["iteration_count"]

    print(f"[TAILOR] iteration {iteration}, feedback: '{feedback[:100] if feedback else 'NONE'}'")


    if feedback:
        feedback_section = f"Previous feedback to incorporate:\n{feedback}"
    else:
        feedback_section = "This is the first attempt — no previous feedback."


    if posting["requires_cover_letter"]:
        cover_letter_instruction = "Also write a cover letter max 3 pargraphs."

    else:
        cover_letter_instruction = "Skip writing the cover letter"

    prompt = f"""You are an expert resume writer who modifies current resume based on the job desription but making sure that it remains authentic
    and improves the chance of getting an interview

    Job title: {posting["title"]} at {posting["company"]}

job description: {posting["jd_text"][:500]}

candidate profile: {user_profile[:4000]}

{feedback_section}

{cover_letter_instruction}

Rules:
- Match keywords from the job description
- Quantify achievements where possible
- Do NOT fabricate experience
- Preserve the original resume structure
- Make sure that the total size for each section remains the same as we dont want the resume to cross more than one page
- Make sure that each line from experience and project follows google xyz format
- In the skills section make sure you assign necessary skills based on job description and you are free to remove skills that are not relavent for this role but the size should maintain same for alignmnet purposes

Return ONLY valid JSON with exactly these two keys:
- "tailored_resume": a plain text string of the full resume
- "cover_letter": a plain text string, or empty string if not required
Do not nest objects inside these keys. Both values must be strings.
cover_letter should be empty string if not required."""
    

    response = llm.invoke(prompt, config={"max_tokens": 2000})
    raw = response.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        print("[TAILOR] JSON parse failed, attempting manual extraction")
        try:
            start = raw.find('{')
            end = raw.rfind('}') + 1
            if start != -1 and end != 0:
                result = json.loads(raw[start:end])
            else:
                result = {
                    "tailored_resume": raw,
                    "cover_letter": ""
                }
        except:
            result = {
                "tailored_resume": raw,
                "cover_letter": ""
            }

    if isinstance(result["tailored_resume"], dict):
        result["tailored_resume"] = json.dumps(result["tailored_resume"], indent=2)
    if isinstance(result["cover_letter"], dict):
        result["cover_letter"] = json.dumps(result["cover_letter"], indent=2)

    return {
        "tailored_resume": result["tailored_resume"],
        "cover_letter": result["cover_letter"],
        "iteration_count": iteration + 1,
        "status": "critiquing"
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
        "tailored_resume": "",
        "cover_letter": "",
        "critic_score": 0.0,
        "status": "",
        "messages": [],
        "job_roles": []
    }
        result = await tailor_node(fake_state)

        resume = result["tailored_resume"]
        cover = result["cover_letter"]
        print("Tailored resume:", str(resume)[:200])
        print("Cover letter:", str(cover)[:200])
        print("Iteration:", result["iteration_count"])
        print("Status:", result["status"])

    asyncio.run(test())