---
name: change-to-review
description: Takes a coding task (bug fix, feature, refactor, migration, performance or security change) from analysis to a self-reviewed local commit by running the agent-skills workflows in a fixed order. Use when asked to fix, implement, upgrade or change code end to end so it is ready for PR review without step-by-step steering, or when handed a ticket or issue to deliver. Not for pushing, opening pull requests, deploying or releasing.
---

# Change to Review

## Overview

This skill turns one coding task into reviewed, committed local work. It sorts the task by type, runs the matching agent-skills in order, and stops at a self-reviewed local commit with evidence. `using-agent-skills` says which skill applies; this skill fixes the order, the output of each step and the meaning of done.

## When to Use

- "Fix X", "implement Y", "upgrade Z to version N", "refactor this module", "make this faster".
- A ticket, issue or bug report handed over for delivery.
- Any change the user wants ready for PR review without steering each phase.

**Not for:**

- Questions, explanations or investigations with no code change.
- Reviewing someone else's pull request.
- Pushing, opening pull requests, deploying, releasing or posting to trackers. Those stay with the user.

**Optional argument:** `--checkpoint` pauses once after the plan (Step 3) for approval. Without it, the run continues unless a stop condition applies.

## The Workflow

```
Classify -> Context -> Analyse -> Plan -> Build -> Verify -> Self-review -> Commit -> Report
   (0)        (1)        (2)       (3)     (4)      (5)          (6)          (7)      (8)
                                                     ^              |
                                                     +-- fix loop --+
```

Invoke each phase's skill by name and follow it. Applying a skill from memory does not count: its verification steps get skipped. The core behaviours of `using-agent-skills` (surface assumptions, manage confusion, keep scope) apply throughout. Record assumptions in the report instead of pausing for them, unless a stop condition applies.

### Step 0: Classify the task

Pick the primary type from the signals, then state it and the reason in one or two sentences before continuing.

| Task type | Signals | Entry skill (Step 2) | Test strategy (Step 4) |
| --- | --- | --- | --- |
| Bug or regression | Error, stack trace, failing test, "worked before", bug report | `debugging-and-error-recovery` | Prove-It: a test that reproduces the bug and fails |
| Feature, requirements unclear | "Add", "build", no acceptance criteria, more than one reading | `spec-driven-development` | Tests derived from the spec's acceptance criteria |
| Small, well-defined change | Clear request, acceptance criteria given, few files | None. Go to Step 3 | Failing test first |
| Refactor | "Clean up", "simplify", "restructure", behaviour must not change | `code-simplification` | Characterization tests that pin current behaviour, written before any change |
| Migration or upgrade | Framework, SDK, runtime or package version; deprecation | `deprecation-and-migration` with `source-driven-development` | Existing suite, plus a clean-cache restore and build |
| Performance | Slow, latency, memory, throughput, cost | `performance-optimization` | A before and after measurement on the same workload |
| Security | Vulnerability, advisory, audit finding | `security-and-hardening` | A test that demonstrates the weakness and fails |

Add these overlays when they apply, in Steps 2 to 6:

- `frontend-ui-engineering` for user interface work.
- `api-and-interface-design` for a public interface, contract or module boundary.
- `doubt-driven-development` when the stakes are high or the code is unfamiliar.

If a task has two types, for example a bug found while building a feature, classify by the type that decides "done" and note the other. If no row fits with confidence, stop and ask.

### Step 1: Load repo context

1. Read the target repo's own instruction files and docs: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `README.md` and any build or test docs they link. Read them only. Never create or edit them as part of this skill.
2. Find the build command, the test command and the branch and commit conventions.
3. Check for a clean baseline with `git status --porcelain`. If there are changes unrelated to this task, stop and ask how to handle them. Do not absorb them into this work.
4. Get on a working branch. Follow the repo's documented branch convention. If none is documented and the current branch is the default branch, create `<type>/<short-name>` locally.
5. Do not push at any point. In many repos a push triggers pipelines, automatic merges or deployments.

### Step 2: Analyse

Invoke the entry skill from Step 0. Its output must be one of these:

- **Bug:** the root cause, with the evidence that confirms it.
- **Feature:** a spec with acceptance criteria and its listed assumptions. If an assumption changes behaviour users can see, stop and ask. Otherwise continue and report it.
- **Refactor:** the behaviour that must stay the same.
- **Migration:** the breaking changes between versions, checked against official docs.
- **Performance:** a baseline measurement and the bottleneck it points to.
- **Security:** the weakness, its reach and its severity.

### Step 3: Plan

Invoke `planning-and-task-breakdown`. Write the plan to a file with the task type, the Step 2 output and ordered tasks, each with acceptance criteria. The plan acts as the spec for the rest of the run. Commit it only if the repo keeps plans in version control. Otherwise keep it outside the repo.

