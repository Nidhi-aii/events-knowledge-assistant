# Events Knowledge Assistant (prototype)

A small assistant that answers questions from five fictional company documents, cites the
source file for every fact, and says so when the answer is not in the documents.

## How it works
- **Index:** `ingest.py` reads the text files in `docs/`, splits them into chunks, embeds
  them locally (all-MiniLM-L6-v2) and stores them in ChromaDB.
- **Assistant:** `agent_openai.py` gives an LLM one tool, `search_docs`. The model decides
  when to search, then answers using only the retrieved text and cites filenames.
- **Logging:** every query is logged by code (`logs/`), not by the model.
- **LLM:** called through the OpenAI Python SDK. I used a Gemini model through Google's
  OpenAI-compatible endpoint; an OpenAI model also works.

## Run it (4 steps)
1. `pip install -r requirements.txt`
2. Set your key (never commit it). PowerShell: `$env:OPENAI_API_KEY="..."`.
   For Gemini also set `OPENAI_BASE_URL` to Google's OpenAI-compatible endpoint and
   `OPENAI_MODEL` to a Gemini model name. For OpenAI, set `OPENAI_MODEL` only.
3. `python ingest.py` (builds the index from `docs/`)
4. `python run_questions.py` (runs 6 test questions, writes `answers_v2.md`)

Optional: `python agent_openai.py` (chat), `python run_extra.py` (8 extra tests),
`python pitch.py` (pitch outline). Set `PROMPT` to `v1` or `v2` to choose the prompt.

## Files
- `docs/`: the five fictional sample documents
- `answers_v1.md`, `answers_v1_run2.md`: the six test questions with the first prompt, run
  twice to see how much the same prompt varies between runs
- `answers_v2.md`: the six test questions with the tightened prompt
- `extra_answers_v1.md`, `extra_answers_v2.md`: eight extra tests, both prompts
- `pitch.md`: a pitch outline drafted from the documents (with its problems noted below)

## Two prompts
- **v1:** answer only from retrieved text, cite filenames, say "not found", and say which
  conflicting source looks more recent or authoritative.
- **v2:** written after reading v1's answers. It stops calling a source "authoritative",
  makes the model name each source's type, bans generalisations the text does not
  support, and bans claims about what the documents as a whole contain.

## What I found
- **Refusals work:** Q4 (Hyderabad photographer) and E6 (drone photographer, Delhi) were
  correctly answered with "could not find".
- **Q5 (current Stagecraft Lights rate):** the 2024 rate sheet says 45,000 and a March 2025
  event recap mentions a revision to 52,000. v1 called 52,000 "authoritative" and said it
  "supersedes" the rate sheet. v2 labelled the source types, said the newer figure was a
  passing mention, and recommended confirming it. Neither says that nothing in the
  documents is dated after April 2025.
- **v1 failures fixed by v2:** E5 invented a "2025 rate sheet" that does not exist. E7
  turned "no complaints mentioned" into "no complaints". Q3 added an unsupported
  generalisation, and Q4 made a false claim about which cities the documents cover.
- **v2 regression:** Q1 treated a negotiated one-off price (55,000) as a conflict with the
  list price (60,000) and suggested updating the rate sheet.
- **v2 gaps:** E2 does not fully commit to "returning vendor", E5 adds a travel note that
  probably does not apply, and both versions answered E8 without searching.
- **Pitch outline:** it used the outdated 45,000 lighting rate, added an uncited weather
  assumption with a Goa citation, searched once although asked to search several times,
  and missed the client's 9/10 rating as a credibility point.

## Analysis

**What went wrong in v1, and why**
In v1, Q4 said the documents only mention vendors from Mumbai and Jaipur, but the rate
sheet also lists a Goa vendor. Q3 added "flight delays are common in the monsoon", which
the document does not say. Q1 and Q5 called a recap "authoritative", and in E5 the model
invented a "2025 rate sheet" that does not exist. In E7 it turned "no complaints are
mentioned" into "the client had no complaints". These happened because the model filled
gaps with its own assumptions and treated missing evidence as proof. My v2 prompt fixed
most of them, but it made Q1 worse: it treated a negotiated one-off price (55,000) as a
conflict with the list price (60,000). I tested on a small set with one run each, so these
results are indicative only.

**The Stagecraft rate conflict (Q5)**
The documents give two different day rates for Stagecraft Lights: 45,000 in the 2024 rate
sheet (an official list) and 52,000 in a March 2025 event recap (a passing remark about a
revision from April 2025). The question asks for the current rate, but the newer figure
comes from a weaker source and nothing is dated after April 2025. v1 picked 52,000 and
called it authoritative; v2 picked it too but labelled the sources and recommended
confirming. It should show both figures with sources and dates, say 52,000 is the latest
figure found but unconfirmed, tell the user to confirm with the vendor before quoting, and
the company should keep one dated rate sheet as the source of truth.

**What would change at 6,000 files instead of 5**
With 5 documents, search returns almost everything, so ranking is never really tested.
At 6,000 files I would add filters by tags such as city, year and document type, combine
keyword and meaning-based search, and measure quality with a hand-made test set. I would
store a date and a status (current or superseded) with every file, because Q5 shows what
happens when old and new figures coexist. I would also need proper parsing for decks and
scanned files, permissions so people only see what they are allowed to, and a way to keep
the index up to date as new files arrive.

## Limitations
- Small test: 5 documents, 6 core and 8 extra questions, one run each. Model output
  varies between runs. I wrote the extra tests after seeing v1's failures and tuned v2 on
  the same six questions, so the improvement may be overfitted.
- No retry on rate limits (HTTP 429).
- No dates or document types stored with files, so the system cannot tell that nothing
  is newer than April 2025.
- No permissions, no parsing of decks, scans or photos, and ranking is barely tested with
  only 5 documents.

## AI assistance
Built with AI assistance (Claude), which wrote the starter code and helped analyse the
results. I ran the pipeline, fixed my setup and API problems, and tested two prompt versions
on the six core and eight extra questions.
