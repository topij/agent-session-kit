# Review (lite)

A basic correctness review of a change before it is committed, for a repository on the
kit's **lite profile**. A lite repository has no review loop on a pull request, even
where it opens one, so this is the review the change gets. The lite `wrap-up` runs it
before its commit; run it on its own before any other commit.

**It runs in the same context that wrote the change, and that is its limit.** The
reviewer shares the author's reasoning, so it catches what the change *says* that is
wrong more reliably than what the author *assumed*. Never report it as an independent
review.

**A repository can declare paths that need more.** When `review.safety_critical_paths`
in `config/dev-model.yaml` lists them and the change touches one, the *Risk tier*
below adds a fresh-context review and the operator's go-ahead before the commit.
Everything else still gets this same-context review alone.

## 1 · Read the change as written, not as remembered

Take the change from the repository, not from your memory of making it. `:/` lists
untracked files from the repository root, wherever the shell is:

```sh
if git rev-parse --verify -q HEAD >/dev/null; then
  base=HEAD
elif ref=$(git symbolic-ref -q HEAD) && [ -z "$(git for-each-ref --count=1 "$ref")" ]; then
  base=$(git hash-object -t tree /dev/null)  # an unborn branch: no commit yet
else
  base=; echo "stop: HEAD does not resolve" >&2
fi
git diff "$base"
git ls-files --others --exclude-standard -- ':/'
```

`base` is `HEAD`, or the empty tree when the branch has no commit yet. If the block prints
`stop:`, or a command after it fails, `HEAD` names a ref or commit that cannot be read:
stop and tell the operator, since what the commands print then is not the change.

When the lite `wrap-up` runs this review, the change is what it staged: read
`git diff --cached` instead, since its staging step has already classified every path.

**Classify each untracked path before opening it.** A path that indicates protected
content (private exports, customer or contact data, other personal data, generated
reports, `.env`-shaped files) is not opened and is not part of the change: say you
skipped it and why, and ask the operator if it genuinely belongs.

Then read every changed hunk in full, even one you think you know, and every other new
file that belongs to the change.

## 2 · Ask what it says

Take the stance of the full profile's correctness reviewer:

<!-- lite:begin correctness-focus -->
assume it works and ask what it says — stale comments, claims that overstate what is verified, tests whose names promise more than their bodies check
<!-- lite:end correctness-focus -->

Then check the changed lines for plain defects:

- a branch, case or input the change does not handle — an empty value, a missing
  file, an error path;
- a value computed and then ignored, or used before it is set;
- a name, path or key that differs between where it is written and where it is read;
- a comment, doc line or message elsewhere in the repository that the change makes
  false — search for the subject you changed, not only the lines you touched.

## 3 · Back every claim with a command

List each claim the change makes or that you are about to make about it: *the tests
pass*, *the doc matches the code*, *nothing else calls this*, *the build is clean*.
For each, run the command that would show it false, in this session, and keep its
result. A claim with no command behind it is dropped, not softened.

If the repository has no test command, say so; that is a finding about the repository,
not a pass.

## 4 · Settle every finding

Each finding is either

- **fixed** before the commit — then re-read the hunk you changed, because a fix is a
  new change;
- **routed**, by the lite `wrap-up`'s friction step: down `friction.down_route` when it
  is fully explained, otherwise parked in the friction inbox. An edit the route writes
  in this repository is part of the commit: stage it by name, and read it as you read
  the change; or
- **accepted** by the operator: it is true and it stays. Nobody else accepts one, and the
  commit body says so.

Never commit over a finding that is none of these.

## Risk tier: a fresh-context review for declared paths

Read `review.safety_critical_paths` from `config/dev-model.yaml` **as committed**, not
from the working tree, so a change cannot shorten the list it is judged by. One read
applies:

- on a branch with a commit, `git show HEAD:config/dev-model.yaml`;
- on a branch with no commit yet, the staged file, `git show :config/dev-model.yaml`.

