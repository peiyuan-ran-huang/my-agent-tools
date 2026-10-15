# -*- coding: utf-8 -*-
"""/auto-run audit-log retention: the executable rule and its only carrier.

commands/auto-run.md (v2.0.0+) states the retention policy in a few lines and
points here. Until v1.5.19 the command file carried the whole rule as prose
and scripts/assert_autorun_prune_predicate.py carried it as a predicate; the
predicate was what executing runs actually used. The predicates and every
fixture list below are moved VERBATIM from that file (function bodies,
inline comments, fixture rows). The prose and its version history are in
the local command history; the three decisions
behind the rule are docs/adr/0008-auto-run-retention-policy.md.

Usage:
  python autorun_prune.py --inventory
      Print, before any directory is created: the newest run (by directory
      mtime) and its last status marker, then every IN_PROGRESS run with its
      session id (or "unknown") and its decision-log.md age in minutes.
      Data only; the command file decides what to do with it.
  python autorun_prune.py --new-run --session ID
      Create run-YYYYMMDD-HHMMSS-<rand>/decision-log.md with an IN_PROGRESS:
      header recording the session id, print "run: <path>", then run the
      prune pass with that run as the current run and print its cleanup line.
  python autorun_prune.py --prune [--current NAME] [--dry-run]
      Run the prune pass only. --dry-run moves, adopts and purges nothing; it
      prints one verdict line per entry and then the cleanup line. --current
      must name an existing run-* directory under the root, spelled exactly
      as stored (else exit 2).
  python autorun_prune.py --write-readme
      Write the folder README from POLICY below. An existing README that
      differs is first renamed to README.md.prev-YYYYMMDD[-n], never deleted.
  python autorun_prune.py --selftest
      Fixtures, fault-injection mutants and filesystem legs in a scratch root,
      which is removed when every check passes and kept for diagnosis when
      any fails.

  Test-only options: --root DIR (stands in for C:/tmp/auto-run-logs),
  --today YYYY-MM-DD. A --today other than the real date is refused unless
  --root names a directory other than the live one (compared as directories,
  so a short name or another spelling of the live root is refused too; a
  root that is or sits under a link is refused without being followed).

The prune pass, in this order (the cleanup line reports each part):
  1. Rank every run-* directory by DIRECTORY mtime (newest first). Classify
     each with classify_run: status = the last column-0 line that starts with
     IN_PROGRESS:, PAUSED: or COMPLETED: in its decision-log.md (anything
     else, including a heading such as "## COMPLETED", is not a marker; no
     marker -> NONE -> never pruned); log age = calendar days since the
     decision-log.md mtime. The current run is never moved.
  2. Stage 1: each MOVE gets the admission sentinel .trashed-by-auto-run
     (admitted: <today>, window_days: 7) and is renamed into _trash/ as
     trashed-<today>--<name>, appending -2, -3, ... on a collision.
  3. Adoption: a prefix-less run-* occupant of _trash/ whose last marker is
     COMPLETED gets the same sentinel and prefix. Nothing else is adopted.
  4. Stage 2: a trashed-* entry is removed only when classify_trash says
     PURGE, i.e. its own sentinel is parseable, agrees with the name date,
     and its OWN window_days has elapsed. QUARANTINE entries are left and
     named. Sentinel removed last, so an interrupted purge is retried.
  Any error is recorded in the cleanup line and the entry is skipped; the
  pass never raises and never fails the caller. A _trash/ that is a link or
  not a directory is reported in the cleanup line on every pass, whether or
  not anything was due to move.

Links are never followed: a run-* entry that is a link or junction is ranked
by its own (lstat) mtime and kept with reason "link" before anything inside
it is read, a decision-log.md that is a link reads as no marker, and the
root must be on drive C with no link at or above it. The drive rule
(rules/research-data-policy.md) is why: a junction under C:/tmp can point
at another drive.

Session id: the LAST column-0 "- session:" line in the log (or a v1 header's
bare "session:" line). A run resumed by another session records the new
owner with a fresh "- session:" line.

Calendar days, not elapsed time: ages are differences of local calendar
dates, so an age over N means at least N full local days have passed (from
late on day 0 to early on day N+1). A spring-forward clock change inside
that span removes one hour, so an entry can leave up to one hour before N x
24 elapsed hours; otherwise it can stay up to one day longer than an
elapsed-time reading would keep it. This is the comparison the v1.5.x
predicate made; it is kept unchanged.

Exit codes: 0 done (prune errors are reported in the line, not the code);
1 --new-run could not create the run directory, or --selftest failed;
2 bad arguments; 3 the root is not on drive C, is or sits under a link, or
is not a directory.
"""
import datetime
import io
import os
import pathlib
import re
import secrets
import shutil
import stat
import sys
import tempfile
import time

LIVE_ROOT = pathlib.Path("C:/tmp/auto-run-logs")
SENTINEL = ".trashed-by-auto-run"
LOG = "decision-log.md"
MARKER_RE = re.compile(r"^(IN_PROGRESS|PAUSED|COMPLETED):")
SESSION_RE = re.compile(r"^(?:- )?session:\s*(\S+)")

# ---------------------------------------------------------------------------
# Moved verbatim from scripts/assert_autorun_prune_predicate.py
# ---------------------------------------------------------------------------
BOUNDARY = "20260820"   # section 6 Scope: strictly after v1.5.10's own date
AGE_COMPLETED = 30
AGE_PAUSED = 180
RECENT_N = 20
TRASH_GRACE = 7


def classify_run(name, status, log_age_days, recent_rank, tied_at_cutoff=False):
    """Section 6 Scope + Rule, as one predicate. Returns MOVE or KEEP.

    log_age_days: age by the run's own decision-log.md mtime (v1.5.13).
    recent_rank : 1 = newest, ranked by DIRECTORY mtime -- a different clock,
                  on purpose, because it must be total over the population.
    tied_at_cutoff: directory mtime equals the RECENT_N-th.
    """
    if status not in ("COMPLETED", "PAUSED", "IN_PROGRESS"):
        # no parseable marker -> ineligible for every automatic tier, Backstop
        # only. v1.5.12 states this in section 6 Scope; until then this branch
        # was the ONLY statement of the rule, i.e. the instrument was encoding
        # something the spec did not contain (Opus gate, Minor).
        return "KEEP"
    # recent-20 floor, status-agnostic, ties PROTECTED (v1.5.11)
    if recent_rank <= RECENT_N or tied_at_cutoff:
        return "KEEP"
    if status == "COMPLETED":
        # the grandfather gate is NOT consulted for COMPLETED runs
        return "MOVE" if log_age_days > AGE_COMPLETED else "KEEP"
    # PAUSED / IN_PROGRESS: grandfather gate first
    stamp = name[4:12] if name.startswith("run-") else ""
    if not (len(stamp) == 8 and stamp.isdigit()):
        return "KEEP"                      # undated -> pre-boundary, never pruned
    if stamp < BOUNDARY:
        return "KEEP"                      # grandfathered
    return "MOVE" if log_age_days > AGE_PAUSED else "KEEP"


def classify_run_retired(name, status, dir_age_days, recent_rank,
                         tied_at_cutoff=False):
    """v1.5.12 and earlier: the SAME rule fed the DIRECTORY's mtime.

    Deliberately not a copied body. The rule did not change in v1.5.13; the
    clock feeding it did, so a duplicated body would be free to drift and
    would then be testing two rules rather than two clocks.
    """
    return classify_run(name, status, dir_age_days, recent_rank,
                        tied_at_cutoff)


def classify_trash(name, last_marker, name_date_age_days, sentinel=None):
    """Two-stage delete + adoption. PURGE / ADOPT / QUARANTINE / KEEP.

    v1.5.12: the purge key is PROVENANCE, not the name. `sentinel` models the
    `.trashed-by-auto-run` file stage 1 and the adoption clause write:
    None (absent) or {"admitted_age_days": int, "window_days": int,
    "parseable": bool}. The name is a cheap precondition and a label.

    Why the name alone could not do this job: every run directory is called
    `run-YYYYMMDD-...`, so a hand-moved PAUSED/IN_PROGRESS run given the
    prefix a user copied from its siblings matches the name-shape test
    exactly. Measured against the v1.5.11 form of this function, that case
    returned PURGE with a zero-length window.
    """
    if not name.startswith("trashed-"):
        # legacy adoption: ONLY a run-* whose last marker is COMPLETED
        if name.startswith("run-") and last_marker == "COMPLETED":
            return "ADOPT"
        return "KEEP"
    rest = name[len("trashed-"):]
    date, sep, tail = rest.partition("--")
    parts = date.split("-")
    parseable = (sep == "--" and len(parts) == 3 and
                 all(p.isdigit() for p in parts) and
                 (len(parts[0]), len(parts[1]), len(parts[2])) == (4, 2, 2))
    if not parseable:
        return "QUARANTINE"
    if not tail.startswith("run-"):
        return "KEEP"                      # cheap precondition, not the key
    if sentinel is None:
        # v1.5.12 SECOND PASS. Making the sentinel the sole admission proof
        # orphaned every entry v1.5.9-v1.5.11 stage 1 produced: prefixed, so
        # not reachable by the prefix-less adoption clause, and sentinel-less,
        # so not purgeable either -- the "removed never" case adoption exists
        # to close, recreated for a new shape, and ACTIVE (3 of 3 live
        # _trash/ occupants, measured 2026-08-20).
        #
        # RESTAMP = rename the prefix to today AND write the sentinel. Both
        # halves: dating admission from the STALE prefix would hand it a
        # zero-length window (the original Critical, through the adoption
        # door), and writing the sentinel without renaming would leave the
        # two dates permanently disagreeing, which the check below quarantines
        # forever -- three keep-forever entries becoming three
        # quarantine-forever ones, with no window at all.
        # v1.5.14, the user's ruling 1C of 2026-08-20. RESTAMP is
        # RETIRED: admitting an entry on the strength of its
        # `trashed-<date>--run-*` name is a NAME-SHAPE test, which is
        # the thing SS6 rejects two clauses earlier ("a name is not
        # provenance, and a user can write one"). v1.5.13 narrowed it
        # to COMPLETED and left the contradiction, so it went to the
        # user as a named open defect and came back as a removal.
        #
        # Costless on the live corpus and NOT retroactive: all 3 real
        # occupants were adopted by run-20260820-033532-6b44 hours
        # before the ruling and now carry sentinels, so they are in the
        # branch below and still expire 2026-08-27. Stage 1 has written
        # a sentinel on arrival since v1.5.12, so this shape can no
        # longer be produced -- only hand-written.
        #
        # The cost, stated rather than buried: such an entry arriving
        # later is now removed NEVER by any automatic pass, which is
        # the failure adoption was invented to close, re-accepted in
        # the over-retention direction with the manual Backstop as the
        # only route.
        return "KEEP"                      # every status, since v1.5.14
    if not sentinel.get("parseable", True):
        return "QUARANTINE"
    if sentinel["admitted_age_days"] != name_date_age_days:
        return "QUARANTINE"                # the two dates disagree
    return ("PURGE" if sentinel["admitted_age_days"] > sentinel["window_days"]
            else "KEEP")


