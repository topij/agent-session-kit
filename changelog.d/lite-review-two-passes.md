## The lite review stops after two passes, and a finding can be accepted

CHANGED (gate semantics): the *Risk tier* of `lite-review.md` runs at most two
fresh-context passes (#4). The second runs only when the first led to a fix, and reads
only the fixes, against an id that `git write-tree` prints right before the first launch.
After it, a low finding is fixed as its reviewer suggested or routed, and the operator
decides about a high or a medium. A guard that was added only to answer a finding and
draws one itself is dropped. The reviewer's prompt now asks for a suggested fix with each
finding.

CHANGED (report shape): a finding can be `accepted`, by the operator only, beside `fixed`
and `routed`. The report's `Risk tier` line also gives the passes and the fixes no
independent reviewer has read. The `Risk-review:` trailer keeps its three values, but
`clean` now means that no pass reported a finding, not only the last one.

REMOVED: step 5, the optional extra run of the runtime's own reviewer. You can still run
`/code-review` or `/review` yourself.

If your `AGENTS.md` has a `### review` section with its own rule for repeated passes,
check it. It may ask for more than the two passes, such as more of them or a full read
each time, and that still applies. Where it asks for less, the kit's steps apply. Delete a
rule that only repeats them. If you parse the report or the trailer, allow for `accepted`
and the longer `Risk tier` line. Take `lite-review.md` and `lite-wrap-up.md` together.
