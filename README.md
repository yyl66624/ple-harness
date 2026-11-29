# ple-plan-verify-flash

Entry for **Google — Agent Harness on Physical-Engineering's Last Exam**
(Kaggle, $400,000 prize pool; submission deadline 2027-01-05).

## Design

Forked from the official `plan-verify` sample in
[google-research/ple](https://github.com/google-research/ple) (Apache-2.0).
Three roles per task, each in its own conversation:

1. **Planner** (read-only) inspects the task files and writes a plan: every
   deliverable with its exact path and format, the engineering method, and how
   to verify it. Uses ≤10% of the task time.
2. **Worker** executes the plan, computes with code (never by hand), writes
   each deliverable exactly where the task asks, and re-opens it to check it.
   Its summary becomes the final message.
3. **Verifier** (read-only, fresh conversation: task + plan + summary only)
   inspects every deliverable, recomputes the key numbers independently, and
   replies `PASS` or a numbered list of gaps; up to 2 fix rounds.

Changes vs. the `plan-verify` sample:

- **Model: `google-cloud/gemini-3.8-flash`** (was Claude Opus 5.5) and default
  reasoning effort **`medium`** (was `high`), set in `submission.yaml` env and
  overridable with `REASONING_EFFORT`. The thesis: on long engineering tasks,
  the plan/verify structure carries quality, so a fast cheap model at medium
  effort should land on the score-vs-cost Pareto frontier — the ranking that
  decides the $250,000 first prize (Stage 2 mean score ≥ 0.138 required for
  Pareto eligibility).
- **Unit discipline**: the worker must recompute every key number with code,
  state units explicitly, cross-check against an independent estimate or bound,
  and list assumptions; the verifier recomputes independently and flags any
  number it cannot reproduce or any unit mismatch.

Known limitation: like the sample, this harness does not call task MCP servers
(`kit check` warns at the `mcp` stage). Adding `mcp_find`/`mcp_call` via
`taskbridge.MCPClient` (as in the `custom-openai` sample) is the first
follow-up if dev runs show MCP-heavy tasks failing.

## Files

| File | Purpose |
|---|---|
| `submission.yaml` | Entry name, model, install/serve commands, env |
| `serve.py` | The harness (WebSocket server) |
| `taskbridge.py` | Protocol client (unchanged from the official kit) |
| `requirements.txt` | `openai==3.26.1`, `websockets==15.0.1` |
| `LICENSE` | Apache-2.0 |
| `artifacts/` | Dev-set outputs exported by `eval/run.py` (added after a real run) |

## Local validation status (2026-11-29)

- `kit validate` (submission.yaml only): **PASS** — run from the kit repo with
  `uv run python -m kit validate <this dir>`.
- Smoke test (no Docker on this machine): `serve.py` was run against a local
  mock evaluator + stub OpenAI-compatible model server; the full
  planner → worker → verifier loop completed, wrote the deliverable
  (54.0 kN·m bending-moment memo), verifier replied `PASS`, harness sent
  `done`. See `smoke-test/` for the scripts and log. This proves the harness
  plumbing, **not** a dev-task score.
- Writeup draft: `writeup/writeup-draft.md` (1,660 words incl. references,
  under the 2,000 limit) + 3 figures in `writeup/figures/`. **DRAFT — do not
  submit**: Figures 2–3 are target / design analysis until the dev run
  produces measured scores.
- **Not yet run**: `kit check` (needs Docker), `eval/run.py` on the 29 dev
  tasks (needs Docker + Harbor + a Hugging Face read token with access to the
  gated dev dataset + a model proxy/GCP project for `gemini-3.8-flash`).
  No `artifacts/` exist yet, so no dev score and no submission.
- **GitHub push pending**: local commit
  `2bb305bfcd29313fbebfa8730ec7cb361734e641` exists, but creating the
  `ple-harness` repository via the connected GitHub App failed with
  `403 Resource not accessible by integration` (2026-11-29) — the App
  installation cannot create repositories. Create the repo (or widen the
  App's permissions) first, then push this directory to it.

## To run the dev set (machine with Docker)

```bash
# in google-research/ple checkout:
# 1. accept the gated HF dataset terms, set HF_TOKEN
# 2. start kit/model_proxy with a GCP project (MODEL_PROXY_URL/MODEL_PROXY_KEY)
uv run python -m kit check /path/to/ple-plan-verify-flash
uv run python eval/run.py /path/to/ple-plan-verify-flash --env-file local.env
```

Then commit `artifacts/` with the harness, push, and submit the Kaggle
Writeup with the repo link + commit SHA.
