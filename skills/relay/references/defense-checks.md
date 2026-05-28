# Defense Line Checks

Read this file at `---relay done` to dispatch applicable defense checks.

Match defense_lines from config.json against the patterns below. Report results to user (informational, not blocking).

> **Precedence**: When a check name appears in both Complex Checks and Execution Checks sections, use the Execution Check version at `done` time. Complex checks will take full effect once the `review` command (Phase 2) is implemented.

## Simple Checks (Grep/Read by relay skill)

### seed-set
- **Pattern**: Grep for `set.seed(<your-seed>)` in R scripts (`*.R`, `*.Rmd`) or `random.seed(<your-seed>)` / `np.random.seed(<your-seed>)` in Python scripts (`*.py`). Also check for `torch.manual_seed(<your-seed>)` if deep learning frameworks are present
- **Pass**: at least one match found before any stochastic operation
- **Fail**: no match — remind user per academic-workflow.md § Reproducibility

### no-hardcoded-paths
- **Pattern**: Grep for absolute paths (`C:/Users/`, `/home/`, `~/`) in project scripts. Note: `~/` may match legitimate dotfile references (e.g., `~/.gitignore`); use judgment to exclude standard config file references
- **Pass**: no matches (or only in comments/config/dotfile references)
- **Fail**: list offending files and lines

### documented
- **Pattern**: Read project README or main script header; check for purpose description
- **Pass**: documentation exists
- **Fail**: suggest adding a brief description

### raw-processed-separated
- **Pattern**: Check project directory structure via Glob for separate `data/raw/` and `data/processed/` (or equivalent)
- **Pass**: distinct directories exist
- **Fail**: suggest separation

## Complex Checks (delegated to reviewer agents)

These are NOT run by the relay skill. They are listed here for reference — the `review` command (Phase 2) will dispatch them to the appropriate reviewer agent.

### STROBE-checked
- **Agent**: domain-reviewer
- **Check**: STROBE compliance

### results-reproducible
- **Agent**: domain-reviewer + r-reviewer
- **Check**: verify reproducibility

### no-orphan-comments
- **Agent**: domain-reviewer
- **Check**: cross-reference response letter with manuscript changes

### point-by-point-complete
- **Agent**: domain-reviewer
- **Check**: all reviewer comments addressed

### track-changes-match
- **Agent**: domain-reviewer
- **Check**: track changes reflect claimed modifications

### reviewer-signoff
- **Agent**: domain-reviewer
- **Check**: final approval
- **Note**: Reserved for Phase 2 `review` command or custom configs; not referenced by any preset

## Execution Checks (user confirmation)

These require the user to confirm manually or run commands:

### code-runnable
- **Prompt**: "Has the code been run successfully? [Y/N]"

### tests-pass
- **Prompt**: "Have tests passed? [Y/N/NA]"

### word-limit
- **Prompt**: "Confirm word count is within funder limits [Y/N]"

### budget-justified
- **Prompt**: "Confirm budget justification is complete [Y/N]"

### timeline-realistic
- **Prompt**: "Confirm timeline is achievable [Y/N]"

<!-- Complex Fallbacks (until review command is implemented) -->

### point-by-point-complete
- **Prompt**: "Confirm all reviewer comments addressed? [Y/N]"

### track-changes-match
- **Prompt**: "Confirm track changes match modifications? [Y/N]"

### no-orphan-comments
- **Prompt**: "Confirm no orphan comments in response letter? [Y/N]"

### results-reproducible
- **Prompt**: "Confirm results have been reproduced? [Y/N]"

### STROBE-checked
- **Prompt**: "Confirm STROBE checklist reviewed? [Y/N]"
