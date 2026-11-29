# DRAFT — DO NOT SUBMIT YET (no dev-set run has happened)

# ple-plan-verify-flash: a cheap model, a strict harness, and the Pareto frontier

**Entry:** `ple-plan-verify-flash` — model `google-cloud/gemini-3.8-flash`
(reasoning effort `medium`) — forked from the official `plan-verify` sample
in `google-research/ple` (Apache-2.0).
**Repository:** `https://github.com/yyl0624/ple-harness` (to be created on push)
— local commit `9c43ba93ae8262b9b721808b54d2a47b10cd51ac`.
**Status (2026-11-29):** Kaggle rules accepted (`userHasEntered = True`,
download works); harness built, `kit validate` passed, local smoke test
passed; `kit check` blocked (no model proxy, no Docker on this machine);
dev-set run still pending. Figures 2–3 are therefore labelled as target /
design analysis, not measured results. This draft will be finalised after
the dev run.

## 1. The bet (Insight)

The PLE paper (Han et al., arXiv:2610.30537) reports that the strongest
configuration — Claude Opus 5.5 in Claude Code — scores 50.6% at $17.18 per
task, spending 27M tokens and 63 minutes per task on average, while the median
model–harness pair scores 25.7% at $6.63. The same paper notes that Gemini 3.8
Flash in Claude Code retains 56% of the top score for 15% of its cost
(~28.3% at ~$2.58). That is the crack this entry widens: Stage 2 ranks by the
score–cost Pareto frontier, and only entries with mean ≥ 0.138 are even
eligible for it. A cheap model that clears 0.138 with a disciplined harness can
out-rank a stronger model that costs seven times more per task.

Our bet is that on long engineering tasks, *structure* carries more quality
per dollar than raw reasoning depth. So we spend the budget on structure —
three roles, an independent verifier, and unit discipline — and run the
cheapest capable model at medium effort. If the structure works, the entry
lands on the frontier's cheap end; if it does not, the failure will show up
clearly in the dev-set breakdown (Figure 3), because each role's output is
logged separately.

## 2. How it works (Engineering reasoning)

Figure 1 shows the architecture. `serve.py` is a WebSocket server speaking
the kit's protocol v1 via the official `taskbridge.py` (unchanged). For each
task the evaluator sends the instruction, workdir, time limit and MCP server
list; the harness drives the task container with three tools (`bash`,
`read_file`, `write_file`) and returns `done` with a final message.

Three roles run in separate conversations, each with its own system prompt and
tool set:

1. **Planner** (read-only, ≤10% of task time). Inspects the task files first
   and writes a plan: every deliverable with its exact path and format, the
   engineering method, the data to use, and how to verify the result. No
   deliverable is written before a plan exists, which stops the most common
   agent failure — starting to compute before knowing what is asked.
2. **Worker** (all tools, until 25% of time remains). Follows the plan,
   correcting it where the files prove it wrong. It computes with code, never
   by hand; it must recompute every key number, state its units explicitly,
   cross-check each result against an independent estimate or bound, and list
   its assumptions. It writes each deliverable exactly where the task asks,
   then re-opens it to check it. Its summary becomes the final message.
3. **Verifier** (read-only, fresh conversation: task + plan + summary only).
   It never sees the worker's reasoning, so it cannot rubber-stamp it. It
   opens every deliverable, checks path, format, completeness, and recomputes
   the key numbers independently with code — flagging any number it cannot
   reproduce or any unit that does not match the task. It replies `PASS` or a
   numbered list of gaps; up to two fix rounds feed the gaps back to the
   worker while time remains.

Supporting machinery, inherited from the official samples and kept intact:
exponential-backoff retries on 429/5xx/timeouts (never retrying a 400 without
changing the request); context-overflow handling that trims the oldest tool
results to 1,000 characters; a 4-minute wrap-up before the deadline so the
harness always finishes with a summary instead of dying mid-call; and usage
reporting per model call so cost is measured, not guessed.

Two deliberate choices differ from the `plan-verify` sample. First, the model
is Gemini 3.8 Flash at reasoning effort `medium` (set in `submission.yaml`,
overridable with `REASONING_EFFORT`), not Opus at maximum effort. Flash at
`medium` keeps the per-task token bill low while the verifier — a second,
independent pass — catches the slips that lower effort introduces. Second,
the unit discipline above is written into the worker and verifier prompts,
not left to the model's habits: in engineering, a correct number with the
wrong unit is a wrong answer, and the grading rule makes this expensive —
for constraint/objective tasks, breaking any hard safety or feasibility
constraint caps the item at 0.4 (`s = 0.4p + 0.6GO'`, with `G = 0`).

## 3. Why it should generalise (Cross-model generalisability)

