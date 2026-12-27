# Taxonomy (Phase 2)

Three-check = what else must agree after a change.

| Category | Target | Look out for | Three-check |
|---|---|---|---|
| `global-instructions` | `~/.claude/CLAUDE.md` | loads in every session: only what is important enough; no overlap with `rules/` | MEMORY.md |
| `rules` | `~/.claude/rules/*` | overlap or conflict with other rules; `security.md` with special care | CLAUDE.md, MEMORY.md |
| `memory` | `~/.claude/projects/<project>/memory/*`; global setup, harness, tools = `<YOUR_CLAUDE_PROJECT_SLUG>`, one repository = `C--w-<name>` | MEMORY.md soft limit 150 lines, warn from 140; `lessons.md` only for what recurs or costs much | MEMORY.md is the index for every session |
| `settings` | `~/.claude/settings.json`, `~/.claude/settings.local.json` | no effect within the session; clean the allow list from time to time | numbers in MEMORY.md |
| `hooks` | `~/.claude/hooks/*.sh` | conflicts between hooks (`lessons.md` §4); order cannot be controlled; each costs time on every call | hooks array of `settings.json`, MEMORY.md |
| `scripts` | `~/.claude/scripts/*` | Windows and Git Bash; grep BRE traps (`lessons.md` §1) | MEMORY.md |
| `skills` | `~/.claude/skills/*/` | EN/ZH pairs (pitfall #2); token cost | MEMORY.md, the changelog |
| `mcp` | `~/.mcp.json`, `enabledMcpjsonServers` in `settings*.json` (the server must be listed there), backup in `.claude.json` | Windows command rules (`lessons.md` §2) | MEMORY.md |
| `workflows` | a process across several files | understand all dependencies first | CLAUDE.md, rules and scripts together |
| `new-skill` | new `~/.claude/skills/<name>/` | does an installed or marketplace skill do it already? build it by `~/.claude/references/skill-evaluation-routing.md` | new entry in MEMORY.md |
| `new-rule` | new `~/.claude/rules/<name>.md` | could it join an existing rule? | reference in CLAUDE.md? |
| `tool-acquisition` | by kind of tool | see below | new entry in MEMORY.md |
| `patterns` | whatever the pattern would serve | **name at least one concrete use**; "could inform" is not enough → not `patterns` | that of the target; as a reference that of `ref_*.md` |
| `other` | the user says | pause and ask | |

**`tool-acquisition`** answers four questions: trust (source, author, stars, maintenance), overlap with what is there, cost (tokens, dependencies, upkeep) against benefit, build or buy. **Hard gate**: a skill passes `/skill-vetter`, an MCP server the MCP section of `rules/security.md`; for npm and pip warn of supply-chain risk. `/skill-vetter` not available → abort (fail closed).
