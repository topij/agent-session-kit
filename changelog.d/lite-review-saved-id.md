## Lite review: which saved id the second pass takes, and `diff.relative` no longer hides a path

CHANGED (gate semantics): the check that decides the level of a change now lists a declared
path outside the shell's directory also when Git's `diff.relative` is on. Before, such a
change could get only the basic review. The same goes for a submodule that
`diff.ignoreSubmodules` hides. The lite `review` and `wrap-up` read the change the
same way, with `git diff --no-relative`, which needs Git 2.28 or later. An older Git stops
on the option.

The text also says that the second reviewer's command takes the id of the pass before
it. With the id of its own pass the diff is empty.

What to do: take the new `lite-review.md` and `lite-wrap-up.md` together, and update Git if
it is older than 2.28.
