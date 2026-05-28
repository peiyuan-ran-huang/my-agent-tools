# SHARINGAN Taxonomy: Classification Reference

> This file is used by Phase 2 (Classification). SKILL.md has a category summary table; this file provides the detailed description for each category.

## Categories

### `global-instructions`
- **Target**: `~/.claude/CLAUDE.md`
- **Typical insights**: workflow rules, output-style preferences, global behavioral constraints
- **Review points**: CLAUDE.md is minimal (currently ~34 lines); new content must be important enough; avoid duplicating `rules/`
- **Three-check**: referenced by MEMORY.md "Operational Notes"; loaded by every session

### `rules`
- **Target**: `~/.claude/rules/*` (all rule files; includes `.md` rules and supporting files like `.R` examples)
- **Typical insights**: new academic-writing conventions, security policies, code-style rules
- **Review points**: check for duplication or conflict with existing rule files; modifying security.md needs extra caution
- **Three-check**: path referenced by CLAUDE.md; indirectly referenced by MEMORY.md

### `memory`
- **Target**: `~/.claude/projects/<project>/memory/*` (MEMORY.md + topic files)
- **Typical insights**: new operational experience, tool-usage lessons, config-change records
- **Review points**: MEMORY.md ~150-line soft cap (warn at 140+); lessons.md only records high-recurrence / high-cost problems
- **Three-check**: MEMORY.md is the global index file; changes affect every session

### `settings`
- **Target**: `~/.claude/settings.json`, `~/.claude/settings.local.json`
- **Typical insights**: permission-rule optimization, hook config, plugin management
- **Review points**: mid-session changes have no effect (settings are cached); allow-list auto-growth needs periodic cleanup
- **Three-check**: numbers referenced by MEMORY.md "Plugin Ecosystem"

### `hooks`
- **Target**: `~/.claude/hooks/*.sh`
- **Typical insights**: new security-protection hooks, automation hooks
- **Review points**: hook-conflict risk (lessons.md §4); execution order not controllable; hook average latency ~694ms
- **Three-check**: referenced by the settings.json hooks array; referenced by MEMORY.md Hooks entries

### `scripts`
- **Target**: `~/.claude/scripts/*` (`.sh`, `.bat`, and related documentation)
- **Typical insights**: maintenance-script optimization, new automation scripts
- **Review points**: Windows/Git Bash compatibility; grep BRE syntax pitfalls (lessons.md §1)
- **Three-check**: referenced by MEMORY.md; involved in the CLAUDE.md three-check protocol

### `skills`
- **Target**: `~/.claude/skills/*/ (SKILL.md + supporting files)` (custom skills: qc, audit, claudeception, agent-reach, sharingan, etc.)
- **Typical insights**: improvements to existing skills, new trigger patterns, better output formats
- **Review points**: when modifying others' skills, check EN/ZH sync requirements (pitfalls #2); token-cost awareness
- **Three-check**: referenced by MEMORY.md Plugin Ecosystem; changelog.md (in `memory/` or the target skill itself) needs updating

### `mcp`
- **Target**: `~/.mcp.json` (plus `settings*.json` for `enabledMcpjsonServers` and `.claude.json` backup)
- **Typical insights**: new MCP server recommendations, existing-server config optimization
- **Review points**: Windows MCP command rules (lessons.md §2); must be listed in enabledMcpjsonServers
- **Three-check**: referenced by MEMORY.md "Plugin Ecosystem"; backed up by .claude.json

### `workflows`
- **Target**: process patterns spanning multiple files
- **Typical insights**: new workflow patterns, optimization of existing processes
- **Review points**: involves multi-file changes, so the three-check scope is larger; needs a full understanding of the dependency graph
- **Three-check**: may involve coordinated changes across CLAUDE.md + rules + scripts

### `new-skill`
- **Target**: create a new `~/.claude/skills/<name>/` directory
- **Typical insights**: a brand-new skill idea inspired by external material
- **Review points**: first check whether existing marketplace skills already provide similar functionality; follow skill-creator conventions
- **Three-check**: after creation, add an entry to MEMORY.md Plugin Ecosystem

### `new-rule`
- **Target**: create `~/.claude/rules/<name>.md`
- **Typical insights**: a new behavioral rule inspired by external material
- **Review points**: check whether it can be merged into an existing rule file; avoid rule bloat
- **Three-check**: after creation, check whether it needs to be referenced in CLAUDE.md

### `tool-acquisition`

- **Target**: depends on the tool type (skill → `~/.claude/skills/`, MCP → `~/.mcp.json`, package → system)
- **Typical insights**: external material recommends installing a new tool, downloading a new plugin, or self-developing new functionality
- **Review points**: must answer 4 questions — ① trustworthiness (source, author, stars, maintenance activity) ② functional overlap (do existing tools already cover this?) ③ cost-benefit (token overhead, dependencies, maintenance burden vs actual value) ④ build vs buy (download ready-made vs develop your own?)
- **Hard gate**: skills must pass `/skill-vetter`; MCP servers must pass the security.md § MCP Server Security review; npm/pip packages need a supply-chain risk warning. If `/skill-vetter` is unavailable (load failure, missing file), the tool-acquisition flow must abort — fail-closed, not fail-open.
- **Three-check**: after installation, add an entry to MEMORY.md Plugin Ecosystem

### `patterns`
- **Target**: depends on the pattern type — may inform any existing category or future design decision
- **Typical insights**: design principles, workflow paradigms, architectural idioms, cross-domain techniques
- **Review points**: must state at least one concrete application scenario — "could inform" is not enough. A pattern name with no concrete scenario → do not classify as patterns. Difference between patterns and `other`: `other` = "not sure which category"; `patterns` = "I know this is a transferable principle, specifically applied to [X]"
- **Three-check**: a pattern that leads to a concrete change → follow the target category's three-check. Reference only → follow the three-check for ref_*.md

### `other`
- **Target**: user confirmation
- **Behavior**: pause and ask the user to specify the concrete optimization target
- **Use case**: the material's domain doesn't belong to any of the categories above (rare)