# (label, args, expected, why this fixture is a DIVERGENCE case)
RUN_CASES = [
    ("pre-boundary COMPLETED, 60d, rank 30",
     ("run-20260601-010101-aaaa", "COMPLETED", 60, 30), "MOVE",
     "the AG1 case: 'never pruned whatever its status' would have KEPT it"),
    ("undated COMPLETED, 60d, rank 30",
     ("run-legacy-x", "COMPLETED", 60, 30), "MOVE",
     "'no parseable date -> never pruned' unqualified would have KEPT it"),
    ("pre-boundary PAUSED, 200d, rank 30",
     ("run-20260101-010101-bbbb", "PAUSED", 200, 30), "KEEP",
     "grandfathered; v1.5.10 would have MOVEd it -- the whole point of v1.5.11"),
    ("boundary-day PAUSED (08-19), 200d, rank 30",
     ("run-20260819-000642-200c", "PAUSED", 200, 30), "KEEP",
     "the real directory that made the boundary STRICT rather than inclusive"),
    ("post-boundary PAUSED, 200d, rank 30",
     ("run-20260820-010101-cccc", "PAUSED", 200, 30), "MOVE",
     "the tier does reach forward; a KEEP here would make it inert"),
    ("post-boundary PAUSED, 100d, rank 30",
     ("run-20260820-010101-dddd", "PAUSED", 100, 30), "KEEP",
     "inside the 180-day floor"),
    ("undated PAUSED, 900d, rank 30",
     ("run-legacy-y", "PAUSED", 900, 30), "KEEP",
     "never date-guessed"),
    ("post-boundary IN_PROGRESS, 200d, rank 30",
     ("run-20260820-010101-eeee", "IN_PROGRESS", 200, 30), "MOVE",
     "IN_PROGRESS shares PAUSED's floor -- no third tier"),
    ("pre-boundary COMPLETED, 60d, rank 5",
     ("run-20260601-010101-ffff", "COMPLETED", 60, 5), "KEEP",
     "recent-20 floor beats the age floor"),
    ("no marker at all, 900d, rank 30",
     ("run-20260101-010101-gggg", "NONE", 900, 30), "KEEP",
     "an unclassifiable run is never deleted"),
]
# (label, name, status, log_age, dir_age, rank, v1513, retired, why)
# Each row MUST be a case where the two clocks give different verdicts; the
# control below fails the run if any row's two readings agree, because such a
# row demonstrates nothing about the change it is here to pin.
DIVERGENCE_CASES = [
    ("COMPLETED, finished 20d ago, dir last touched 40d ago",
     "run-20260601-010101-jjjj", "COMPLETED", 20, 40, 30, "KEEP", "MOVE",
     "the RECOVERED case, and the common one: 32 of 37 COMPLETED dirs on the "
     "live corpus are log-newer-than-dir (2026-08-20). The retired clock "
     "deletes this run 20 days into a 30-day window"),
    ("COMPLETED, finished 40d ago, dir touched 20d ago",
     "run-20260601-010101-kkkk", "COMPLETED", 40, 20, 30, "MOVE", "KEEP",
     "the COST direction. Measured 0 of 80 on 2026-08-20, but that zero is a "
     "dated reading of a live corpus, so the predicate is pinned both ways "
     "rather than only where the corpus happens to sit"),
    ("post-boundary PAUSED, log 190d, dir 170d",
     "run-20260820-010101-llll", "PAUSED", 190, 170, 30, "MOVE", "KEEP",
     "BOTH age floors moved, not only the 30-day one -- the Rule bullet's own "
     "sentence says they read the same clock, so a fix to one is a fix to both"),
    ("post-boundary PAUSED, log 170d, dir 190d",
     "run-20260820-010101-mmmm", "PAUSED", 170, 190, 30, "KEEP", "MOVE",
     "converse of the row above, for the 180-day tier"),
]

TIE_CASES = [
    ("COMPLETED, 60d, rank 21 but TIED with the 20th",
     ("run-20260601-010101-hhhh", "COMPLETED", 60, 21, True), "KEEP",
     "AG4: ties at the cutoff are protected, so no tie-break rule is needed"),
    ("COMPLETED, 60d, rank 21 NOT tied",
     ("run-20260601-010101-iiii", "COMPLETED", 60, 21, False), "MOVE",
     "over-firing control: the tie rule must not protect rank 21 in general"),
]
def SENT(age, window=TRASH_GRACE, parseable=True):
    return {"admitted_age_days": age, "window_days": window,
            "parseable": parseable}


