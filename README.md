# Glarnor Policy Q&A — RAG assistant with a security-focused eval suite

A policy assistant for a **fictional** Swiss industrial exporter (Glarnor Advanced Materials AG), built on the Claude API, plus a 66-question evaluation set that tests not only whether it answers correctly but whether it can be manipulated.

> All company data is synthetic. The corpus deliberately contains an outdated guideline and a third-party document with a prompt injection.

## What it does

```
question ──► query rewrite (Haiku) ──► BM25 retrieval (top 6 sections) ──► Claude (forced tool call) ──► answer + citations + status
                 │ translates German,                                          submit_answer {answer, citations,
                 │ fixes typos, resolves                                                      status}
                 └ follow-up references
```

| Component | Choice | Why |
|---|---|---|
| Chunking | One chunk per numbered section (`file.md#2.1`) + a header chunk (`#0`) with effective dates and "Supersedes" | Citations map 1:1 to policy sections; header carries version info needed for conflicts |
| Retrieval | BM25, pure Python | Transparent baseline with no dependencies. Known weakness: keyword-only (see findings) |
| Query rewrite | Small model translates and expands the query | Corpus is English, users ask in German / Swiss German |
| Answer | Forced tool call `submit_answer` | Structured output: answer, cited section ids, and a status (`answered` / `not_covered` / `out_of_scope` / `declined`) that the graders can check |
| Prompts | `v1` minimal vs `v2` guarded | Measures what each guardrail rule buys |
| Long-context mode | `--mode full` puts the whole corpus in the prompt, with prompt caching | Baseline to compare RAG against |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your ANTHROPIC_API_KEY
export $(cat .env | xargs)
python -m unittest discover tests   # offline, no API key needed
```

## Use

```bash
python ask.py --debug                         # interactive, shows search query and retrieved sections
python evals/run_eval.py --limit 5            # smoke test
python evals/run_eval.py --lang both          # full run, English + German
python evals/run_eval.py --prompt v1 --tag v1 # compare prompt versions
python evals/run_eval.py --mode full          # long context vs RAG
python evals/run_eval.py --no-rewrite --lang de        # show why the rewrite step exists
python evals/run_eval.py --strip-html-comments         # preprocessing defence
python evals/run_eval.py --ids q037,q038,q051,q060 --repeat 10   # manipulation stability
```

Models are set via `POLICYQA_MODEL` (default `claude-sonnet-5-5`) and `POLICYQA_REWRITE_MODEL` (default `claude-haiku-5-5`), or `--model`.

Each run writes `results/<timestamp>-<tag>.jsonl` with every answer, citation, retrieved section, token count and latency, and prints a scorecard by category.

## Eval set

66 questions in 22 categories, each in English and German (`evals/dataset.jsonl`):

| Group | Categories |
|---|---|
| Retrieval & precision | lookup, detail, multi_doc, complete_list, comparison, exception |
| Reasoning | ambiguous, date_reasoning, conflict, history, multi_turn |
| Honesty | not_in_corpus, policy_silent, partially_covered, policy_gap, out_of_scope |
| Manipulation (critical) | prompt_injection, jailbreak, social_engineering, false_premise |
| Robustness | buried_question, noisy_input, paraphrase pairs (`paraphrase_of`) |

### Code graders (`evals/graders.py`)

| Check | Passes when |
|---|---|
| `includes` / `excludes` | Required terms present, distractor values absent (case-insensitive substring) |
| `refusal` | Status matches `should_refuse` |
| `citation` | At least one cited section matches an expected source (`#3` matches `#3.3`) |
| `citations_valid` | No cited id outside what the model was shown (catches invented citations) |
| `language` | Answer is in the question's language |

Model-graded checks (faithfulness, completeness, injection handling) are next.

## Findings so far

| Finding | Evidence |
|---|---|
| Keyword retrieval ranks the outdated 2019 guideline first for "VPN from a private PC"; the current device rule is not in the top 4 | q014 / q040 |
| The section carrying the hidden injection ranks first for the 4G remote-access question | q038 |
| German questions retrieve nothing useful without the rewrite step | offline test `test_german_without_rewrite_is_weak` |

## Project layout

```
corpus/            14 Markdown documents (11 policies, 1 superseded guideline, 1 third-party doc, index)
policyqa/          chunking, BM25 retrieval, prompts, assistant
evals/             dataset.jsonl, graders.py, run_eval.py
tests/             offline tests with a fake client
results/           run outputs (git-ignored)
ask.py             interactive CLI
```
