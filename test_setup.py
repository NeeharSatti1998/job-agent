from dotenv import load_dotenv
import os

load_dotenv()

print("--- Test 1: environment variables ---")
api_key = os.getenv("ANTHROPIC_API_KEY")
assert api_key and api_key.startswith("sk-"), \
    "ANTHROPIC_API_KEY missing or wrong format in .env"
print("  API key loaded")

print("\n--- Test 2: LangGraph import ---")
from langgraph.graph import StateGraph, END
from typing import TypedDict
print("  LangGraph imported")

print("\n--- Test 3: build a tiny graph ---")
class MyState(TypedDict):
    message: str
    count: int

def node_a(state):
    print(f"  node_a received: {state['message']}")
    return {"count": state["count"] + 1}

def node_b(state):
    print(f"  node_b received count: {state['count']}")
    return {"message": "done"}

graph = StateGraph(MyState)
graph.add_node("node_a", node_a)
graph.add_node("node_b", node_b)
graph.set_entry_point("node_a")
graph.add_edge("node_a", "node_b")
graph.add_edge("node_b", END)
app = graph.compile()

result = app.invoke({"message": "hello", "count": 0})
assert result["count"] == 1
assert result["message"] == "done"
print("  graph ran and state updated correctly")

print("\n--- Test 4: Anthropic API call ---")
import anthropic
client = anthropic.Anthropic(api_key=api_key)
response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=30,
    messages=[{"role": "user", "content": "Reply with just the word: working"}]
)
reply = response.content[0].text.strip().lower()
print(f"  API replied: '{reply}'")

print("\n" + "="*40)
print("  ALL TESTS PASSED — setup is complete")
print("="*40)