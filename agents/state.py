from typing import TypedDict, List, Annotated
from langgraph.graph.message import add_messages

class JobPosting(TypedDict):
    title: str
    company: str
    url: str
    jd_text: str
    fit_score: float
    requires_cover_letter: bool

class AgentState(TypedDict):
    job_roles: List[str]
    user_profile: str
    postings: list[JobPosting]
    current_idx: int
    tailored_resume: str
    cover_letter: str
    critic_score: float
    critic_feedback: str
    iteration_count: int
    status: str
    messages: Annotated[list, add_messages]
