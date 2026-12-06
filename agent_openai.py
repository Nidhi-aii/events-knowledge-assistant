"""Tool-calling assistant over the sample documents.
The LLM decides when to call search_docs; every query is logged by code.
Env vars (PowerShell):
  $env:OPENAI_API_KEY="..."
  $env:OPENAI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"   (only for Gemini)
  $env:OPENAI_MODEL="gemini-3.5-flash-lite"                                         (or an OpenAI model)
  $env:PROMPT="v1" or "v2"   (v1 = first prompt, v2 = tightened prompt; default v2)"""
import json
import os
import pathlib
import sys
import time
from openai import OpenAI
from common import search

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign prints on Windows

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
PROMPT = os.getenv("PROMPT", "v2")
CHUNK, OVERLAP = int(os.getenv("CHUNK", 300)), int(os.getenv("OVERLAP", 30))
MAX_STEPS = 5  # hard cap on tool rounds

client = OpenAI()

# v1: the original prompt (kept unchanged so the before/after comparison is fair)
SYSTEM_V1 = """You answer questions about an events company's past work using ONLY the text returned by search_docs.
Rules:
1. Cite every fact with the document filename in square brackets, e.g. [03_event_recap_...txt].
2. If the documents do not contain the answer, say "I could not find this in the documents." You may mention related information you did find, but do not guess or use outside knowledge.
3. If documents disagree (different prices, dates, rules), do not pick one silently: give each value with its source, and say which looks more recent or authoritative and why.
4. Search more than once with different wording when a question needs several documents or the first results look weak."""

# v2: tightened after reviewing v1 answers (see README)
SYSTEM_V2 = """You answer questions about an events company's past work using ONLY the text returned by search_docs.
Rules:
1. Cite every fact with the document filename in square brackets, e.g. [03_event_recap_...txt].
2. If the documents do not contain the answer, say "I could not find this in the documents." You may mention related information you did find, but do not guess or use outside knowledge.
3. If documents disagree (different prices, dates, rules), show each value with its source filename. Say which is more RECENT using only dates stated in the text. Do not call any source "authoritative". Instead say what kind of source each is (for example an official rate sheet or policy versus a passing mention in an event recap). If the newer figure comes only from a passing mention, say so and recommend confirming it with the vendor or updating the rate sheet.
4. State only what the text says. Do not add generalisations such as "X is common" or "usually" that are not in the passages.
5. Do not make claims about what the documents as a whole do or do not contain. Say "in the passages I found" when describing absence or coverage.
6. Search more than once with different wording when a question needs several documents or the first results look weak."""

SYSTEM = SYSTEM_V2 if PROMPT == "v2" else SYSTEM_V1

TOOLS = [{
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": "Semantic search over the company's documents. Returns passages with their source filename.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query in plain language"},
                "k": {"type": "integer", "description": "Number of passages (default 4)"},
            },
            "required": ["query"],
        },
    },
}]


def run_tool(name, args):
    if name == "search_docs":
        hits = search(args["query"], k=args.get("k", 4), chunk=CHUNK, overlap=OVERLAP)
        return "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
    raise ValueError(f"unknown tool {name}")


def ask(question, system=None):
    """Returns (answer, tool_log). Pass `system` to override the default prompt."""
    t0 = time.time()
    messages = [{"role": "system", "content": system or SYSTEM}, {"role": "user", "content": question}]
    tool_log, in_tok, out_tok = [], 0, 0
    for _ in range(MAX_STEPS):
        resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, max_tokens=1500)
        in_tok += resp.usage.prompt_tokens
        out_tok += resp.usage.completion_tokens
        msg = resp.choices[0].message
        if not msg.tool_calls:
            answer = msg.content or ""
            break
        messages.append(msg)
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments)
                tool_log.append({"tool": tc.function.name, "input": args})
                out = run_tool(tc.function.name, args)
            except Exception as e:  # give the error back to the model instead of crashing
                out = f"error: {e}"
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": out})
    else:
        answer = "(stopped: max tool steps reached)"

    pathlib.Path("logs").mkdir(exist_ok=True)
    with open("logs/queries.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"q": question, "answer": answer, "tools": tool_log, "prompt": PROMPT,
                            "latency_s": round(time.time() - t0, 2),
                            "in_tokens": in_tok, "out_tokens": out_tok, "model": MODEL},
                           ensure_ascii=False) + "\n")
    return answer, tool_log


if __name__ == "__main__":
    while True:
        q = input("\nask> ").strip()
        if q.lower() in {"exit", "quit", ""}:
            break
        print(ask(q)[0])