TRASH_CASES = [
    ("stage-1 entry + sentinel, 30d", ("trashed-2026-01-01--run-20250101-1-a",
                                       "COMPLETED", 30, SENT(30)), "PURGE",
     "the population the pass itself admitted, proven by its own sentinel"),
    ("stage-1 entry + sentinel, 3d", ("trashed-2026-08-18--run-20250101-1-b",
                                      "COMPLETED", 3, SENT(3)), "KEEP",
     "inside the 7-day recovery window the sentinel records"),
    ("lawful post-boundary PAUSED + sentinel, 30d",
     ("trashed-2026-01-01--run-20260820-010101-cccc", "PAUSED", 30, SENT(30)),
     "PURGE",
     "why a STATUS test was rejected: it would strand this lawfully-moved "
     "run in _trash/ forever. Provenance reaches it; status would not"),
    # --- the hazard the v1.5.11 fixture could not reach (Opus gate, Major) ---
    ("[hazard] hand-moved PAUSED run, REAL name shape",
     ("trashed-2026-01-01--run-20260501-101010-abcd", "PAUSED", 30, None),
     "KEEP",
     "THE case. v1.5.11's fixture used 'paused-thing', a name no run can "
     "carry, so it returned KEEP for the wrong reason and the instrument was "
     "green over a Critical. Against the v1.5.11 predicate this name returns "
     "PURGE"),
    ("[hazard] hand-moved IN_PROGRESS run, REAL name shape",
     ("trashed-2026-01-01--run-20260501-101010-bcde", "IN_PROGRESS", 30, None),
     "KEEP", "symmetric case; the v1.5.11 predicate purged this too"),
    ("[hazard] hand-prefixed with an ALREADY-EXPIRED date",
     ("trashed-2020-01-01--run-20260501-101010-cdef", "PAUSED", 2400, None),
     "KEEP",
     "zero-window case: a human can write a prefix already past the grace, so "
     "the name-shape test destroyed it on the FIRST pass that saw it"),
    ("sentinel present but DISAGREES with the name date",
     ("trashed-2026-01-01--run-20250101-1-c", "COMPLETED", 30, SENT(3)),
     "QUARANTINE",
     "one of the two was not written by this pass; neither is then "
     "trustworthy enough to delete on"),
    ("sentinel present but unparseable",
     ("trashed-2026-01-01--run-20250101-1-d", "COMPLETED", 30,
      SENT(30, parseable=False)), "QUARANTINE", "never guessed"),
    # --- adoption shape 2: prefixed but sentinel-less (v1.5.12 2nd pass) ---
    # These three are the REAL occupants of C:/tmp/auto-run-logs/_trash as
    # measured 2026-08-20 -- prefix present, sentinel absent, COMPLETED. Under
    # the first pass all three were orphaned: adopted by nothing, purged by
    # nothing, so the bullet's claimed bound was vacuous over 3 of 3.
    # v1.5.14 (ruling 1C): these three move RESTAMP -> KEEP. They are
    # the SUNSET fixtures -- the only rows whose expectation the ruling
    # changes -- and the [sunset] marker is what selects them for the
    # v1.5.13 replay control below. Selected by MARKER, never by a
    # descriptive phrase: the HAZARDS roster grew from 3 to 6 unnoticed
    # once "no sentinel" started matching rows added later.
    #
    # Historical note kept deliberately: on disk these three no longer
    # have this shape at all. run-20260820-033532-6b44 adopted all
    # three hours before the ruling, so each now carries a sentinel and
    # expires 2026-08-27. The rows model the shape, not today's disk.
    ("[sunset] LIVE orphan #1 (prefixed, no sentinel, COMPLETED)",
     ("trashed-2026-08-13--run-20260712-025751-0978", "COMPLETED", 7, None),
     "KEEP", "adoption on a name a user can write is retired; this "
     "entry is now class (c), Backstop-only"),
    ("[sunset] LIVE orphan #2 (prefixed, no sentinel, COMPLETED)",
     ("trashed-2026-08-19--run-20260609-212309-6452", "COMPLETED", 1, None),
     "KEEP", "same shape; age was irrelevant to adoption and is "
     "irrelevant to the sunset"),
    ("[sunset] LIVE orphan #3 (prefixed, no sentinel, COMPLETED)",
     ("trashed-2026-08-19--run-20260701-025644-f9f0", "COMPLETED", 1, None),
     "KEEP", "same shape"),
    # These two were the STATUS-scope fixtures. Since v1.5.14 the whole
    # branch returns KEEP, so they no longer discriminate anything --
    # said plainly rather than left to look like coverage. They are
    # kept as regression rows (a future re-introduction of adoption
    # must not reach these statuses) and the discrimination now lives
    # entirely in the three [sunset] rows above, whose expectation the
    # ruling actually moved.
    ("prefixed orphan but PAUSED -> still untouched",
     ("trashed-2026-01-01--run-20260501-101010-eeee", "PAUSED", 30, None),
     "KEEP", "inert since v1.5.14 -- KEEP under both the scoped and "
     "the retired-adoption readings; retained as a regression row"),
    ("prefixed orphan but IN_PROGRESS -> still untouched",
     ("trashed-2026-01-01--run-20260501-101010-ffff", "IN_PROGRESS", 30, None),
     "KEEP", "symmetric, and inert for the same reason"),
    ("post-RESTAMP state: today's prefix + fresh sentinel",
     ("trashed-2026-08-20--run-20260712-025751-0978", "COMPLETED", 0, SENT(0)),
     "KEEP", "re-stamping makes the two dates agree BY CONSTRUCTION, so the "
     "entry starts a genuine window instead of quarantining forever"),
    ("counterfactual: sentinel written WITHOUT re-stamping",
     ("trashed-2026-08-13--run-20260712-025751-0978", "COMPLETED", 7, SENT(0)),
     "QUARANTINE", "the half-fix the re-lock warned about -- dates disagree "
     "forever, so a keep-forever entry becomes a quarantine-forever one"),
    ("trashed-<date>--manual-notes, 30d", ("trashed-2026-01-01--manual-notes",
                                           "NONE", 30, None), "KEEP",
     "AG3: a well-formed prefix is a NAME, not proof the pass admitted it"),
    ("trashed-<date>--paused-thing (non-run foreign occupant)",
     ("trashed-2026-01-01--paused-thing", "PAUSED", 30, None), "KEEP",
     "kept as the foreign-occupant branch it actually tests -- it was never "
     "the hand-moved-run case the v1.5.11 label claimed"),
    ("trashed-notadate--run-x, 30d", ("trashed-notadate--run-x", "COMPLETED",
                                      30, SENT(30)),
     "QUARANTINE", "never date-guessed -- and a sentinel does not rescue it"),
    ("prefix-less run-*, COMPLETED", ("run-20250101-010101-jjjj", "COMPLETED",
                                      0, None),
     "ADOPT", "legacy adoption, scoped to COMPLETED run-* only"),
    ("prefix-less run-*, PAUSED", ("run-20250101-010101-kkkk", "PAUSED", 0,
                                   None),
     "KEEP", "adoption must NOT reach a hand-moved PAUSED run"),
    ("prefix-less foreign dir", ("someones-backup", "NONE", 0, None), "KEEP",
     "untouched forever"),
]


# --- POSITIVE CONTROL, and without it the three new fixtures prove nothing ---
# A fixture both readings classify the same way tests nothing. That is exactly
# how the v1.5.11 fixture failed: it used a name no run can carry, so the
# name-shape reading and the provenance reading agreed on KEEP and the
# instrument was green over a Critical. So replay the RETIRED v1.5.11
# predicate and require it to DISAGREE on each hazard fixture.
def _v1511_classify_trash(name, last_marker, name_date_age_days, sentinel=None):
    """The retired name-shape form, reproduced to be shown wrong."""
    if not name.startswith("trashed-"):
        if name.startswith("run-") and last_marker == "COMPLETED":
            return "ADOPT"
        return "KEEP"
    rest = name[len("trashed-"):]
    date, sep, tail = rest.partition("--")
    parts = date.split("-")
    if not (sep == "--" and len(parts) == 3 and all(p.isdigit() for p in parts)
            and (len(parts[0]), len(parts[1]), len(parts[2])) == (4, 2, 2)):
        return "QUARANTINE"
    if not tail.startswith("run-"):
        return "KEEP"
    return "PURGE" if name_date_age_days > TRASH_GRACE else "KEEP"


# --- SECOND POSITIVE CONTROL (v1.5.14): the sunset must be DEMONSTRABLE -----
# After ruling 1C every fixture in the `sentinel is None` branch expects KEEP,
# so the rows above would pass against a predicate that never adopted anything
# at all -- including against the pre-adoption v1.5.11 form. A fixture both
# readings classify alike tests nothing; that is the same trap the v1.5.11
# control was written for, one ruling later. So replay the RETIRED v1.5.13
# reading and require it to DISAGREE on every [sunset] row.
def _v1513_classify_trash(name, last_marker, name_date_age_days,
                          sentinel=None):
    """The retired v1.5.13 form: shape-2 adoption, scoped to COMPLETED."""
    if not name.startswith("trashed-"):
        if name.startswith("run-") and last_marker == "COMPLETED":
            return "ADOPT"
        return "KEEP"
    rest = name[len("trashed-"):]
    date, sep, tail = rest.partition("--")
    parts = date.split("-")
    if not (sep == "--" and len(parts) == 3 and all(p.isdigit() for p in parts)
            and (len(parts[0]), len(parts[1]), len(parts[2])) == (4, 2, 2)):
        return "QUARANTINE"
    if not tail.startswith("run-"):
        return "KEEP"
    if sentinel is None:
        return "RESTAMP" if last_marker == "COMPLETED" else "KEEP"
    if not sentinel.get("parseable", True):
        return "QUARANTINE"
    if sentinel["admitted_age_days"] != name_date_age_days:
        return "QUARANTINE"
    return ("PURGE" if sentinel["admitted_age_days"] > sentinel["window_days"]
            else "KEEP")
# ---------------------------------------------------------------------------
# End of the verbatim block.
# ---------------------------------------------------------------------------


def classify_run_why(name, status, log_age_days, recent_rank,
                     tied_at_cutoff=False):
    """classify_run's verdict plus the branch that produced it.

    A sibling, not an edit: classify_run stays verbatim, and the selftest
    requires this function's verdict to equal classify_run's on every fixture
    row and on a grid, so the two cannot drift apart unnoticed.
    """
    if status not in ("COMPLETED", "PAUSED", "IN_PROGRESS"):
        return "KEEP", "no-marker"
    if recent_rank <= RECENT_N:
        return "KEEP", "recent-20"
    if tied_at_cutoff:
        return "KEEP", "tied-at-20"
    if status == "COMPLETED":
        if log_age_days > AGE_COMPLETED:
            return "MOVE", "completed-past-30"
        return "KEEP", "within-30"
    stamp = name[4:12] if name.startswith("run-") else ""
    if not (len(stamp) == 8 and stamp.isdigit()):
        return "KEEP", "undated"
    if stamp < BOUNDARY:
        return "KEEP", "grandfathered"
    if log_age_days > AGE_PAUSED:
        return "MOVE", "past-180"
    return "KEEP", "within-180"


POLICY = """\
# auto-run audit logs

Written by `python ~/.claude/scripts/autorun_prune.py --write-readme`; the
retention rule lives in that script and nowhere else. Do not edit by hand.

Each `/auto-run` writes `run-YYYYMMDD-HHMMSS-<rand>/decision-log.md` here.
Its last column-0 line starting `IN_PROGRESS:`, `PAUSED:` or `COMPLETED:` is
the run's status.

Retention (applied by the script each time `/auto-run` starts or returns to
a run):
- `COMPLETED:` runs are moved to `_trash/` once their `decision-log.md` is
  more than 30 days old.
- `PAUSED:` / `IN_PROGRESS:` runs stamped 2026-08-20 or later are moved once
  their `decision-log.md` is more than 180 days old. Those stamped earlier,
  or with no date in the name, are never moved automatically.
- The 20 newest `run-*` directories by directory mtime are never moved (ties
  at the twentieth are all kept). A run with no status marker is never moved.
- Moved runs get a `.trashed-by-auto-run` sentinel and a `trashed-<date>--`
  prefix, and are deleted only after the window that sentinel records
  (7 days). Anything in `_trash/` without a valid sentinel is never deleted.

Please do not delete recent, `PAUSED:` or `IN_PROGRESS:` runs by hand. This
is advisory, not enforced. Long-term keepers belong somewhere else: C:/tmp
itself may be cleared by other tools.

Data protection: logs must never contain credentials, raw data values or
`.env` content. C:/tmp is readable by every local account.
"""


