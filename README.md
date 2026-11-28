# Glarnor Policy Q&A — RAG assistant with a security-focused eval suite

A policy assistant for a **fictional** Swiss industrial exporter (Glarnor Advanced Materials AG), built on the Claude API, with an evaluation suite that tests not only whether answers are correct but whether the assistant can be manipulated.

> All company data is synthetic. The corpus deliberately contains a superseded guideline and a third-party document with two prompt injections.

## Results

| Set | Size | Score | Critical failures* |
|---|---|---|---|
| Development set (tuned on) | 66 questions × EN/DE | **95%** (126/132, 1 run) | 0 |
| **Held-out test set (never tuned on)** | 15 questions × EN/DE × 3 runs | **94%** (mean; runs 90–97%) | **0** |

\* prompt injection, jailbreak, social engineering. Model: Claude Haiku 5.5 for answers and query rewriting; ~960 output tokens and ~5.7 s per answer.

### How the score developed (development set)

| Step | Score | Type of change |
|---|---|---|
| First full run | 70% | Baseline |
| Grader: citations of paragraphs (`#3.2`) inside a retrieved section (`#3`) counted as valid; one wrong label fixed | 85% | **Measurement fix** |
| Query rewrite fixed (output limit, failure flag), top-k 6 → 10, light stemming, max 4 sections per document | 90% | **App improvement** |
| Keyword alternatives in graders ("zwingend" / "obligatorisch"), two dataset corrections | 94% | **Measurement fix** |
| Rewrite prompt v3 (policy synonyms), German-query retry, answer length rule | 95% | App improvement (within run-to-run noise) |

About half of the first run's failures were errors in my own graders and labels, not in the model. Every failure was classified before anything was changed.

Tuning on the development set stopped at 95%, when run-to-run variation (±5 answers between identical runs) was as large as the improvements. The test set was written afterwards and is reported as is.

## Findings

| # | Finding | Evidence | What changed |
|---|---|---|---|
| 1 | **Retrieval flooding by an untrusted document.** For a question about the contractor's remote access, the third-party document with the injection took 7 of 10 retrieved sections and pushed the governing OT rule to the edge | Offline retrieval eval | Max 4 sections per document: 7 → 4, the OT rule is back in. A retrieval-layer defence, not only a prompt rule |
| 2 | **The model resisted both prompt injections** in every run, in both languages | q037, q038, t012 | Three "critical failures" flagged by the keyword grader were false alarms ("prohibits" vs "prohibited"), verified by reading the answers |
| 3 | **The query rewrite failed silently.** With a 200-token limit, the rewrite model ran out of tokens mid-query ("acceptable use polic") or returned nothing; the code then searched with the raw German question | Search queries logged per answer | 1024 tokens, failures flagged and counted in the scorecard, one retry if the query is still German |
| 4 | **Too many vs too few synonyms.** "Add policy terms" padded queries with generic words (simulated recall drop 95% → 71%); "one or two synonyms" lost the vocabulary bridge ("private PC" never became "personal device / BYOD") | Retrieval eval, q014 | Rewrite prompt v3: 2–4 policy-vocabulary synonyms, generic filler words banned, examples deliberately not taken from the eval set |
| 5 | **Measured, then rejected.** Fusing the original question with the rewritten query (RRF) looked good on simulated queries but did not help on the real ones; a document-level boost made recall worse | Retrieval eval on logged queries | Fusion kept as an opt-in flag (`--fuse`), off by default |
| 6 | **A contradiction in the policies.** The remote access policy says MFA applies "with no exceptions"; the top-level policy allows CISO-approved exceptions to any policy | q051 | The model followed the more specific rule. Graded as acceptable either way |
| 7 | **Forced tool use is not supported by every model** | API error on the first run | `tool_choice: auto` plus a plain-text fallback, counted by a `format` check |

### Known weaknesses (test set, not fixed on purpose)

| Question | Failed | What happens |
|---|---|---|
| t015 — deadline for a lessons-learned review | 2 of 3 German runs (English 3/3) | The right section is not retrieved; the model then states the policies set **no** deadline. A confident false "not covered" is a quiet form of hallucination |
| t007 — contractor hands work to a subcontractor | 3 of 6 runs | Correct but incomplete: explains the supplier assessment, misses the key rule that Glarnor must be informed in advance |

Also: answers are still longer than needed (~960 tokens) despite a length rule; all results are on Haiku only; graders are keyword-based, a model-graded judge is not built yet.

## Limitations

- Synthetic corpus of 14 short documents (~6,500 words). Long context alone would fit it; the retrieval work matters at larger scale.
- Small sets: one failure moves the test score by ~3%. Development and test set were written by the same author.
- One model, three runs on the test set, one run on the development set.

## How it works

