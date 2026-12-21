# AGENTS.md – for an AI that is not Claude (the second AI: a reviewer)

Read `CLAUDE.md` sections 1, 2 and 6 for the project, the owner and the rules (public repository, private
equipment, what never goes in). **You are a reviewer here, not a builder.**

## What you may do

- Read the whole repository.
- Write **one file per review**: `tasks/NNNN/REVIEW-2nd.md` (NNNN = the task you review), and push only that file to
  `main` with `[skip ci]` in the commit message. Nothing else: no code, no `TASKS.md`, no other task's files, no
  branches to merge, no releases, no version numbers, no CI files.
- If the push is refused, give the file's text to the owner in your answer instead.

## What you review (the owner names the task: "review task NNNN")

1. Read `tasks/NNNN-*.md` (the brief and its **Report**) and the task's commits on `main` (`git log --grep NNNN`, or the
   merge named in the report).
2. Check the work against the brief's **Goal** and **Done when**, line by line: what is met, what is not, what was done
   that the brief did not ask for.
3. Look for faults the author's own tests would not catch: wrong units or signs, edge cases (empty, one, very many
   parts; a model update; undo; an old project), Windows paths, performance on big models, a test that cannot fail.
4. Check that nothing private reached this public repository (section 6 of `CLAUDE.md`).

## The review file

```
# Review of task NNNN – <title> (second AI, <model>, <date>)

**Verdict:** fine / small points / faults – a follow-up task is needed

## Faults (most serious first)
- <file:line> – what is wrong, how to see it (steps or a test that fails), why it matters

## Smaller points
## Done when, line by line
## What I could not check (and why)
```

Plain words, short. A fault needs evidence (a line, a command, a failing case) – no guesses presented as facts. Do not
fix anything yourself: the Fresing Render lead reads the file and writes a follow-up task.
