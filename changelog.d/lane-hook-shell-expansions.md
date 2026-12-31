## The lane hook refuses `$` and backticks in a commit `-m` and a pull request `--title`

CHANGED (gate semantics): `scripts/hooks/lane_pr.py` now denies a Claude lane's
`git commit -m <message>` and `gh pr create --title <title>` when the value holds a `$`
or a backtick (#19). The hook passes the words on as text, so `-m "$(cat message.txt)"`
used to commit that text as the message, and the lane saw success. Single quotes make no
difference, because the hook can't tell them apart.

- A lane that needs such a character in a commit message writes the message to a file
  and uses `git commit -F <file>`. A title has to do without it.
- Change any lane prompt of your own that tells a lane to use `-m "$(...)"` or
  `--title "$(...)"`.
- `test_disposition_lines.py` no longer needs the `systemize` package. The test that
  compares the search with systemize's count is now in `test_systemize_digest.py`: take
  that file too if your install has the package, and leave it out if not.
