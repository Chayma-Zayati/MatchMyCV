# MatchMyCV

An explainable hybrid matching engine between a candidate profile (CV) and a job
or internship opportunity. It extracts and normalises skills, computes several
levels of similarity, and produces a ranking that can be explained
skill by skill.

Master 1 final-year project (PFA), ISIMM. The scientific core is the **hybrid
matching engine and its experimental evaluation**; the web application is a
demonstrator. The full specification is in [CLAUDE.md](CLAUDE.md) (French), the
academic reference in [docs/cahier-des-charges/](docs/cahier-des-charges/), and
the decision log in [docs/decisions.md](docs/decisions.md).

## What it computes

```text
S_match = 0.70·S_skills + 0.15·S_projects + 0.05·S_education + 0.10·S_global
```

Each offer skill is labelled `EXACT`, `ALIAS`, `SEMANTIC` (cosine ≥ τ) or
`MISSING` (no partial credit below τ). τ = 0.85, the weights above and the four
separate calibration bounds were tuned on the development split only; they
currently live in [config/matching.yaml](config/matching.yaml) and will be
written to `config/frozen.yaml` at step 5 of §11, before the code freeze — that
file is still empty.

The engine is **deterministic**: same input and same configuration give the same
score. No LLM takes part in any score.

## Requirements

- Python 3.11+ (3.14.0 on the development machine)
- Dependencies are **pinned** in [ai-engine/requirements.txt](ai-engine/requirements.txt)

```bash
py -m pip install -r ai-engine/requirements.txt
```

The embedding model (`paraphrase-multilingual-MiniLM-L12-v2`, revision
`e8f8c211226b894fcb81acc59f3b34ba3efd5f42`) is downloaded on first use and its
revision is verified at load time.

## Reproducing the evaluation

**`python -m evaluation.run` is the reference command.** Run it from the
repository root. On Windows use the `py` launcher.

```bash
# full evaluation on the DEVELOPMENT split — rehearsal, run as often as needed
py -m evaluation.run --split dev
```

It prints and writes to `evaluation/results/`: the three compared methods
(B1 lexical TF-IDF, B2 semantic = `S_global` alone, hybrid), the four ablation
variants, and the pre-registered weight-sensitivity analysis (A / B / C, decision
D-033 — informative only, never used to choose).

```bash
# tests, including the metric checks against scikit-learn
cd ai-engine && py -m pytest tests/ -q

# the same suite inside the Docker image, which is where the pinned CPU build of
# torch is actually exercised. Builds BOTH the `ai` and `ai-tests` targets and
# refuses to run against a stale image.
py -3 ai-engine/scripts/tests_image.py

# the Java suite, against PostgreSQL and the frozen engine
py -3 backend/scripts/tests_java.py
```

Tuning scripts, development split only:

```bash
py evaluation/scripts/compute_calibration.py     # §11 step 1 — the four bounds
py evaluation/scripts/tune_threshold.py          # §11 step 2 — τ sweep
py evaluation/scripts/inspect_semantic.py --tau 0.55   # §11 step 3 — SEMANTIC pairs
py evaluation/scripts/tune_weights.py            # §11 step 4 — weight sets A, B, C
```

### The test split runs once

Protocol order (§24): data → annotation → development → tuning → `frozen.yaml` →
code freeze → **test, once**, tagged `eval-test-v1`. The test CVs are not read
before the freeze; the runner refuses to touch them without an explicit, logged
reason:

```bash
py -m evaluation.run --split test --raison "single evaluation run, section 24"
```

### A `Makefile` is available as a shortcut only

[Makefile](Makefile) wraps the commands above (`make evaluate`, `make test`, …).
It is a convenience, **not** the reference: `make` is not installed on the
development machine, so its targets are untested, while every command they
contain has been run directly.

## Numerical reproducibility

Figures are reproducible from a clean clone, with one documented reservation
(§25): **small floating-point discrepancies between machines are possible**.
Embedding values depend on the BLAS/CPU backend, and the encoder caches vectors
per text, so the composition of the batches passed to `encode` shifts the last
bits — measured at 2 to 5 × 10⁻⁹ on scores. That is far below any meaningful
difference: a real NDCG@5 gap comes from a rank permutation and is at least
10⁻³. Comparison counts therefore treat gaps below 10⁻⁶ as ties (decision
D-035). Scores quoted to four decimals may still differ in the last digit on
another machine.

## Data

- `dataset/jobs/JOB-01…30.json` — the fixed scientific corpus: 30 real
  computer-science internship offers (`origin: CORPUS`).
- `database/seeds/jobs/JOB-101….json` — demonstration catalogue: real job
  offers, **never** part of the evaluation.
- `dataset/cvs/synthetic/` and `dataset/cvs/test/` — **all CVs are synthetic**,
  development *and* test (decision D-013). This is declared everywhere,
  including in the report: generated CVs are cleaner and more regular than real
  ones, so the extraction F1 and the NDCG are probably better than they would be
  on real CVs. Mitigation: the test generator differs from the development one
  and had access to neither the offers nor the skill dictionary.
- `gold_skills` and `gold_conditions` are **never** passed to the engine, which
  reads only `title` + `description` (§6.3).

## Running the application

The demonstrator runs on **exactly the evaluated engine** (`charger(gelee=True)`),
so what the screen shows matches the numbers in the report.

```bash
cp .env.example .env     # then set POSTGRES_PASSWORD
docker compose up --build
```

Then open **http://localhost:8081**.

Nothing else is needed from a clean clone: Flyway applies the migrations, the
`seed` profile loads the demonstration catalogue (`JOB-101`…`JOB-107`), and the
embedding model is **already inside the `ai` image** — no download, no network at
startup. Four services, and only two expose a port: the React front end (8081)
and Spring Boot (8080). FastAPI and PostgreSQL stay on the internal network,
because Spring Boot is the sole owner of the data (§15).

Sample CVs to upload are in [demo/](demo/), with a README explaining what each
one illustrates and which split it belongs to.

## Status

The engine is frozen at tag `eval-test-v2` and the single test run is done
(§36 of [CLAUDE.md](CLAUDE.md) reports the figures). The Spring Boot API, the
React front end and the Docker Compose stack are built; what remains is the
written report.

## Scope

Decision support for a candidate. **Not** a candidate-screening or ranking tool
for recruiters, and no fairness analysis is provided. See §31 of
[CLAUDE.md](CLAUDE.md) for the full list of declared limitations.