With `--checkpoint`, present the plan and wait for a clear approval. Treat hedged replies as not approved.

### Step 4: Build

Invoke `test-driven-development` with `incremental-implementation`. For each task:

1. Write the test from the Step 0 strategy.
2. Run it and confirm it fails for the expected reason. Keep that output as evidence.
3. Make the smallest change that passes it.
4. Run the related tests, then move to the next task.

Change only what the plan names. Note unrelated problems in the report instead of fixing them in this change.

### Step 5: Verify

1. Run the full build and the full test suite.
2. Where the stack allows it, restore dependencies into an empty cache and build again. A warm local cache can hide a missing, deleted or yanked package version that a clean build agent will not find.
3. Treat new warnings, especially dependency-resolution warnings, as findings to fix or explain.
4. For performance work, repeat the Step 2 measurement and record the result next to the baseline.

If a check fails, invoke `debugging-and-error-recovery`, fix the cause, and run Step 5 again.

### Step 6: Self-review

1. Invoke `code-review-and-quality` on the full diff against the starting point. Also invoke `security-and-hardening` or `performance-optimization` when the change touches those areas.
2. Invoke `code-simplification` on the changed code.
3. Fix every Critical and Required finding, then run Step 5 again.
4. Review again. Repeat until no Critical or Required finding remains, with at most 3 rounds. If findings remain after 3 rounds, stop and report them.
5. Record Optional and Nit findings in the report. Do not act on them unless they are trivial and in scope.

### Step 7: Commit locally

Invoke `git-workflow-and-versioning`.

- Follow the repo's commit conventions and the user's global commit rules.
- Make small commits that each build. For a bug, the failing test can go in its own commit before the fix.
- Stage only the files this task touched. Never stage everything blindly.
- Do not push.

### Step 8: Report

Report in this order:

1. **Task type** and the reason for it.
2. **Root cause or design:** the Step 2 output in a few sentences.
3. **Changes:** the files changed and the commits, with hashes.
4. **Evidence:** the failing test output, the passing output, build and suite results, the clean-cache restore result and any before and after measurements.
5. **Self-review:** findings by severity, what was fixed and what was left.
6. **Assumptions** made without asking.
7. **Open items:** anything out of scope, blocked or needing a decision, including what to do after review (push, PR, deploy).

## Stop Conditions

Stop, report progress, and ask one specific question when any of these happen:

- The task type cannot be decided with confidence.
- The requirements are ambiguous and an assumption would change behaviour users can see.
- The working tree has unrelated changes at the start.
- The same fix fails 3 times, or a check fails with no clear cause.
- A step would act outside the local repo: push, open a pull request, deploy, post to a tracker, change shared infrastructure, or write to a shared environment.
- A step cannot be undone with `git revert`: data migrations, deletions, secret handling, permission changes.

## Common Rationalizations

| Rationalization | Reality |
| --- | --- |
| "It's a one-line fix, the plan is overhead." | The plan is a few lines for a small change. Without it, scope drifts and the report has nothing to check against. |
| "I know this skill, I don't need to load it." | Working from memory skips the skill's verification steps. That is how self-review gets dropped. |
| "The tests pass, so review adds nothing." | Tests check what someone thought to test. Review catches what nobody tested: scope creep, security and maintainability. |
| "The local build passed, a clean restore is overkill." | A warm cache can hide a dependency version that no longer exists. A clean build agent will fail where the local build passed. |
| "I'll write the test after the fix." | A test written after the fix can pass without ever failing, so it proves nothing about the bug. |
| "This nearby code is messy too, I'll fix it while I'm here." | Unrequested changes widen the diff and the risk. Note them in the report. |
| "Pushing the branch is harmless." | A push can trigger pipelines, merges or deploys. It belongs to the user. |

## Red Flags

- A phase finished without its skill being invoked.
- No task type stated before the work started.
- A fix committed without a test that failed first.
- A commit made before self-review finished.
- Files in the diff that the plan does not name.
- Dependency-resolution warnings ignored in the build output.
- A push, pull request or deploy started by this skill.

## Verification

Before reporting done, confirm each item with evidence:

- [ ] Task type stated, with the reason.
- [ ] The entry skill, `planning-and-task-breakdown`, `test-driven-development`, `incremental-implementation`, `code-review-and-quality`, `code-simplification` and `git-workflow-and-versioning` were each invoked. Name any that were skipped and why.
- [ ] Failing test output captured before the change, and passing output after it.
- [ ] Full build and full test suite pass.
- [ ] Clean-cache restore done, or the reason it does not apply.
- [ ] No Critical or Required review findings remain.
- [ ] Commits are local, follow the commit rules, and contain only this task's files.
- [ ] The report covers all seven sections.