**If the read that applies fails, stop and tell the operator:** a config Git cannot show
is unreadable, not absent, and reading the working tree instead would let the change
judge itself. The way out is outside the lite workflows, which stop in this state: once
the operator has read the config and said to go ahead, commit `config/dev-model.yaml` on
its own with a plain `git commit`, on a new branch with a pull request for it unless the
operator says the branch checked out takes direct commits. That commit sets the list, so
no list judges it; the operator's reading is its review.

Strip the whitespace around each entry, then:

- **absent, null, or an empty list:** the tier is not configured; skip this section,
  and the report says so;
- **a list of strings, none empty after stripping and none containing a single
  quote:** each is a path the repository declares safety-critical — for example its
  firewall rules, its access configuration, its deploy scripts and their runbooks; go
  on below;
- **anything else:** stop and tell the operator. Guessing which paths it meant would
  skip the review it exists to require.

### Does the change touch a declared path?

The tier reviews the **staged** change, so stage it first. The lite `wrap-up` has
already staged it by name; run on its own, stage this change's paths by name, as
*Classify each untracked path before opening it* above says, before going on. Then
list the staged paths that fall under a declared entry:

```sh
git diff --cached --name-only -- ':(top)config/dev-model.yaml' ':(top,icase)<entry 1>' ':(top,icase)<entry 2>'
```

The first argument is always there: the config declares what the tier covers, so a
change to it takes the tier whatever else it touches. Then write one
`':(top,icase)<entry>'` argument per declared entry, in single quotes so the shell
does not expand it. `top` matches each entry from the repository root; without it, a run
from a subdirectory prints nothing for a change it should catch. `icase` ignores case.
Matching is the full profile's (`pr_watch.py` matches the same key with `fnmatch`): `*`
matches across `/`, so `deploy/*` covers everything under `deploy/` and `*.sh` every
shell script, and `docs/deploy.md` covers that one file. The two matchers are not
identical, so keep entries to plain names, `*` and `?`:

- an entry naming a directory, such as `deploy`, also covers everything under it,
  which only adds review;
- Git ignores case for ASCII letters only, where `pr_watch.py` folds every letter,
  so write an entry with non-ASCII letters (`Ärzte/*`) in the case the paths use;
- bracket classes (`[^a]`, `[[:alpha:]]`) and backslashes mean different things to
  Git and to `fnmatch`; do not use them.

A path printed means the tier applies to this change. Nothing printed means it does
not, and the report says `not touched`. A failed command is a stop, not a pass.

### Launch one fresh-context reviewer

Use the runtime's isolated-task mechanism: a subagent in Claude Code, a new
`codex exec` session started in the repository root in Codex. It must not see this
session's conversation. Hand it the prompt below with its placeholders filled, and
nothing else: no summary of the change, no account of what is risky, no findings
from the same-context review, because a fresh context exists to keep those out.

Right before you launch it, run `git -C <repository root> write-tree` and write down the
id it prints: the state this reviewer reads.

Fill `<stance>` with this line, word for word, which is the stance of the full
profile's adversarial reviewer:

<!-- lite:begin adversarial-focus -->
assume the change is wrong and try to prove it — bypasses, fail-open paths, wedges, and whether the new guard actually guards
<!-- lite:end adversarial-focus -->

