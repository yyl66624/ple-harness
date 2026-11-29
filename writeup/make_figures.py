"""Generate the three writeup figures for ple-plan-verify-flash.

Fig 1: architecture (real design).
Fig 2: score vs cost — published PLE paper points only, plus our TARGET band
  (explicitly labelled, NOT measured: no dev run has happened yet).
Fig 3: expected failure modes and mitigations (design analysis, no invented
  shares; to be replaced by the dev-set breakdown after eval/run.py).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})
OUT = "figures"

# ---------------- Fig 1: architecture ----------------
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5.2)
ax.axis("off")


def box(x, y, w, h, title, body, fc="#eef4fb", ec="#2f5d8a"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="top",
            fontsize=11, fontweight="bold")
    ax.text(x + w / 2, y + h - 0.75, body, ha="center", va="top",
            fontsize=9, color="#333333")


def arrow(x1, y1, x2, y2, label=""):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=13, color="#2f5d8a", lw=1.3))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.18, label, ha="center",
                fontsize=8, color="#2f5d8a")


box(0.2, 3.6, 2.2, 1.3, "Evaluator", "sends task\n6 h limit, 2 CPU / 4 GB", fc="#fdeede", ec="#9a5b13")
box(3.9, 3.6, 2.2, 1.3, "serve.py", "WebSocket server\ntaskbridge protocol", fc="#eef4fb", ec="#2f5d8a")
box(7.6, 3.6, 2.2, 1.3, "Model API", "gemini-3.8-flash\nmedium effort", fc="#e8f5e9", ec="#2e7d32")
box(3.9, 0.5, 2.2, 1.3, "Task container", "bash / read / write\nMCP servers (unused)", fc="#f3e8fd", ec="#6a3fb5")
box(0.2, 0.5, 2.2, 1.3, "Grader", "checks / rubric /\nchecks-judge, 0–1", fc="#fdeede", ec="#9a5b13")
box(7.6, 0.5, 2.2, 1.3, "Roles", "Planner → Worker →\nVerifier (≤2 fix rounds)", fc="#eef4fb", ec="#2f5d8a")
arrow(2.4, 4.25, 3.9, 4.25, "task (WS)")
arrow(6.1, 4.25, 7.6, 4.25, "chat completions")
arrow(7.6, 4.25, 6.1, 4.05, "")
arrow(5.0, 3.6, 5.0, 1.8, "exec / read / write")
arrow(6.1, 1.15, 2.4, 1.15)
ax.text(3.15, 1.32, "deliverables", ha="center", fontsize=8, color="#2f5d8a")
ax.text(5, 5.05, "Figure 1 — ple-plan-verify-flash architecture", ha="center",
        fontsize=12, fontweight="bold")
plt.tight_layout()
plt.savefig(f"{OUT}/fig1-architecture.png", dpi=170)
plt.close()

# ---------------- Fig 2: score vs cost ----------------
fig, ax = plt.subplots(figsize=(8.2, 5.0))
ax.set_xscale("log")
ax.set_xlabel("Cost per task (US$, log scale)")
ax.set_ylabel("Mean score on PLE (85 tasks)")
ax.set_title("Figure 2 — Score vs cost (published paper values + our target)",
             fontsize=11, fontweight="bold")
ax.set_xlim(0.5, 40)
ax.set_ylim(0, 0.60)
ax.axhline(0.138, color="#b03030", ls="--", lw=1.2)
ax.text(0.52, 0.148, "Stage 2 Pareto eligibility: mean ≥ 0.138", color="#b03030",
        fontsize=9)
# Published points (Han et al., arXiv:2610.30537)
ax.scatter([17.18], [0.506], s=110, marker="D", color="#1f77b4",
           label="Claude Opus 5.5 in Claude Code — 50.6%, $17.18 (paper)", zorder=5)
ax.scatter([6.63], [0.257], s=90, marker="s", color="#7f7f7f",
           label="Median pair — 25.7%, $6.63 (paper)", zorder=5)
ax.scatter([2.58], [0.283], s=110, marker="o", color="#2ca02c",
           label="Gemini 3.8 Flash in Claude Code — ~28.3%, ~$2.58\n"
                 "(paper: 56% of top score at 15% of its cost)", zorder=5)
# Our target band (NOT measured)
ax.axhspan(0.25, 0.35, xmin=0.18, xmax=0.42, color="#ffdd99", alpha=0.55)
ax.text(1.15, 0.315, "OUR TARGET\n(plan-verify + Flash,\nmedium effort)\nNOT MEASURED YET",
        fontsize=9, color="#7a5b00", ha="left", va="center")
ax.grid(True, which="both", alpha=0.3)
ax.legend(fontsize=8.5, loc="lower right")
plt.tight_layout()
plt.savefig(f"{OUT}/fig2-score-vs-cost.png", dpi=170)
plt.close()

# ---------------- Fig 3: failure modes (design analysis) ----------------
fig, ax = plt.subplots(figsize=(9.5, 5.0))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5.75)
ax.axis("off")
ax.text(5, 5.62, "Figure 3 — Expected failure modes and mitigations (design analysis)",
        ha="center", fontsize=11.5, fontweight="bold")
ax.text(5, 5.32, "No dev-set run has happened yet: shares are NOT measured. This table states\n"
        "what the harness is built to catch; the real dev-set breakdown replaces it after eval/run.py.",
        ha="center", va="top", fontsize=8.5, color="#b03030")
rows = [
    ("Arithmetic / unit errors", "Worker recomputes in code;\nverifier recomputes independently", "High"),
    ("Missing / wrong-format parts", "Planner lists every deliverable\n+ path + format; verifier checks all", "High"),
    ("Wrong method / standard", "Planner inspects task files first;\nworker follows the plan", "Medium"),
    ("Context overflow\non long tasks", "Old tool results trimmed\n(CUT_KEEP); wrap-up at 4 min", "Medium"),
    ("MCP-heavy tasks\n(tools unused)", "KNOWN GAP — no MCP calls yet;\nadd mcp_find / mcp_call next", "Open"),
]
y = 4.25
ax.text(0.3, y + 0.15, "Failure mode", fontsize=10, fontweight="bold")
ax.text(4.4, y + 0.15, "Mitigation in this harness", fontsize=10, fontweight="bold")
ax.text(8.6, y + 0.15, "Covered?", fontsize=10, fontweight="bold")
for mode, mit, cov in rows:
    ax.plot([0.2, 9.8], [y, y], color="#cccccc", lw=0.8)
    ax.text(0.3, y - 0.28, mode, fontsize=9.5, va="top")
    ax.text(4.4, y - 0.28, mit, fontsize=9.5, va="top")
    ax.text(8.6, y - 0.28, cov, fontsize=9.5, va="top",
            color="#2e7d32" if cov in ("High", "Medium") else "#b03030",
            fontweight="bold")
    y -= 0.72
plt.tight_layout()
plt.savefig(f"{OUT}/fig3-failure-breakdown.png", dpi=170)
plt.close()
print("figures written")
