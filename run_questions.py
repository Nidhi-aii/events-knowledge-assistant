"""Runs the six assessment questions and saves the real outputs to answers_<PROMPT>.md
(PowerShell: $env:PROMPT="v1" or "v2" before running; default is v2)."""
from agent_openai import ask, PROMPT

QUESTIONS = [
    "Which sound vendor did we use for the Jaipur event, and what did it cost?",
    "What is our policy on advance payments to new vendors?",
    "A client wants a 300-person offsite in Goa in monsoon. What did we learn last time that we should tell them?",
    "Who is the best photographer we have worked with in Hyderabad?",
    "What is the current day rate for Stagecraft Lights?",
    "Find our past work for a pharma client launch.",
]

out = f"answers_{PROMPT}.md"
with open(out, "w", encoding="utf-8") as f:
    for i, q in enumerate(QUESTIONS, 1):
        answer, tools = ask(q)
        searches = [t["input"].get("query") for t in tools if t["tool"] == "search_docs"]
        f.write(f"## Q{i}. {q}\n\n{answer}\n\n_Searches made: {searches}_\n\n")
        print(f"Q{i} done")
print("Saved to", out)
