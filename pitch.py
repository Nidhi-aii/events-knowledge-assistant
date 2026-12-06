"""Optional stretch: draft a one-page pitch outline from a client brief, using only past work
found in the documents. Usage: python pitch.py   (or: python pitch.py "your own brief")"""
import sys
from agent_openai import ask

BRIEF = ("A pharma company is launching a new diabetes drug and wants a launch event "
         "for 200 doctors in Bengaluru in February.")

PITCH_SYSTEM = """You draft a one-page pitch outline for an events company, using past work found with search_docs.
Search several times with different angles (similar client type, event format, approvals and compliance, vendors, city and season logistics).
Output exactly these sections, under 400 words in total:
1. Understanding of the brief (2 sentences)
2. Proposed event concept
3. Key ideas drawn from past work (each item cites the source filename in square brackets)
4. Compliance and timeline
5. Vendors to consider (from the documents only; note city and travel where relevant)
6. Gaps and assumptions (what the documents do NOT tell us, for example about the new city or month)
Rules: every claim taken from past work must cite a filename. Anything that is your own suggestion must be labelled "Suggestion (not from documents)". Never invent rates, vendors or facts. Do not use outside knowledge about the pharma industry beyond what the documents say."""

brief = " ".join(sys.argv[1:]) or BRIEF
answer, tools = ask(brief, system=PITCH_SYSTEM)
searches = [t["input"].get("query") for t in tools if t["tool"] == "search_docs"]
text = f"# Pitch outline\n\nBrief: {brief}\n\n{answer}\n\n_Searches made: {searches}_\n"
with open("pitch.md", "w", encoding="utf-8") as f:
    f.write(text)
print(text)