Nothing in the harness is Flash-specific. It uses only the OpenAI Chat
Completions API — the same interface all eleven sponsored models expose —
with `reasoning_effort` as the single model-dependent knob (Claude models get
`max`, GLM/GPT-6/DeepSeek get `max`, everything else `medium` by default).
Prompt-cache markers are applied only when the model name contains `claude`;
every other model caches automatically. The harness reads the model URL and
key from the environment (`OPENAI_BASE_URL` / `OPENAI_API_KEY`), never from
the repository, so swapping the model is a one-line change to
`submission.yaml`. The roles, prompts and budgets are written in
model-neutral language — plan, compute with code, verify independently —
which is why the same code should transfer to a stronger model (e.g.
`gemini-4-neon` or `claude-opus-5-5`) if the dev run shows Flash is the
bottleneck rather than the harness. That swap is the first experiment queued
after the dev run: same harness, one model changed, same 29 tasks.

## 4. Cost and scaling (Efficiency & scaling)

Figure 2 plots the published paper values and our target. The frontier's
expensive end (Opus 5.5, 50.6%, $17.18) is not our competition; the cheap end
is. Flash in Claude Code already demonstrates ~28.3% at ~$2.58 on the full
85-task set. Our target band is 25–35% mean on the 29 dev tasks at $1–3 per
task: comfortably above the 0.138 Pareto-eligibility line, at roughly
one-sixth the cost of the top configuration. The mechanism is threefold:
(a) a cheaper model; (b) `medium` reasoning effort, which cuts thinking
tokens — the dominant cost on 6-hour tasks where the paper's best
configuration burns 27M tokens per task; (c) time-boxed roles, so the planner
cannot eat the budget and the verifier only runs while ≥2 minutes remain
before its wrap-up, with fix rounds capped at two.

Scaling is linear and boring, which is the point: each task runs in its own
container with its own 2 CPU / 4 GB, the harness holds no state between
tasks, and the only shared resource is the model endpoint. The harness's own
overhead is negligible (a Python WebSocket server; the smoke test ran the
full three-role loop in seconds against a stub model). The real cost driver is
model tokens, and the verifier's extra pass is the price we pay for it —
roughly one additional short conversation per task, bounded by the same
time-boxing. If the dev run shows the verifier's cost exceeds its score gain,
the fix is to run the verifier only on tasks where the worker's self-check
flags uncertainty, rather than always.

## 5. What we have verified, and what we have not (Failure analysis)

**Verified so far.** `kit validate` passes
(`ple-plan-verify-flash, google-cloud/gemini-3.8-flash`). A local smoke test
drove `serve.py` end to end with a stub OpenAI-compatible model and a mock
evaluator speaking protocol v1: planner read the input, worker computed a
bending moment with code (54.0 kN·m, `M = wL²/8`), wrote the memo, verifier
read it and replied `PASS`, and the harness sent `done` with the correct
summary. That proves the plumbing — WebSocket, tool loop, three roles, fix
rounds, final message — but it is **not** a dev-task score: the stub model
was scripted, and the task was a toy calculation.

**Not yet verified.** `kit check` stops at the model stage on this machine:
`submission.yaml` passes, but there is no model proxy
(`MODEL_PROXY_URL`/`MODEL_PROXY_KEY` unset — a Google Cloud project is
needed) and no Docker at all (no daemon, no socket, no podman), so the
build/smoke stages cannot run here. The dev run needs Docker + Harbor +
access to the gated Hugging Face dev dataset + a model proxy backed by a
Google Cloud project, plus a judge for the rubric tasks. Until that run
exists, there is no dev score, no `artifacts/` (`kit artifacts` refuses:
0 of 29 dev tasks usable), and no submission — this writeup is a draft, and
Figure 3 is a design analysis, not a measurement.

Figure 3 lists the five failure modes the harness is built to catch, and
where it is exposed. Arithmetic and unit errors are the most heavily defended
(double recomputation, independent verifier); missing or wrong-format
deliverable parts are the planner's job to prevent. Wrong method or standard
is the residual risk no prompt can fully remove — the planner can only choose
from what the model knows. Context overflow on 6-hour tasks is handled by
trimming, not solved. And the open gap, stated plainly: this harness does
not call task MCP servers (documents, spreadsheets, email, CAD). The kit
warns about this at the `mcp` stage. Tasks whose answers live behind MCP
tools will fail until `mcp_find`/`mcp_call` (as in the official
`custom-openai` sample) is added — the first change queued after the dev run,
prioritised by how many dev tasks actually need MCP.

**What happens next.** (1) Run `kit check`, then `eval/run.py` on the 29 dev
tasks on a Docker machine with dataset access and a model proxy. (2) Replace
Figures 2–3 with the measured dev score, per-task cost, and the real failure
breakdown from `artifacts/` + `manifest.json`. (3) If the mean is below
0.138, raise effort to `high` or swap the model before touching the harness;
if MCP tasks dominate the failures, add MCP support; only then submit the
Writeup with the repository link and commit SHA.

## References

- Han et al., *PLE: Physical-Engineering's Last Exam*, arXiv:2610.30537
  (scores, costs, and the 56%-at-15% Flash observation).
- `google-research/ple` — competition kit, `docs/rules.md`,
  `docs/models.md`, `kit/README.md`, `sample_submissions/plan-verify`.
- Kaggle competition: Google — Agent Harness on Physical-Engineering's Last
  Exam (deadline 2027-01-05; Stage 1 Writeup ≤ 2,000 words; Stage 2: 56
  hidden tasks, 3 runs, mean ≥ 0.138 for Pareto eligibility).
