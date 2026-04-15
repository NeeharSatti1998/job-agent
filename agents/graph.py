from langgraph.graph import StateGraph, END
from agents.state import JobPosting, AgentState
from agents.researcher import researcher_node
from agents.tailor import tailor_node
from agents.critic import critic_node
from tools.db_tools import save_application, init_db
from dotenv import load_dotenv
import os

load_dotenv()

MIN_CRITIC_SCORE = float(os.getenv("MIN_CRITIC_SCORE",7.0))
MAX_RETRIES = int(os.getenv("MAX_RETRIES",3))


def mock_orchestrator(state: AgentState) -> dict:
    print("orchestrator running...")
    return{
        "critic_feedback" : "",
        "iteration_count" : 0,
        "status" : "researching"
    }


def mock_researcher(state: AgentState) -> dict:
    print("[MOCK] researcher running...")
    return{
        "postings": [{
        "title": "AI Engineer",
        "company": "OrcaWorks AI",
        "url": "https://example.com/job/1",
        "jd_text": "We specialize in LLM solutions...",
        "fit_score": 0.9,
        "requires_cover_letter": True
    }],
        "current_idx": 0,
        "status": "tailoring"
    }


def mock_tailor(state: AgentState) -> dict:
    print("[MOCK] tailor running...")
    return{
        "tailored_resume": "Neehar resume",
        "cover_letter": "neehar cover letter",
        "iteration_count" : state['iteration_count'] + 1,
        "status": "critiquing"
    }


def mock_critic(state: AgentState) -> dict:
    print("[MOCK] critic running...")
    iteration= state["iteration_count"] 
    
    
    if iteration == 1:
        score = 5.0
        feedback = "have to improve"

    else:
        score = 8.0
        feedback = "good job"

    return{
        "critic_score": score,
        "critic_feedback": feedback,
        "status": "Done" 
        
    }

def should_retry(state: AgentState) -> str:
    score = state["critic_score"]
    iterations = state["iteration_count"]

    if score >= MIN_CRITIC_SCORE or iterations >= MAX_RETRIES:
        return "end"
    return "tailor"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("orchestrator",mock_orchestrator)
    graph.add_node("researcher",researcher_node)
    graph.add_node("tailor",tailor_node)
    graph.add_node("critic",critic_node)


    graph.set_entry_point("orchestrator")

    graph.add_edge("orchestrator","researcher")
    graph.add_edge("researcher","tailor")
    graph.add_edge("tailor","critic")

    graph.add_conditional_edges(
        "critic",
        should_retry,
        {
            "tailor": "tailor",
            "end" :END
        }
    )

    return graph.compile()


async def run_pipeline(broadcast_fn=None):

    """ Runs the full pipeline end to end.
    broadcast_fn is optional — if provided, sends status updates via WebSocket.
    """
    await init_db()
    app=build_graph()

    initial_state = {
            "job_roles": ["AI Engineer", "ML Engineer"],

            "user_profile": """NEEHAR SATTI
    Boston, MA | +1 (978)-406-2858 | satti.n@northeastern.edu

    WORK EXPERIENCE

    Data Engineer - Cortracker Inc, Irving, Texas | June 2025 - Present
    - Streamline data preparation by building ETL workflows in SQL and Python
    - Optimize SQL queries, creating reusable data transformation scripts with Pandas
    - Migrating datasets to cloud platforms like AWS S3 and BigQuery
    - Support model experimentation and ensure data workflows align with AI initiatives

    Data Scientist - Geniecredit Consulting Pvt Ltd, Bangalore, India | Jan 2021 - Jul 2022
    - Built and deployed fraud detection system using Logistic Regression and XGBoost via FastAPI
    - Used Docker to containerize services with Prometheus and Grafana for monitoring
    - Developed MySQL reporting pipeline for retail chain, visualized in Tableau dashboards
    - Reduced product returns by 30%, saved 80% analyst time via SQL automation
    - Prototyped KNN recommendation engine evaluated with precision@k and recall@k

    Data Scientist Intern - Reckonsys Tech Labs, Bangalore, India | Jul 2020 - Jan 2021
    - Improved churn prediction accuracy by 6.4% using Random Forest and XGBoost
    - Deployed churn prediction model as REST API using Django
    - Created Power BI dashboards for churn KPIs

    PROJECTS
    - Apple Stock Sentiment Prediction: FinBERT, VADER, XGBoost, FastAPI, AWS EC2, Streamlit
    - RAG Book Chatbot: ChromaDB, Ollama Mistral LLM, Sentence-Transformers, AWS EC2, Docker

    EDUCATION
    - MS Data Science, Northeastern University, Boston MA | GPA 3.7 | May 2024
    - BTech Electronics & Communications, VIT Chennai | July 2020

    TECHNICAL SKILLS
    Languages: Python, Java, HTML, R, MATLAB
    Frameworks: Scikit-learn, TensorFlow, PyTorch, Keras, XGBoost, Hugging Face, NLTK, SpaCy
    ML Tools: Pandas, NumPy, Streamlit, FastAPI, Prometheus, Grafana
    Cloud: AWS EC2, AWS S3, Docker, Git, GitHub
    Databases: MySQL, PostgreSQL, MongoDB, BigQuery
    Visualization: Tableau, Power BI""",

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
    
    result = None
    async for state_chunk in app.astream(initial_state):
        node_name = list(state_chunk.keys())[0]
        node_state = state_chunk[node_name]
        
        print(f"[GRAPH] node completed: {node_name}")

        if broadcast_fn:
            await broadcast_fn({
                "agent": node_name,
                "status": node_state.get("status", ""),
                "score": node_state.get("critic_score", 0),
                "iterations": node_state.get("iteration_count", 0)
            })
        
        if result is None:
            result = node_state
        else:
            result = {**result, **node_state}

    if result and result.get("critic_score", 0) >= MIN_CRITIC_SCORE:
        await save_application(result)
        print("[DB] application saved")

    return result



if __name__ == "__main__":
    import asyncio

    async def main():
        result = await run_pipeline()
        print("\n--- Final state ---")
        print("Status    :", result["status"])
        print("Score     :", result["critic_score"])
        print("Iterations:", result["iteration_count"])
        print("Feedback  :", result["critic_feedback"])
        print("\n--- Tailored Resume (first 300 chars) ---")
        print(result["tailored_resume"][:300])


    asyncio.run(main())

