## Lite review: a middle level, `fresh`, that asks you only when something serious came up

ADDED (config key): `review.fresh_paths`, read only by the lite profile. It is an optional
list with the same patterns as `review.safety_critical_paths`. A change to one of these
paths gets the same independent review, but not always your go-ahead. It is for faults
that could go unnoticed. A change to one of `review.safety_critical_paths` is now called
strict, and you still give the go-ahead, unless you lower the level of that change. A path
in both lists is strict. A value that isn't a list of usable strings stops the lite
`review` and `wrap-up`.

CHANGED (gate semantics): a fresh change is committed without asking, unless a pass had no
isolated reviewer, a pass reported a high, a pass did not say that the promise in
`review.question` holds, a medium is not both fixed and read by a reviewer, something
other than the fix of a low or a routed line is staged that no reviewer read, or your own
`### review` section asks for a go-ahead. `review.question` is now used for a fresh change
too, and for one whose level was raised without a list. A reviewer that ends without a
verdict now counts as none, at both levels. When either list has an entry, a change to the
config or to the `### review` section of `AGENTS.md`, or of the file it links to, is
strict. You can raise the level of one change, or lower it by saying so in words about the
review, such as "a basic review is enough".

CHANGED (report shape): the review's report has a new `Level` line, and its `Risk tier` line
can say `lowered to basic` and `operator go-ahead not needed`. The `Risk-review:` trailer
ends in `, no go-ahead asked` when you weren't asked, and `not independent` now also covers
a change where only one of the passes had no isolated reviewer (#23). The lite
`session-start` prints both lists on its `Risk tier` line.

What to do: nothing, if you don't want the new level. To use it, take the new
`lite-review.md`, `lite-wrap-up.md`, `lite-session-start.md` and both `review` skills
together, **before** you add the key: an older `wrap-up` stops on it, and an older
`review` ignores it, so a path you had moved there would get only the basic review.

```yaml
review:
  safety_critical_paths:
    - scripts/deploy.sh
  fresh_paths:
    - "src/reports/*"
```
