# Polyglot Check

**Multilingual LLM Consistency Audit**

Polyglot Check audits whether the same language model behaves consistently across **English, Ukrainian, French and Polish**.

It focuses on a practical multilingual-AI problem: a model can perform well in one language and degrade in another even when the underlying task is equivalent.

## What it measures

The bundled audit set contains **12 original parallel tests / 48 prompts** across:

- reasoning;
- instruction following;
- language form;
- controlled terminology.

The app reports:

- overall multilingual reliability;
- task success;
- cross-language consistency;
- pass rate by language;
- task-level language gaps;
- a review queue showing where one language fails while another succeeds;
- category-level performance;
- downloadable scored results.

## Why this project

Multilingual model evaluation is often English-first. This project combines language knowledge with reproducible data analysis and keeps the baseline evaluation transparent instead of relying on a black-box LLM judge.

The first version is model-agnostic: it accepts response CSVs from any model instead of requiring a specific API key or vendor.

## Demo data

`data/demo_responses.csv` is **synthetic demonstration data**. It intentionally contains cross-language failures so the dashboard can demonstrate how the audit works. It is not an evaluation of a real model.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Response format

Upload a CSV with:

```text
test_id,language,model,response
```

A blank template is included at `data/response_template.csv`. Multiple models can be included in one file.

## Scoring

- **Task success:** percentage of individual tests passed.
- **Cross-language consistency:** penalizes parallel tests where pass/fail outcomes differ by language.
- **Overall multilingual reliability:** 65% task success + 35% consistency.

See [docs/methodology.md](docs/methodology.md).

## Skills demonstrated

- multilingual evaluation design;
- linguistics-informed QA;
- Python and pandas;
- transparent rule-based evaluation;
- cross-language consistency analysis;
- Streamlit and Plotly;
- transforming qualitative language questions into reproducible data checks.

## Possible extensions

- human ratings for naturalness, register and cultural appropriateness;
- more languages;
- optional API runners for selected LLM providers;
- repeated runs to measure response stability;
- language-leakage detection;
- semantic-equivalence metrics;
- model-vs-model comparison.