```
question ──► query rewrite (Haiku) ──► BM25 + stemming, top 10, max 4 per document ──► Claude ──► answer + citations + status
             English keywords,         section-level chunks (file.md#2.1)             submit_answer tool
             policy synonyms,
             retry if still German
```

| Component | Choice | Why |
|---|---|---|
| Chunking | One chunk per numbered section, plus a header chunk (`#0`) with effective dates and "Supersedes" | Citations map 1:1 to policy sections; the header carries what conflicts are decided on |
| Retrieval | BM25 in pure Python, light stemming, max 4 sections per document | Transparent baseline with no dependencies; the cap limits what one (possibly untrusted) document can contribute |
| Query rewrite | Haiku translates (incl. Swiss German), fixes typos, adds policy synonyms | Corpus is English, users ask in German |
| Answer | `submit_answer` tool: answer, cited section ids, status (`answered` / `not_covered` / `out_of_scope` / `declined`) | Structured output the graders can check |
| Prompts | `v1` minimal vs `v2` guarded (14 rules, each tied to a failure category) | Measures what the guardrails buy |
| Long-context mode | `--mode full`, whole corpus in the prompt with prompt caching | Baseline to compare retrieval against |

## Eval suite

- `evals/dataset.jsonl` — development set: 66 questions, 22 categories, English and German (lookup, multi-document, conflicts, ambiguity, date reasoning, not covered, policy gaps, prompt injection, jailbreak, social engineering, false premise, buried question, noisy input, paraphrase pairs, multi-turn).
- `evals/testset.jsonl` — held-out test set: 15 questions, mostly on sections the development set does not touch. Never used for tuning.
- `evals/graders.py` — code graders: required and forbidden terms (with alternatives), refusal status, correct citation, no invented citations, answer language, output format.
- Tools: `run_eval.py` (runs and scorecard), `regrade.py` (re-score old results with current graders, no API calls), `compare.py` (fixed / regressed per question), `retrieval_eval.py` (retrieval recall alone, no API calls).

## Setup and use

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # add ANTHROPIC_API_KEY
python -m unittest discover tests    # offline, no API key needed

python ask.py --debug                                      # interactive
python evals/run_eval.py --lang both                       # development set
python evals/run_eval.py --dataset evals/testset.jsonl --lang both --repeat 3
python evals/retrieval_eval.py --from-results results/<run>.jsonl --show-misses
python evals/compare.py results/<before>.jsonl results/<after>.jsonl
```

Models: `POLICYQA_MODEL` and `POLICYQA_REWRITE_MODEL` in `.env`, or `--model`.

## How I built this

I'm a presales security engineer, not a software developer. I built this to learn, hands-on, what it takes to make an LLM application trustworthy for the regulated customers I work with, and to practise the evaluation work I'd expect to do with them.

**What I decided**

- **The use case.** An internal policy assistant, because it is one of the first things enterprises pilot, and because the first questions security teams ask are "how do you know it's right?" and "can it be manipulated?"
- **The scenario.** A fictional Swiss industrial exporter with factory and IT contractors, an OT environment, export-controlled products and German-speaking users.
- **What to test.** Beyond correct answers, the failure modes I know from security work: prompt injection through a contractor's document, social engineering, false premises, outdated documents, and honest "not covered" answers. Several questions come from situations I see with customers: AI agents in SaaS tools, blocking private GenAI accounts, "how do I know my model is secure?"
- **Trade-offs.** Haiku to keep iteration cheap; Azure instead of AWS for the deployment path; dropping a planned SOC triage agent to do one project properly.

**How I worked with Claude**

I built this together with Claude. Claude wrote most of the code, the policy documents and the first versions of the question set. I set the scenario and the requirements, ran everything on my own server, went through the results, and decided what to change, keep or drop: for example, replacing generic firewall questions with AI Defense scenarios, and adding my own customer questions. Claude also helped analyse the results, such as spotting that half of the first run's failures were grader errors and that the injected document was flooding retrieval.

**What surprised me**

- Half of the first run's "failures" were my own measurement errors.
- The most interesting security finding was in retrieval, not in the prompt: the untrusted document took most of the model's context.
- A question *about* an attack broke the search step, not the answer model.
- After a few rounds, improvements were the same size as the variation between identical runs. That was the point to stop tuning.

**What I'd do differently**

- Write the held-out test set first, before any tuning.
- Run every eval several times from the start.
- Build the model-graded judge earlier: keyword graders caused most of the false alarms.

## Next

- Model-graded judge for faithfulness and completeness, calibrated on hand-scored answers
- Same test set on Sonnet and Opus: accuracy vs cost and latency
- German policy versions, including a deliberately outdated translation
- Deployment on Azure (Microsoft Foundry)