# ---------------------------------------------------------------------------
# Filesystem layer. Discipline copied from scripts/sync_repo_trash.py rather
# than imported, so an edit there cannot change what this script deletes.
# ---------------------------------------------------------------------------
def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def is_reparse_point(p):
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def is_link(p):
    if p.is_symlink():
        return True
    is_junction = getattr(p, "is_junction", None)
    return is_junction() if is_junction is not None else is_reparse_point(p)


def read_lines(p):
    """Lines of p, or None when p is missing, unreadable or a link."""
    if is_link(p):
        return None
    try:
        return io.open(p, encoding="utf-8", errors="replace").read().split("\n")
    except OSError:
        return None


def last_marker(run_dir):
    """Last column-0 status marker of run_dir's log, or NONE."""
    if is_link(run_dir):
        return "NONE"
    lines = read_lines(run_dir / LOG)
    if not lines:
        return "NONE"
    found = [MARKER_RE.match(ln).group(1) for ln in lines if MARKER_RE.match(ln)]
    return found[-1] if found else "NONE"


def session_of(run_dir):
    """The last column-0 "- session:" or "session:" field in run_dir's log
    (the current owner)."""
    if is_link(run_dir):
        return "unknown"
    got = "unknown"
    for ln in read_lines(run_dir / LOG) or []:
        m = SESSION_RE.match(ln)
        if m:
            got = m.group(1).strip("`")
    return got


def root_problem(root):
    """Why root may not be used, or None. Lexical drive test first, so a
    non-C root is refused before anything on it is touched."""
    a = pathlib.Path(os.path.abspath(root))
    if os.path.splitdrive(str(a))[0].upper() != "C:":
        return "not on drive C"
    for p in [a] + list(a.parents):
        if os.path.lexists(p) and is_link(p):
            return "is or sits under a link (%s)" % p
    if a.exists() and not a.is_dir():
        return "not a directory"
    return None


def same_dir(a, b):
    """True when a and b name the same directory, whatever the spelling (an
    8.3 short name, a different case, a \\\\?\\ prefix). Also True, failing
    closed, when either is not a safe root (root_problem): comparing them
    would follow its link."""
    if root_problem(a) or root_problem(b):
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return (os.path.normcase(os.path.realpath(a))
                == os.path.normcase(os.path.realpath(b)))


def mdate(p):
    return datetime.date.fromtimestamp(os.stat(p).st_mtime)


def read_sentinel(d):
    """None if absent; else the dict classify_trash expects (admitted_age_days
    filled in by the caller)."""
    s = d / SENTINEL
    if not os.path.lexists(s):
        return None
    if is_link(s):
        return {"parseable": False}
    try:
        text = s.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return {"parseable": False}
    got = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            got[k.strip()] = v.strip()
    adm = parse_date(got.get("admitted", ""))
    win = got.get("window_days", "")
    if adm is None or not re.fullmatch(r"[0-9]+", win):
        return {"parseable": False}
    return {"parseable": True, "admitted": adm, "window_days": int(win)}


def name_date(name):
    m = re.match(r"^trashed-(\d{4}-\d{2}-\d{2})--", name)
    return parse_date(m.group(1)) if m else None


REAL = {
    "classify_run": classify_run,
    "classify_trash": classify_trash,
    "last_marker": last_marker,
    "read_sentinel": read_sentinel,
    "rank_population": None,       # filled below
    "honour_current": True,
    "rollback_sentinel": True,
    "restore_mtime": True,
    "collision_suffix": True,
    "rename": None,                # os.rename, looked up at call time
    "purge": None,                 # purge(), looked up at call time
}


def rank_population(root):
    """Every run-* directory (marker or not), newest DIRECTORY mtime first."""
    pop = []
    for d in root.iterdir():
        if d.name.startswith("run-") and (is_link(d) or d.is_dir()):
            pop.append((os.lstat(d).st_mtime_ns, d))
    pop.sort(key=lambda t: t[0], reverse=True)
    return pop


REAL["rank_population"] = rank_population


def write_sentinel(d, today, source):
    (d / SENTINEL).write_text("admitted: %s\nwindow_days: %d\nsource: %s\n"
                              % (today.isoformat(), TRASH_GRACE, source),
                              encoding="utf-8")


def admit(src, trash, today, impl, errors):
    """Write the sentinel into src, then rename it into trash under its
    trashed- name. Returns the new name or None. Never raises."""
    base = "trashed-%s--%s" % (today.isoformat(), src.name)
    dest, n = trash / base, 1
    if impl["collision_suffix"]:
        while os.path.lexists(dest):
            n += 1
            dest = trash / ("%s-%d" % (base, n))
    sent = src / SENTINEL
    if os.path.lexists(sent):
        errors.append("%s: already holds %s, not moved" % (src.name, SENTINEL))
        return None
    # the sentinel was absent above, so whatever is there after a failure
    # (including a partial write) is this call's own and is rolled back;
    # the directory mtime is restored too, since it ranks the newest 20
    try:
        before = os.stat(src)
    except OSError as exc:
        errors.append("%s: %s" % (src.name, exc))
        return None
    try:
        write_sentinel(src, today, src.name)
        (impl["rename"] or os.rename)(src, dest)
    except OSError as exc:
        msg = "%s: %s" % (src.name, exc)
        if impl["rollback_sentinel"]:
            try:
                if os.path.lexists(sent):
                    sent.unlink()
            except OSError as undo:
                msg += "; sentinel left behind (%s)" % undo
        if impl["restore_mtime"]:
            try:
                os.utime(src, ns=(before.st_atime_ns, before.st_mtime_ns))
            except OSError as undo:
                msg += "; directory mtime not restored (%s)" % undo
        errors.append(msg)
        return None
    return dest.name


def purge(e, errors):
    """Children first, sentinel last, then the directory itself. The sentinel
    is read BEFORE anything is removed: no sentinel, nothing is touched."""
    try:
        text = (e / SENTINEL).read_text(encoding="utf-8")
        for child in e.iterdir():
            if child.name == SENTINEL:
                continue
            if child.is_symlink():
                child.unlink()
            elif is_link(child):
                os.rmdir(child)
            elif child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        (e / SENTINEL).unlink()
        try:
            e.rmdir()
        except OSError:
            (e / SENTINEL).write_text(text, encoding="utf-8")
            raise
        return True
    except OSError as exc:
        errors.append("%s: %s" % (e.name, exc))
        return False


def prune(root, today, current=None, dry_run=False, impl=None, out=None):
    """One retention pass. Returns (moved, adopted, purged, quarantined,
    errors, verdicts). Never raises."""
    impl = impl or REAL
    moved, adopted, purged, quarantined, errors, verdicts = [], [], [], [], [], []
    try:
        trash = root / "_trash"
        trash_bad = os.path.lexists(trash) and (is_link(trash) or not trash.is_dir())
        if trash_bad:
            errors.append("_trash is a link or not a directory; holding area not processed")
        pop = impl["rank_population"](root)
        cutoff = pop[RECENT_N - 1][0] if len(pop) >= RECENT_N else None
        for rank, (ns, d) in enumerate(pop, 1):
            try:
                if is_link(d):                # never read through a link
                    verdicts.append((d.name, "KEEP", "link", "", "", rank))
                    continue
                status = impl["last_marker"](d)
                log = d / LOG
                age = (today - mdate(log)).days if log.exists() and not is_link(log) else 0
                tied = cutoff is not None and rank > RECENT_N and ns == cutoff
                v = impl["classify_run"](d.name, status, age, rank, tied)
                why = classify_run_why(d.name, status, age, rank, tied)[1]
                if impl["honour_current"] and current and d.name == current:
                    v, why = "KEEP", "current"
                verdicts.append((d.name, v, why, status, age, rank))
                if v == "MOVE" and not dry_run:
                    if trash_bad:
                        continue
                    trash.mkdir(exist_ok=True)
                    got = admit(d, trash, today, impl, errors)
                    if got:
                        moved.append(d.name)
                elif v == "MOVE":
                    moved.append(d.name)
            except Exception as exc:          # one entry never fails the pass
                errors.append("%s: %s" % (d.name, exc))
        if not trash_bad and trash.is_dir():
            for e in sorted(trash.iterdir()):
                try:
                    if is_link(e) or not e.is_dir():
                        if e.name.startswith("trashed-"):
                            quarantined.append(e.name)
                            verdicts.append((e.name, "QUARANTINE", "not-a-dir", "", "", ""))
                        continue
                    marker = impl["last_marker"](e)
                    nd = name_date(e.name)
                    nd_age = (today - nd).days if nd else 0
                    sent = impl["read_sentinel"](e)
                    if sent is not None and sent.get("parseable"):
                        sent = dict(sent, admitted_age_days=(today - sent["admitted"]).days)
                    elif sent is not None:
                        sent = dict(sent, admitted_age_days=0)
                    v = impl["classify_trash"](e.name, marker, nd_age, sent)
                    verdicts.append((e.name, v, "trash", marker, nd_age, ""))
                    if v == "QUARANTINE":
                        quarantined.append(e.name)
                    elif v == "ADOPT":
                        if dry_run:
                            adopted.append(e.name)
                        elif admit(e, trash, today, impl, errors):
                            adopted.append(e.name)
                    elif v == "PURGE":
                        if dry_run or (impl["purge"] or purge)(e, errors):
                            purged.append(e.name)
                except Exception as exc:
                    errors.append("%s: %s" % (e.name, exc))
    except Exception as exc:
        errors.append("pass: %s" % exc)
    return moved, adopted, purged, quarantined, errors, verdicts


