## Lite review: a question of your own, a rule about live systems, and a count of code fences

ADDED (config key): `review.question`, read only by the lite profile (#5). It is one
optional string: what every review of a declared path must answer, such as the promise a
change must not break. The reviewer gets it word for word, from the committed config, and
answers it first; an answer that the change breaks the promise, or that it can't tell, is
a finding. Without `review.safety_critical_paths` no reviewer runs, so the question is not
used. A blank value, or anything but a string, stops the lite `review` and `wrap-up`
either way, and the lite `session-start` reports the risk tier as `unreadable`. A re-run
of `adopt` stops on it too.

CHANGED: the risk tier's reviewer stays off every live system the repository describes,
unless `review.question` says it may read one, and then it changes nothing. It names the
command it would have run instead. The author can hand it commands that already ran, with
their raw output and nothing added.

ADDED: the basic review, which every change gets, counts the code fences in each Markdown
file that the change adds or edits (#6). On an odd number it reads them, and one without
its pair is a finding. An even number proves nothing, and fences made of `~~~`, quoted
ones and ones on a list-marker line are not counted.

FIXED (#24): the check before the go-ahead lists a new file that was never staged, and on
a branch with no commit yet the `### review` section is read from the staged `AGENTS.md`.

What to do: take the new `lite-review.md`, `lite-wrap-up.md` and `lite-session-start.md`
together, **before** you add the key, because an older `wrap-up` stops on a key it does
not know. If your reviewers should read a live system, say so in the question:

```yaml
review:
  safety_critical_paths:
    - docs/deploy.md
  question: "Can this change lock us out of the server? You may read the live server, changing nothing."
```
