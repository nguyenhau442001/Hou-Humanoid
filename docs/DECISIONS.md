# Design Decisions

One entry per design decision, newest first, 3–5 lines each: what was chosen, why, and which alternatives were
dropped. Add the entry in the same change as the code (see `AGENTS.md` §1.2).

Template:

```markdown
## YYYY-MM-DD — <short title>
- **Chose:** <what>
- **Why:** <the reason, with the number or constraint behind it>
- **Dropped:** <alternative> — <why not>
- **Files:** <paths>
```

---

## 2026-12-07 — Human-in-the-loop rules for AI agents
- **Chose:** Agents plan first, work on one small branch per task, never commit or push; the owner stages with
  `git add -p` and writes the core (kinematics, control loops, TF) themselves.
- **Why:** Every line in the repo is one the owner can explain, and every commit is the owner's own.
- **Dropped:** Agents auto-committing to `main` (the earlier rule) — fast, but it produced diffs no one reviewed.
- **Files:** `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`