```text
You are reviewing a change you did not write. It is staged in the Git repository
at <repository root>. Read it with:

    git -C <repository root> diff --cached --no-renames

Read each file it touches in full: as staged with
`git -C <repository root> show :<path>`, and as it was before with
`git -C <repository root> show HEAD:<path>`. A file the change adds has no
earlier version, and one it deletes has no staged version. The repository
declares these touched paths safety-critical: <the paths the check above printed>.

Your stance: <stance>.

For a change like this, look in particular for:
- a fail-open path: a check, rule or guard that lets something through when its
  input is missing, empty, malformed or unreachable;
- exposure: a port, service, secret, credential or file that becomes reachable
  or readable by more people or hosts than before;
- lock-out: a change that could cut the operator off from the system it
  configures, with no stated way back;
- a step that cannot be undone, taken without a backup or a check first.

Rules:
- Do not edit, stage, commit or delete anything in the repository. To run
  something, copy what it needs to a temporary directory outside the repository
  and run it there.
- Run what you can instead of only reading: a config checker, a dry run, a test.
- Name the command behind every claim you make.

Report, in this order:
1. What you reviewed: the commands you ran and the files you read.
2. Findings, most severe first, numbered F1, F2 and on, each with a severity
   (high, medium or low), the file and line, your evidence, and the fix you
   suggest: for text, the exact new wording.
3. What you checked and found clean, and how.
4. A last line of exactly `Verdict: clean` if you have no finding, and otherwise
   `Verdict: findings`.
```

If the runtime cannot start an isolated reviewer, say so to the operator, answer the
prompt's questions yourself in this session, and record the verdict as
`not independent`. Do not describe that pass as a fresh-context review.

### Two passes, then ask the operator

1. Settle each finding as *Settle every finding* says, and stage the fixes by name.
2. If nothing was fixed, not by a route either, go to step 4. Otherwise run
   `git -C <repository root> diff --cached --no-renames <that id>` yourself, and stage any
   fix it leaves out. If it still leaves one out, or fails, the id is wrong.
3. One **new** reviewer gets the same prompt with that command in place of its first one,
   so it reads only the fixes, with the files they touch in full. After a wrong id it gets
   the prompt unchanged, and reads the whole staged change again.
4. Then stop: there is no third pass. A guard that was added only to answer a finding and
   draws one itself is dropped, not repaired, whatever the severity; the finding it
   answered is then open again, to settle without that guard. Fix a low finding that is
   still open as its reviewer suggested, or route it. Leave every other open finding as it
   is: the operator chooses between fixed, accepted and routed.

A repository's own `### review` section in `AGENTS.md` may ask for more than these four
steps, such as more passes or a full read each time, never for less. Steps 1 to 3 then
repeat, and step 4 waits for the last pass it asks for. Where it asks for less, these
steps apply, and the operator is told so. Read it as committed, as the config is above,
and through a link to the file it names. Without a committed `AGENTS.md` there is no such
section; if the read fails otherwise, stop and tell the operator.

Then show the operator every report, how each finding was settled, what is left for them
to settle, and each fix that no independent reviewer has read. Stage every change made in
step 4 or by their choice, check that `git diff` shows none of it, and show them that too.
Commit only on their explicit go-ahead, given in this session after they have seen it all.
A verdict is not that decision, and a later merge is not one either: where changes go
through pull requests, the go-ahead still comes before the commit, and the description
carries the findings, how each was settled, and the verdict lines.

### Record the verdict on the commit

The commit that holds the declared paths ends its message with a trailer:

```text
Risk-review: fresh-context adversarial — <clean | findings settled | not independent>
```

`clean` means that no pass reported a finding; `findings settled` means each finding was
fixed, routed or accepted, and the commit body lists each one with how it was settled,
and each fix that no independent reviewer has read; `not independent` means no isolated
reviewer ran. `git commit --trailer "Risk-review: …"` adds it, or write it as the
message's last paragraph. The trailer is the session's own statement, which nothing
checks; the operator's go-ahead above is the control.

## Report

One line per finding with how it was settled, then the commands run under *Back every
claim* and their results, then the risk tier's result, then the stated limit:

```text
Review (lite, same context): <N findings: fixed / routed / accepted | no findings>
  • <finding> — <fixed | routed to <where> | accepted by the operator>
  Checked: <command> → <result>; …
  Risk tier: <not configured | not touched | <passes>, <verdict>, fixes no independent reviewer has read: <none | which>, operator go-ahead <given | pending>>
  Limit: same-context review; not independent.
```
