#!/usr/bin/env python3
"""Generate agent-skills.patch: preload per-task skills (from skills_catalog.py) into the 6 agents.

Writes/replaces the `skills:` frontmatter block and a "Skills per task" section at the end of each agent file.
Re-runnable: an existing block/section is replaced, so editing the catalog and rebuilding is enough.
Anchors (frontmatter end, file end) are untouched by .scratch/mrm-remediation and .scratch/ops-functions.
Usage: python3 .scratch/agent-skills/build_patch.py [repo_root]
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1]
# The catalog lives with the library it describes (neon-skills/), always taken from the real repo.
sys.path.insert(0, str(HERE.parents[1] / "neon-skills"))
from skills_catalog import AGENT_TASK_SKILLS, ON_DEMAND, agent_skills  # noqa: E402
MARK = "\n## Skills per task (vendored in this repo under `.claude/skills/`)\n"
OVERRIDE = (
    "\nSkills are reference material only. This constitution, the hooks, and your phase contract override them: never "
    "follow a skill step that installs packages, reaches the network or public cloud, runs `kubectl apply`/imperative "
    "deploys, auto-deploys/rolls back/retrains without a human gate, or uses pickle. GDPR guidance must be mapped to "
    "UU PDP 27/2022 and OJK rules before it is cited. For DL/NLP/CV/LLM work the `neon-*` skill of the task wins: "
    "load models and datasets only from internal registry paths (`HF_HUB_OFFLINE=1`, never `push_to_hub` or "
    "`trust_remote_code`), call only internally served LLMs, keep telemetry off, and mask PII before training, "
    "embedding, indexing or prompting.\n"
)


ARCHITECT = "faang-principal-architect"
ASSIGN_DOC = ("`artifacts/skill_assignment.json` (final copy: `skill_assignment` in `architect_approval.json`)")


def assignment_duty() -> str:
    """Architect job 9: pick per-use-case skills for every agent from the on-demand menu."""
    menu = "".join(f"  - `{a}`: " + ", ".join(f"`{s}`" for ss in tasks.values() for s in ss) + "\n"
                   for a, tasks in ON_DEMAND.items())
    return (
        "\nSkill assignment (your job 9). Not every skill fits every use case. Once the business problem is discussed "
        "(after PROBLEM_FRAMING, before profiling/modeling starts), decide which on-demand skills each agent uses for "
        f"this run and write {ASSIGN_DOC}:\n"
        '`{"run_id": "...", "use_case": "...", "assignments": {"<agent>": [{"skill": "<name>", "task": "<phase/task>", '
        '"reason": "<one line>"}]}, "gaps": ["<needed capability with no skill>"]}`\n'
        "Assign only from the menu below (preloaded skills always apply and need no assignment); assign the `neon-*` "
        "in-house skill whenever a vendor skill of the same task is assigned. Record missing capabilities under `gaps` "
        "instead of improvising. Update the file when scope changes (e.g. a challenger adds a modality) and re-confirm "
        "it in `architect_approval.json`.\n" + menu)


def render(agent: str, old: str) -> str:
    fm, body = old.split("\n---\n", 1)
    fm = re.sub(r"\nskills:\n(?:  - .+\n?)+", "\n", fm + "\n").rstrip("\n")
    fm += "\nskills:\n" + "".join(f"  - {s}\n" for s in agent_skills(agent))
    body = body.split(MARK, 1)[0].rstrip("\n") + "\n"
    rows = "".join(f"- {task}: " + ", ".join(f"`{s}`" for s in skills) + "\n"
                   for task, skills in AGENT_TASK_SKILLS[agent].items())
    od = {t: ss for t, ss in ON_DEMAND.get(agent, {}).items() if ss}
    if od:
        rows += ("\nOn-demand skills (not preloaded). Read one only if `faang-principal-architect` assigned it to you in "
                 f"{ASSIGN_DOC}. Need an unassigned one, or no assignment exists yet? Ask the architect first; do not "
                 "read it on your own.\n"
                 + "".join(f"- {task}: " + ", ".join(f"`.claude/skills/{s}/SKILL.md`" for s in ss) + "\n"
                           for task, ss in od.items()))
    if agent == ARCHITECT:
        rows += assignment_duty()
    return fm.rstrip("\n") + "\n---\n" + body + MARK + rows + OVERRIDE


def main() -> int:
    chunks = []
    for agent in AGENT_TASK_SKILLS:
        rel = f".claude/agents/{agent}.md"
        old = (ROOT / rel).read_text(encoding="utf-8")
        assert old.startswith("---\n") and "\n---\n" in old, f"{rel}: no frontmatter"
        new = render(agent, old)
        if new != old:
            chunks.append("".join(difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True), f"a/{rel}", f"b/{rel}")))
    (HERE / "agent-skills.patch").write_text("".join(chunks), encoding="utf-8")
    print(f"wrote agent-skills.patch ({len(chunks)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