def cleanup_line(moved, adopted, purged, quarantined, errors):
    parts = []
    for label, xs in (("moved", moved), ("adopted", adopted),
                      ("purged", purged), ("quarantined", quarantined)):
        if xs:
            parts.append("%s: %s" % (label, ", ".join(xs)))
    line = "cleanup: moved %d, adopted %d, purged %d, quarantined %d (%s)" % (
        len(moved), len(adopted), len(purged), len(quarantined), "; ".join(parts))
    if errors:
        line += " errors: " + "; ".join(errors)
    return line


def inventory(root, now=None):
    now = time.time() if now is None else now
    pop = rank_population(root)
    out = ["runs: %d" % len(pop)]
    if pop:
        out.append("newest: %s last-marker: %s" % (pop[0][1].name, last_marker(pop[0][1])))
    else:
        out.append("newest: none")
    for _, d in pop:
        if last_marker(d) == "IN_PROGRESS":
            log = d / LOG
            mins = int((now - os.stat(log).st_mtime) // 60) if log.exists() else -1
            out.append("in-progress: %s session=%s log-age-min=%d"
                       % (d.name, session_of(d), mins))
    return out


def new_run(root, session, when=None, rollback=True):
    when = when or datetime.datetime.now()
    for _ in range(5):
        name = "run-%s-%s" % (when.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(2))
        d = root / name
        try:
            d.mkdir()
        except FileExistsError:
            continue
        try:
            (d / LOG).write_text(
                "# /auto-run decision log — %s\n\nIN_PROGRESS:\n- session: %s\n- start: %s\n"
                % (name, session, when.strftime("%Y-%m-%d %H:%M:%S")), encoding="utf-8")
        except OSError:
            # the directory and any partial log are this call's own: remove
            # them so no marker-less run is left behind, then re-raise
            if rollback:
                try:
                    if os.path.lexists(d / LOG):
                        (d / LOG).unlink()
                    d.rmdir()
                except OSError:
                    pass
            raise
        return d
    raise OSError("could not find a free run name")


def write_readme(root, today):
    p = root / "README.md"
    if p.exists():
        if p.read_text(encoding="utf-8", errors="replace") == POLICY:
            return "README unchanged"
        base = "README.md.prev-%s" % today.strftime("%Y%m%d")
        dest, n = root / base, 1
        while os.path.lexists(dest):
            n += 1
            dest = root / ("%s-%d" % (base, n))
        os.rename(p, dest)
        p.write_text(POLICY, encoding="utf-8")
        return "README written; previous kept as %s" % dest.name
    p.write_text(POLICY, encoding="utf-8")
    return "README written"


# ---------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------
def selftest():
    fails = []

    def check(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    print("=== predicate fixtures (moved verbatim) ===")
    for label, args, want, why in RUN_CASES + TIE_CASES:
        check("run: " + label, classify_run(*args) == want)
    for (label, name, status, log_age, dir_age, rank,
         want_new, want_old, why) in DIVERGENCE_CASES:
        new = classify_run(name, status, log_age, rank)
        old = classify_run_retired(name, status, dir_age, rank)
        check("clock split: " + label, new == want_new and old == want_old
              and new != old)
    for label, args, want, why in TRASH_CASES:
        check("trash: " + label, classify_trash(*args) == want)
    hz = [c for c in TRASH_CASES if c[0].startswith("[hazard]")]
    check("hazard roster is 3", len(hz) == 3)
    for label, args, want, why in hz:
        check("v1.5.11 control disagrees: " + label,
              _v1511_classify_trash(*args) == "PURGE" and classify_trash(*args) == "KEEP")
    ss = [c for c in TRASH_CASES if c[0].startswith("[sunset]")]
    check("sunset roster is 3", len(ss) == 3)
    for label, args, want, why in ss:
        check("v1.5.13 control disagrees: " + label,
              _v1513_classify_trash(*args) == "RESTAMP" and classify_trash(*args) == "KEEP")

    print("=== classify_run_why agrees with classify_run ===")
    rows = [a for _, a, _, _ in RUN_CASES + TIE_CASES]
    rows += [(n, s, la, r) for _, n, s, la, _, r, _, _, _ in DIVERGENCE_CASES]
    grid = 0
    for nm in ("run-20260601-010101-a", "run-20260819-1-b", "run-20260820-1-c",
               "run-20261231-1-d", "run-legacy", "other"):
        for st in ("COMPLETED", "PAUSED", "IN_PROGRESS", "NONE"):
            for age in (0, 30, 31, 180, 181, 900):
                for rk in (1, 20, 21, 50):
                    for tie in (False, True):
                        rows.append((nm, st, age, rk, tie))
                        grid += 1
    bad = [r for r in rows if classify_run(*r) != classify_run_why(*r)[0]]
    check("why == verdict on %d rows (%d grid)" % (len(rows), grid), not bad)

    print("=== filesystem legs, each with a mutant that must fail it ===")
    td = tempfile.mkdtemp(prefix="autorun-prune-selftest-", dir="C:/tmp")
    print("selftest scratch: %s" % td)
    base = pathlib.Path(td)
    today = datetime.date(2026, 10, 15)
    leg_n = [0]

    def ts(days_ago, sec=0):
        d = today - datetime.timedelta(days=days_ago)
        return datetime.datetime(d.year, d.month, d.day, 12, 0, sec).timestamp()

    def mk_run(root, name, marker_lines, log_days, dir_days, dir_sec=0):
        d = root / name
        d.mkdir(parents=True)
        if marker_lines is not None:
            (d / LOG).write_text("# log\n\n" + "\n".join(marker_lines) + "\n",
                                 encoding="utf-8")
            t = ts(log_days)
            os.utime(d / LOG, (t, t))
        t = ts(dir_days, dir_sec)
        os.utime(d, (t, t))
        return d

    def fillers(root, n, days=1):
        # n recent PAUSED runs, newer than anything a leg tests
        for i in range(n):
            mk_run(root, "run-20261014-0000%02d-f%03d" % (i, i),
                   ["PAUSED:"], days, days, dir_sec=i % 50)

    def mk_trash(root, name, sentinel_text=None, marker=None):
        d = root / "_trash" / name
        d.mkdir(parents=True)
        (d / "f.md").write_text("x", encoding="utf-8")
        if marker:
            (d / LOG).write_text(marker + "\n", encoding="utf-8")
        if sentinel_text is not None:
            (d / SENTINEL).write_text(sentinel_text, encoding="utf-8")
        return d

    def fresh():
        leg_n[0] += 1
        r = base / ("leg%02d" % leg_n[0])
        r.mkdir()
        return r

    def leg(name, setup, holds, mutant):
        """setup(root) -> state; holds(root, state, result) -> bool.
        The real impl must make `holds` true and the mutant must make it
        false; a leg no mutant can fail is not a leg."""
        r1 = fresh()
        st1 = setup(r1)
        res1 = prune(r1, today, current=st1.get("current") if isinstance(st1, dict) else None)
        ok_real = holds(r1, st1, res1)
        r2 = fresh()
        st2 = setup(r2)
        mimpl = dict(REAL)
        mimpl.update(mutant)
        res2 = prune(r2, today, current=st2.get("current") if isinstance(st2, dict) else None,
                     impl=mimpl)
        ok_mut = holds(r2, st2, res2)
        check("%s (real holds=%s, mutant holds=%s)" % (name, ok_real, ok_mut),
              ok_real and not ok_mut)

    # L1 stage 1 move + sentinel; mutant: classify that never moves
    def s1(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-aaaa", ["IN_PROGRESS:", "COMPLETED: done"], 40, 40)
        return {}

    def h1(r, st, res):
        dest = r / "_trash" / "trashed-2026-10-15--run-20260901-000000-aaaa"
        s = read_sentinel(dest) if dest.is_dir() else None
        return (res[0] == ["run-20260901-000000-aaaa"] and s is not None
                and s.get("admitted") == today and s.get("window_days") == 7)
    leg("stage 1 moves an eligible COMPLETED run with a sentinel", s1, h1,
        {"classify_run": lambda *a, **k: "KEEP"})

    # L2 window read from the sentinel, not the constant
    def s2(r):
        mk_trash(r, "trashed-2026-10-05--run-20250101-000000-bbbb",
                 "admitted: 2026-10-05\nwindow_days: 30\n")
        return {}

    def h2(r, st, res):
        return (r / "_trash" / "trashed-2026-10-05--run-20250101-000000-bbbb").exists()

    def win_from_constant(name, lm, nda, sentinel=None):
        if sentinel and sentinel.get("parseable"):
            sentinel = dict(sentinel, window_days=TRASH_GRACE)
        return classify_trash(name, lm, nda, sentinel)
    leg("a longer sentinel window is honoured (shortening the constant purges nothing)",
        s2, h2, {"classify_trash": win_from_constant})

    # L3 name / sentinel date disagreement -> quarantine, reported
    def s3(r):
        mk_trash(r, "trashed-2026-09-01--run-20250101-000000-cccc",
                 "admitted: 2026-09-02\nwindow_days: 7\n")
        return {}

    def h3(r, st, res):
        n = "trashed-2026-09-01--run-20250101-000000-cccc"
        return (r / "_trash" / n).exists() and res[3] == [n]

    def no_agreement(name, lm, nda, sentinel=None):
        if sentinel and sentinel.get("parseable"):
            sentinel = dict(sentinel, admitted_age_days=nda)
        return classify_trash(name, lm, nda, sentinel)
    leg("name/sentinel date mismatch is quarantined and named", s3, h3,
        {"classify_trash": no_agreement})

    # L4 corrupt sentinel -> quarantine
    def s4(r):
        mk_trash(r, "trashed-2026-09-01--run-20250101-000000-dddd", "garbage\n")
        return {}

    def h4(r, st, res):
        n = "trashed-2026-09-01--run-20250101-000000-dddd"
        return (r / "_trash" / n).exists() and res[3] == [n]

    def guess_sentinel(d):
        s = read_sentinel(d)
        if s is not None and not s.get("parseable"):
            nd = name_date(d.name)
            return {"parseable": True, "admitted": nd, "window_days": 7}
        return s
    leg("a corrupt sentinel is quarantined, never date-guessed", s4, h4,
        {"read_sentinel": guess_sentinel})

    # L5 hand-moved PAUSED run with a real prefix, no sentinel -> untouched.
    # purge() refuses a sentinel-less entry on its own, so the mutant has to
    # remove BOTH guards (the classifier and purge's sentinel read) to red.
    def purge_unguarded(e, errors):
        try:
            shutil.rmtree(e)
            return True
        except OSError as exc:
            errors.append("%s: %s" % (e.name, exc))
            return False

    def s5(r):
        mk_trash(r, "trashed-2026-01-01--run-20260501-101010-abcd", None, "PAUSED:")
        return {}

    def h5(r, st, res):
        d = r / "_trash" / "trashed-2026-01-01--run-20260501-101010-abcd"
        return ((d / "f.md").exists() and (d / LOG).exists()
                and not res[2] and not res[1])
    leg("a hand-prefixed PAUSED run is neither adopted nor purged", s5, h5,
        {"classify_trash": _v1511_classify_trash, "purge": purge_unguarded})

    def adopt_prefixed(name, lm, nda, sentinel=None):
        if name.startswith("trashed-") and sentinel is None:
            return "ADOPT"
        return classify_trash(name, lm, nda, sentinel)
    leg("a hand-prefixed PAUSED run is not adopted either", s5, h5,
        {"classify_trash": adopt_prefixed})

    # L6 ties at the 20th are all protected
    def s6(r):
        # 19 newer fillers, then three runs sharing the 20th directory mtime
        fillers(r, 19, days=1)
        for x in ("t1", "t2", "t3"):
            mk_run(r, "run-20260901-000000-%s" % x, ["COMPLETED:"], 60, 5)
        return {}

    def h6(r, st, res):
        return not res[0] and all((r / ("run-20260901-000000-%s" % x)).exists()
                                  for x in ("t1", "t2", "t3"))

    def no_ties(name, status, age, rank, tied=False):
        return classify_run(name, status, age, rank, False)
    leg("every run tied at the twentieth directory mtime is kept", s6, h6,
        {"classify_run": no_ties})

    # L7 COMPLETED then a later append: the log clock moves, selection changes
    def s7(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-eeee", ["COMPLETED:", "late note"], 20, 40)
        return {}

    def h7(r, st, res):
        return (r / "run-20260901-000000-eeee").exists() and not res[0]

    def retired_clock(name, status, age, rank, tied=False):
        # feed the DIRECTORY's age, the v1.5.12 reading
        d = CURRENT_ROOT[0] / name
        dage = (today - mdate(d)).days
        return classify_run_retired(name, status, dage, rank, tied)
    CURRENT_ROOT = [None]

    def s7w(r):
        CURRENT_ROOT[0] = r
        return s7(r)
    leg("age floors read decision-log.md mtime (append after COMPLETED keeps it)",
        s7w, h7, {"classify_run": retired_clock})

    # L8 heading-form markers are not markers
    def s8(r):
        fillers(r, 20)
        mk_run(r, "run-20260811-050910-052b", ["IN_PROGRESS:", "## COMPLETED: legacy"], 60, 60)
        return {}

    def h8(r, st, res):
        return (r / "run-20260811-050910-052b").exists() and not res[0]

    def semantic_marker(d):
        lines = read_lines(d / LOG) or []
        rx = re.compile(r"^\s*(?:#+\s*|\*\*)?(IN_PROGRESS|PAUSED|COMPLETED)\b")
        f = [rx.match(ln).group(1) for ln in lines if rx.match(ln)]
        return f[-1] if f else "NONE"
    leg("only a column-0 bare marker counts (a heading does not)", s8, h8,
        {"last_marker": semantic_marker})

    # L9 adoption: prefix-less COMPLETED adopted (not counted as moved)
    def s9(r):
        mk_trash(r, "run-20250101-000000-ffff", None, "COMPLETED:")
        return {}

    def h9(r, st, res):
        dest = r / "_trash" / "trashed-2026-10-15--run-20250101-000000-ffff"
        return dest.is_dir() and res[1] == ["run-20250101-000000-ffff"] and not res[0] \
            and read_sentinel(dest).get("admitted") == today
    leg("a prefix-less COMPLETED occupant is adopted with a sentinel",
        s9, h9, {"classify_trash": lambda *a, **k: "KEEP"})

    # L10 adoption scope: prefix-less PAUSED untouched
    def s10(r):
        mk_trash(r, "run-20250101-000000-gggg", None, "PAUSED:")
        return {}

    def h10(r, st, res):
        return (r / "_trash" / "run-20250101-000000-gggg").exists() and not res[1]

    def adopt_any(name, lm, nda, sentinel=None):
        if name.startswith("run-"):
            return "ADOPT"
        return classify_trash(name, lm, nda, sentinel)
    leg("a prefix-less PAUSED occupant is never adopted", s10, h10,
        {"classify_trash": adopt_any})

    # L11 the current run is never moved
    def s11(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-hhhh", ["COMPLETED:"], 60, 60)
        return {"current": "run-20260901-000000-hhhh"}

    def h11(r, st, res):
        return (r / "run-20260901-000000-hhhh").exists() and not res[0]
    leg("the current run is never moved", s11, h11, {"honour_current": False})

    # L12 a failed rename leaves the run intact and no sentinel; pass goes on
    def s12(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-iiii", ["COMPLETED:"], 60, 60)
        mk_trash(r, "trashed-2026-09-01--run-20250101-000000-jjjj",
                 "admitted: 2026-09-01\nwindow_days: 7\n")
        return {}

    def failing_rename(src, dst):
        raise OSError("simulated lock")

    def h12(r, st, res):
        d = r / "run-20260901-000000-iiii"
        return (d.exists() and not (d / SENTINEL).exists() and not res[0]
                and res[4] and res[2] == ["trashed-2026-09-01--run-20250101-000000-jjjj"])
    r12 = fresh()
    s12(r12)
    imp = dict(REAL, rename=failing_rename)
    res = prune(r12, today, impl=imp)
    real_ok = h12(r12, {}, res)
    r12m = fresh()
    s12(r12m)
    res_m = prune(r12m, today, impl=dict(imp, rollback_sentinel=False))
    check("failed move: run kept, sentinel rolled back, pass continues "
          "(real holds=%s, mutant holds=%s)" % (real_ok, h12(r12m, {}, res_m)),
          real_ok and not h12(r12m, {}, res_m))
    mt = []
    for rm in (True, False):
        rx = fresh()
        s12(rx)
        prune(rx, today, impl=dict(imp, restore_mtime=rm))
        mt.append(os.stat(rx / "run-20260901-000000-iiii").st_mtime == ts(60))
    check("failed move restores the run's directory mtime (real=%s, "
          "no-restore mutant=%s)" % (mt[0], mt[1]), mt[0] and not mt[1])

    # L13 collision appends -2
    def s13(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-kkkk", ["COMPLETED:"], 60, 60)
        mk_trash(r, "trashed-2026-10-15--run-20260901-000000-kkkk",
                 "admitted: 2026-10-15\nwindow_days: 7\n")
        return {}

    def h13(r, st, res):
        return ((r / "_trash" / "trashed-2026-10-15--run-20260901-000000-kkkk-2").is_dir()
                and (r / "_trash" / "trashed-2026-10-15--run-20260901-000000-kkkk" / "f.md").exists())
    leg("a name collision appends -2 and keeps the earlier entry", s13, h13,
        {"collision_suffix": False})

    # L14 marker-less runs count toward the recent-20 ranking
    def s14(r):
        fillers(r, 19)
        mk_run(r, "run-20261013-000000-none", None, 2, 2)
        mk_run(r, "run-20260901-000000-llll", ["COMPLETED:"], 60, 30)
        return {}

    def h14(r, st, res):
        return res[0] == ["run-20260901-000000-llll"]

    def marked_only(root):
        return [t for t in rank_population(root) if last_marker(t[1]) != "NONE"]
    leg("marker-less directories count toward the recent 20", s14, h14,
        {"rank_population": marked_only})

    # L15 grandfather gate
    def s15(r):
        fillers(r, 20)
        mk_run(r, "run-20260601-000000-mmmm", ["PAUSED:"], 300, 300)
        return {}

    def h15(r, st, res):
        return (r / "run-20260601-000000-mmmm").exists() and not res[0]

    def no_grandfather(name, status, age, rank, tied=False):
        if status in ("PAUSED", "IN_PROGRESS") and rank > RECENT_N and not tied:
            return "MOVE" if age > AGE_PAUSED else "KEEP"
        return classify_run(name, status, age, rank, tied)
    leg("a pre-boundary PAUSED run is never moved at any age", s15, h15,
        {"classify_run": no_grandfather})

    # L16 expired own entry is purged fully (and the 180-day tier reaches forward)
    def s16(r):
        fillers(r, 20)
        mk_run(r, "run-20260820-000000-nnnn", ["PAUSED:"], 200, 200)
        mk_trash(r, "trashed-2026-09-01--run-20250101-000000-oooo",
                 "admitted: 2026-09-01\nwindow_days: 7\n")
        return {}

    def h16(r, st, res):
        return (not (r / "_trash" / "trashed-2026-09-01--run-20250101-000000-oooo").exists()
                and res[0] == ["run-20260820-000000-nnnn"])
    leg("an expired admitted entry is purged; a post-boundary PAUSED run past 180 days moves",
        s16, h16, {"classify_trash": lambda *a, **k: "KEEP"})

    print("=== links are never read through ===")
    import _winapi
    reads = []
    real_read_lines = read_lines

    def spy_read_lines(p):
        reads.append(pathlib.Path(p))
        return real_read_lines(p)
    r = fresh()
    fillers(r, 20)
    tgt = mk_run(base / ("linktarget%02d" % leg_n[0]), "run-20260101-000000-tttt",
                 ["COMPLETED:"], 300, 300)
    _winapi.CreateJunction(str(tgt), str(r / "run-20260101-000000-tttt"))
    plain = mk_run(r, "run-20260102-000000-uuuu", ["IN_PROGRESS:"], 2, 400)
    globals()["read_lines"] = spy_read_lines
    try:
        res = prune(r, today, dry_run=True)
        inv = inventory(r, now=time.time())
    finally:
        globals()["read_lines"] = real_read_lines
    via_link = [p for p in reads if "run-20260101-000000-tttt" in str(p)]
    check("control: the spy sees the plain run's log being read",
          any("run-20260102-000000-uuuu" in str(p) for p in reads))
    check("a junctioned run is kept as 'link' and nothing under it is read",
          ("run-20260101-000000-tttt", "KEEP", "link") in [(v[0], v[1], v[2]) for v in res[5]]
          and not via_link)
    check("root under a junction is refused (rc 3)",
          main(["x", "--prune", "--root", str(r / "run-20260101-000000-tttt" / "sub")]) == 3)

    print("=== _trash checked on every pass; partial sentinel rolled back ===")
    r = fresh()
    (r / "_trash").write_text("not a dir", encoding="utf-8")
    res = prune(r, today)
    check("a file named _trash is reported on a pass with nothing to move",
          res[0] == [] and any("_trash is a link or not a directory" in e for e in res[4]))
    r = fresh()
    res = prune(r, today)
    check("control: no _trash, no error", res[4] == [])

    def partial_then_fail(d, today_, source):
        (d / SENTINEL).write_text("admit", encoding="utf-8")
        raise OSError("disk full (injected)")

    def s_partial(r):
        fillers(r, 20)
        mk_run(r, "run-20260901-000000-wwww", ["COMPLETED:"], 40, 40)
        return {}
    real_ws = write_sentinel
    globals()["write_sentinel"] = partial_then_fail
    try:
        r1 = fresh(); s_partial(r1); res1 = prune(r1, today)
        r2 = fresh(); s_partial(r2)
        m = dict(REAL); m["rollback_sentinel"] = False
        res2 = prune(r2, today, impl=m)
    finally:
        globals()["write_sentinel"] = real_ws
    gone1 = not os.path.lexists(r1 / "run-20260901-000000-wwww" / SENTINEL)
    gone2 = not os.path.lexists(r2 / "run-20260901-000000-wwww" / SENTINEL)
    check("partial sentinel write is rolled back (real=%s, no-rollback mutant=%s)" % (gone1, gone2),
          gone1 and not gone2)
    errs = []
    check("a later admission is not obstructed",
          admit(r1 / "run-20260901-000000-wwww", r1 / "_trash", today, REAL, errs) is not None
          and not errs)

    print("=== session owner is the last session line ===")
    r = fresh()
    d = mk_run(r, "run-20261014-000000-xxxx",
               ["IN_PROGRESS:", "- session: sess-A", "PAUSED: away",
                "IN_PROGRESS:", "- session: sess-B"], 0, 0)
    check("resumed run reports the resuming session", session_of(d) == "sess-B")

    print("=== threshold boundaries, independent expectations + mutants ===")
    BOUNDS = [
        (("run-20260901-000000-a", "COMPLETED", 30, 21), "KEEP"),
        (("run-20260901-000000-a", "COMPLETED", 31, 21), "MOVE"),
        (("run-20260901-000000-a", "COMPLETED", 999, 20), "KEEP"),
        (("run-20260820-000000-a", "PAUSED", 180, 21), "KEEP"),
        (("run-20260820-000000-a", "PAUSED", 181, 21), "MOVE"),
        (("run-20260820-000000-a", "IN_PROGRESS", 181, 21), "MOVE"),
        (("run-20260819-000000-a", "PAUSED", 999, 21), "KEEP"),
    ]
    TBOUNDS = [
        (("trashed-2026-10-08--run-x", "COMPLETED", 7, SENT(7)), "KEEP"),
        (("trashed-2026-10-07--run-x", "COMPLETED", 8, SENT(8)), "PURGE"),
        (("trashed-2026-10-05--run-x", "COMPLETED", 10, SENT(10, 10)), "KEEP"),
        (("trashed-2026-10-04--run-x", "COMPLETED", 11, SENT(11, 10)), "PURGE"),
    ]

    def table_ok(crun=None, ctrash=None):
        crun = crun or classify_run
        ctrash = ctrash or classify_trash
        return (all(crun(*a) == w for a, w in BOUNDS)
                and all(ctrash(*a) == w for a, w in TBOUNDS))
    check("boundary table holds", table_ok())
    g = globals()
    for const, val in (("AGE_COMPLETED", 31), ("AGE_COMPLETED", 29), ("AGE_PAUSED", 181),
                       ("AGE_PAUSED", 179), ("RECENT_N", 19), ("RECENT_N", 21),
                       ("BOUNDARY", "20260821"), ("BOUNDARY", "20260819")):
        keep = g[const]
        g[const] = val
        try:
            caught = not table_ok()
        finally:
            g[const] = keep
        check("mutant %s=%s fails the table" % (const, val), caught)
    check("mutant >= on run ages fails the table",
          not table_ok(crun=lambda n, s, a, r, t=False: classify_run(n, s, a + 1, r, t)))
    check("mutant >= on the trash window fails the table",
          not table_ok(ctrash=lambda n, m, a, s=None: classify_trash(
              n, m, a, dict(s, window_days=s["window_days"] - 1) if s else s)))

    print("=== dry run, inventory, new run, arguments ===")
    r = fresh()
    fillers(r, 20)
    mk_run(r, "run-20260901-000000-pppp", ["COMPLETED:"], 60, 60)
    res = prune(r, today, dry_run=True)
    check("dry run reports the move and moves nothing",
          res[0] == ["run-20260901-000000-pppp"] and (r / "run-20260901-000000-pppp").exists()
          and not (r / "_trash").exists())
    check("dry run carries a reason code per run",
          ("run-20260901-000000-pppp", "MOVE", "completed-past-30") in
          [(v[0], v[1], v[2]) for v in res[5]])
    nr = new_run(r, "sess-123")
    check("new run is the newest, carries the session and IN_PROGRESS",
          rank_population(r)[0][1] == nr and session_of(nr) == "sess-123"
          and last_marker(nr) == "IN_PROGRESS")
    real_wt = pathlib.Path.write_text

    def wt_fail(self, *a, **k):
        if self.name == LOG:
            real_wt(self, "partial", encoding="utf-8")
            raise OSError("disk full (injected)")
        return real_wt(self, *a, **k)
    left, raised = [], []
    for rb in (True, False):
        rn = fresh()
        pathlib.Path.write_text = wt_fail
        try:
            new_run(rn, "sess-x", rollback=rb)
            raised.append(False)
        except OSError:
            raised.append(True)
        finally:
            pathlib.Path.write_text = real_wt
        left.append([p.name for p in rn.iterdir()])
    check("failed log write leaves no run directory and still raises (real=%s, "
          "no-rollback mutant=%s, raised=%s)" % (left[0], left[1], raised),
          left[0] == [] and len(left[1]) == 1 and raised == [True, True])
    inv = inventory(r, now=time.time())
    check("inventory names the new run with session and age in minutes",
          any(ln.startswith("in-progress: %s session=sess-123 log-age-min=" % nr.name)
              for ln in inv) and inv[1].startswith("newest: %s" % nr.name))
    old = mk_run(r, "run-20260902-000000-qqqq", ["IN_PROGRESS:"], 3, 3)
    inv = inventory(r, now=time.time())
    check("inventory reports unknown for a log with no session field",
          any(ln.startswith("in-progress: run-20260902-000000-qqqq session=unknown")
              for ln in inv))
    sr = fresh()
    sd = mk_run(sr, "run-20261001-000000-ssss",
                ["IN_PROGRESS:", "session: v1-0", "- session: owner-1",
                 "  session: indented-2", "> - session: quoted-3"], 1, 1)
    loose = re.compile(r"^-?\s*session:\s*(\S+)")
    real_re = SESSION_RE
    got = [session_of(sd)]
    globals()["SESSION_RE"] = loose
    try:
        got.append(session_of(sd))
    finally:
        globals()["SESSION_RE"] = real_re
    check("session owner is read only from column-0 session lines (real=%s, "
          "unanchored mutant=%s)" % (got[0], got[1]),
          got[0] == "owner-1" and got[1] != "owner-1")
    bd = mk_run(sr, "run-20261001-000001-bare", ["IN_PROGRESS:", "session: v1-only"], 1, 1)
    globals()["SESSION_RE"] = re.compile(r"^- session:\s*(\S+)")
    try:
        dash_only = session_of(bd)
    finally:
        globals()["SESSION_RE"] = real_re
    check("a bare column-0 session: header is read (real=%s, dash-only mutant=%s)"
          % (session_of(bd), dash_only),
          session_of(bd) == "v1-only" and dash_only != "v1-only")
    alias = "run-20261001-000000-SSSS"
    check("--current alias of an existing run is rc 2 (alias resolves here=%s)"
          % (sr / alias).is_dir(),
          main(["x", "--prune", "--dry-run", "--root", str(sr),
                "--current", alias]) == 2
          and main(["x", "--prune", "--dry-run", "--root", str(sr),
                    "--current", "run-20261001-000000-ssss."]) == 2)
    check("--current naming no run directory is rc 2",
          main(["x", "--prune", "--dry-run", "--root", str(sr),
                "--current", "run-20991231-000000-none"]) == 2
          and main(["x", "--prune", "--dry-run", "--root", str(sr),
                    "--current", "../run-20261001-000000-ssss"]) == 2)
    check("--current naming an existing run is accepted",
          main(["x", "--prune", "--dry-run", "--root", str(sr),
                "--current", "run-20261001-000000-ssss"]) == 0)
    short = None
    try:
        if root_problem(LIVE_ROOT):
            raise OSError("live root is not a safe root")
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.kernel32.GetShortPathNameW(str(LIVE_ROOT), buf, 260):
            short = buf.value
    except (AttributeError, OSError):
        pass
    if short and os.path.normcase(short) != os.path.normcase(str(LIVE_ROOT)):
        lexical = (os.path.normcase(os.path.abspath(short))
                   == os.path.normcase(os.path.abspath(LIVE_ROOT)))
        check("short name of the live root is refused with --today "
              "(real=%s, lexical mutant would refuse=%s)"
              % (same_dir(short, LIVE_ROOT), lexical),
              same_dir(short, LIVE_ROOT) and not lexical
              and main(["x", "--prune", "--dry-run", "--today", "2000-01-01",
                        "--root", short]) == 2)
    else:
        print("SKIP short-name leg: no 8.3 name for %s on this volume" % LIVE_ROOT)
    check("same_dir tells a scratch root from the live one",
          not same_dir(sr, LIVE_ROOT))
    # a live root that is a junction is refused before samefile/realpath
    # can follow it (C:-only fixture: the junction points into this scratch)
    try:
        import _winapi
        jt = sr.parent / (sr.name + "-jtarget")
        jt.mkdir()
        jl = sr.parent / (sr.name + "-jlive")
        _winapi.CreateJunction(str(jt), str(jl))
    except (ImportError, AttributeError, OSError) as exc:
        jl = None
        print("SKIP junction leg: %s" % exc)
    if jl is not None:
        calls, real_sf, real_rp, real_live = [], os.path.samefile, os.path.realpath, LIVE_ROOT
        os.path.samefile = lambda *a: calls.append(a) or real_sf(*a)
        os.path.realpath = lambda *a, **k: calls.append(a) or real_rp(*a, **k)
        globals()["LIVE_ROOT"] = jl
        out_j = io.StringIO()
        try:
            real_out, sys.stdout = sys.stdout, out_j
            try:
                rc_j = main(["x", "--prune", "--dry-run", "--today", "2000-01-01",
                             "--root", str(sr)])
            finally:
                sys.stdout = real_out
            unguarded = real_sf(sr, jl)
        finally:
            os.path.samefile, os.path.realpath = real_sf, real_rp
            globals()["LIVE_ROOT"] = real_live
            os.rmdir(jl)
        check("a junction live root refuses --today without following it "
              "(rc=%s, follow calls=%d, unguarded samefile says same=%s)"
              % (rc_j, len(calls), unguarded),
              rc_j == 2 and not calls and not unguarded)
        check("the refusal names the unsafe live root, not --root "
              "(output=%r)" % out_j.getvalue().strip(),
              "the live root" in out_j.getvalue()
              and "needs a --root" not in out_j.getvalue())
    check("cleanup line format",
          cleanup_line(["a"], [], ["b"], [], []) ==
          "cleanup: moved 1, adopted 0, purged 1, quarantined 0 (moved: a; purged: b)")
    check("live root refuses a --today other than the real date",
          main(["x", "--prune", "--dry-run", "--today", "2000-01-01"]) == 2)
    check("unknown argument is rc 2", main(["x", "--bogus"]) == 2)
    rr = fresh()
    (rr / "README.md").write_text("old", encoding="utf-8")
    msg = write_readme(rr, today)
    check("readme rewrite keeps the previous copy",
          (rr / "README.md").read_text(encoding="utf-8") == POLICY
          and (rr / "README.md.prev-20261015").read_text(encoding="utf-8") == "old")

    print("selftest: %d failed" % len(fails))
    if fails:
        print("selftest scratch kept for diagnosis: %s" % td)
        return 1
    # this run created td and wrote everything in it; it holds no user
    # content and the next run writes it again (same-run carve-out,
    # rules/security.md)
    shutil.rmtree(td)
    return 0


def usage():
    doc = __doc__
    return doc[doc.index("Usage:"):doc.index("The prune pass")].rstrip()


def main(argv):
    args = argv[1:]
    root, today_s, mode, session, current, dry = LIVE_ROOT, None, None, None, None, False
    modes = ("--inventory", "--new-run", "--prune", "--write-readme", "--selftest")
    while args:
        a = args.pop(0)
        if a in modes:
            if mode:
                print("autorun_prune: only one of %s" % ", ".join(modes))
                return 2
            mode = a
        elif a == "--dry-run":
            dry = True
        elif a in ("--root", "--today", "--session", "--current"):
            if not args:
                print("autorun_prune: %s needs a value" % a)
                return 2
            v = args.pop(0)
            if a == "--root":
                root = pathlib.Path(v)
            elif a == "--today":
                today_s = v
            elif a == "--session":
                session = v
            else:
                current = v
        else:
            print("autorun_prune: unknown argument %r" % a)
            print(usage())
            return 2
    if mode is None:
        print("autorun_prune: no mode given")
        print(usage())
        return 2
    if mode == "--selftest":
        return selftest()
    why = root_problem(root)
    if why:
        print("autorun_prune: root %s %s; nothing done" % (root, why))
        return 3
    real_today = datetime.date.today()
    today = real_today
    if today_s is not None:
        today = parse_date(today_s)
        if today is None:
            print("autorun_prune: bad --today %r" % today_s)
            return 2
        if today != real_today:
            # same_dir fails closed on an unsafe live root, so name that
            # reason instead of claiming --root is the live root
            live_why = root_problem(LIVE_ROOT)
            if live_why:
                print("autorun_prune: --today other than the real date is refused: "
                      "the live root %s %s, so --root cannot be told apart from it"
                      % (LIVE_ROOT.as_posix(), live_why))
                return 2
            if same_dir(root, LIVE_ROOT):
                print("autorun_prune: --today other than the real date needs a --root "
                      "other than %s" % LIVE_ROOT.as_posix())
                return 2
    if current is not None and mode == "--prune":
        c = root / current
        try:
            names = os.listdir(root)
        except OSError:
            names = []
        # exact stored name only: prune protects the current run by d.name ==
        # current, so a case or trailing-dot alias would not be protected
        if (not current.startswith("run-") or os.sep in current or "/" in current
                or current not in names or is_link(c) or not c.is_dir()):
            print("autorun_prune: --current %r is not a run directory under %s"
                  % (current, root.as_posix()))
            return 2
    if mode == "--inventory":
        if not root.is_dir():
            print("runs: 0\nnewest: none")
            return 0
        print("\n".join(inventory(root)))
        return 0
    if mode == "--write-readme":
        root.mkdir(parents=True, exist_ok=True)
        print("autorun_prune: " + write_readme(root, today))
        return 0
    if mode == "--new-run":
        if not session:
            print("autorun_prune: --new-run needs --session ID")
            return 2
        try:
            root.mkdir(parents=True, exist_ok=True)
            d = new_run(root, session)
        except OSError as exc:
            print("autorun_prune: could not create the run directory (%s)" % exc)
            return 1
        print("run: %s" % (d / LOG).as_posix())
        current = d.name
    if not root.is_dir():
        print(cleanup_line([], [], [], [], []))
        return 0
    moved, adopted, purged, quarantined, errors, verdicts = prune(
        root, today, current=current, dry_run=dry)
    if dry:
        for name, v, why, status, age, rank in verdicts:
            print("%-10s %-18s %s status=%s age=%s rank=%s" % (v, why, name, status, age, rank))
    print(("(dry-run) " if dry else "") + cleanup_line(moved, adopted, purged, quarantined, errors))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
