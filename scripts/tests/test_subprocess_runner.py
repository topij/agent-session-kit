"""lib/subprocess_runner.py: the shared runner's three entry points, its errors, and `run_git`.

`run_stdout` raises for a non-zero exit; `run_result` and `run_bytes` return the
exit code with the output. All three share one timeout and start-failure path; the
kill test below exercises the timeout with a real child process rather than a stub.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _repo_layout import engine_dir  # noqa: E402
from conftest import isolated_git_env, require_kit_source  # noqa: E402

sys.path.insert(0, str(engine_dir(Path(__file__)) / "lib"))

import subprocess_runner  # noqa: E402
from subprocess_runner import (  # noqa: E402
    CommandError,
    CommandFailed,
    CommandTimedOut,
    CommandUnavailable,
    Completed,
    run_bytes,
    run_git,
    run_result,
    run_stdout,
    without_git_environment,
)

SH = "/bin/sh"


def test_run_stdout_returns_stdout_verbatim() -> None:
    assert run_stdout([SH, "-c", "printf ' a\\n\\n'"], cwd=None, timeout=10) == " a\n\n"


def test_run_stdout_raises_a_failure_with_its_exit_code_and_stripped_stderr() -> None:
    with pytest.raises(CommandFailed) as caught:
        run_stdout([SH, "-c", "echo ' boom ' >&2; exit 3"], cwd=None, timeout=10)
    assert caught.value.returncode == 3
    assert caught.value.stderr == "boom"
    assert str(caught.value) == f"{SH} -c echo ' boom ' >&2; exit 3 failed (exit 3): boom"


def test_run_result_returns_a_non_zero_exit_instead_of_raising() -> None:
    done = run_result([SH, "-c", "cat; echo err >&2; exit 1"], cwd=None, timeout=10, stdin_text="in")
    assert done == Completed(returncode=1, stdout="in", stderr="err\n")


def test_run_result_honours_cwd_and_env(tmp_path: Path) -> None:
    done = run_result([SH, "-c", 'pwd -P; printf %s "$PROBE"'], cwd=tmp_path, timeout=10,
                      env={"PATH": os.environ["PATH"], "PROBE": "set"})
    assert done.returncode == 0
    assert done.stdout == f"{tmp_path.resolve()}\nset"


def test_run_result_keeps_the_exit_code_when_output_is_not_utf8() -> None:
    done = run_result([SH, "-c", "printf 'out \\377'; printf 'bad \\377' >&2; exit 1"], cwd=None, timeout=10)
    assert done == Completed(returncode=1, stdout="out \ufffd", stderr="bad \ufffd")


def test_run_result_passes_text_through_as_utf8() -> None:
    done = run_result([SH, "-c", "cat; printf '\\303\\251' >&2"], cwd=None, timeout=10, stdin_text="caf\u00e9")
    assert (done.returncode, done.stdout, done.stderr) == (0, "caf\u00e9", "\u00e9")


def test_run_stdout_keeps_the_base_decoding_of_its_output(monkeypatch) -> None:
    """run_stdout makes the base's call: text mode, no encoding or errors named."""
    seen = {}

    def run(argv, **kwargs):
        seen.update(kwargs)
        return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess_runner.subprocess, "run", run)
    assert run_stdout(["x"], cwd=None, timeout=5) == "ok"
    assert seen["text"] is True
    assert "encoding" not in seen and "errors" not in seen


def test_text_output_translates_newlines_as_text_mode_did() -> None:
    done = run_result([SH, "-c", "printf 'a\\r\\nb\\rc\\n'; printf 'e\\r\\n' >&2"], cwd=None, timeout=10)
    assert (done.stdout, done.stderr) == ("a\nb\nc\n", "e\n")


@pytest.mark.parametrize("entry", [run_result, run_bytes], ids=["result", "bytes"])
def test_a_signal_exit_is_returned_as_a_negative_code(entry) -> None:
    assert entry([SH, "-c", "kill -9 $$"], cwd=None, timeout=10).returncode == -9


def test_run_stdout_raises_for_a_signal_exit() -> None:
    with pytest.raises(CommandFailed) as caught:
        run_stdout([SH, "-c", "kill -9 $$"], cwd=None, timeout=10)
    assert caught.value.returncode == -9


def test_run_bytes_round_trips_bytes_that_are_not_utf8() -> None:
    payload = b"\xff\x00\xfe raw\n"
    done = run_bytes([SH, "-c", "cat; printf '\\377' >&2"], cwd=None, timeout=10, stdin_bytes=payload)
    assert done.returncode == 0
    assert done.stdout == payload
    assert done.stderr == "�"


def test_run_bytes_returns_a_non_zero_exit_instead_of_raising() -> None:
    done = run_bytes([SH, "-c", "exit 128"], cwd=None, timeout=10)
    assert (done.returncode, done.stdout, done.stderr) == (128, b"", "")


@pytest.mark.parametrize("entry", [run_stdout, run_result, run_bytes], ids=["stdout", "result", "bytes"])
def test_a_command_that_cannot_start_is_unavailable(entry, tmp_path: Path) -> None:
    missing = str(tmp_path / "no-such-binary")
    with pytest.raises(CommandUnavailable, match=r"no-such-binary could not run: "):
        entry([missing], cwd=None, timeout=10)


@pytest.mark.parametrize("entry", [run_stdout, run_result, run_bytes], ids=["stdout", "result", "bytes"])
def test_a_command_past_its_timeout_is_killed_and_reaped(entry, tmp_path: Path) -> None:
    """The kill path, against a real child: it must be gone when the error is raised."""
    pidfile = tmp_path / "pid"
    started = time.monotonic()
    with pytest.raises(CommandTimedOut, match=r"timed out after 3s$") as caught:
        entry([SH, "-c", f"echo $$ > '{pidfile}'; exec sleep 30"], cwd=None, timeout=3)
    assert isinstance(caught.value, CommandError)
    assert time.monotonic() - started < 15
    pid = int(pidfile.read_text().strip())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_without_git_environment_drops_every_git_variable_only() -> None:
    source = {"GIT_DIR": "x", "GIT_CONFIG_COUNT": "1", "GITHUB_TOKEN": "t", "PATH": "/bin"}
    assert without_git_environment(source) == {"GITHUB_TOKEN": "t", "PATH": "/bin"}


def test_run_stdout_honours_cwd_env_and_stdin(tmp_path: Path) -> None:
    out = run_stdout([SH, "-c", 'pwd -P; printf %s "$PROBE"; cat'], cwd=tmp_path, timeout=10,
                     env={"PATH": os.environ["PATH"], "PROBE": "set"}, stdin_text="|in")
    assert out == f"{tmp_path.resolve()}\nset|in"


def test_run_bytes_honours_cwd_and_env(tmp_path: Path) -> None:
    done = run_bytes([SH, "-c", 'pwd -P; printf %s "$PROBE"'], cwd=tmp_path, timeout=10,
                     env={"PATH": os.environ["PATH"], "PROBE": "set"})
    assert done.stdout == f"{tmp_path.resolve()}\nset".encode()


def test_run_result_replaces_stdin_text_it_cannot_encode() -> None:
    """`errors="replace"` applies when the input is encoded too: a lone surrogate
    goes in as `?`. Content that must round-trip goes through `run_bytes`."""
    done = run_result([SH, "-c", "cat"], cwd=None, timeout=10, stdin_text="a\udc80b")
    assert done.stdout == "a?b"


# ------------------------------------------------------------------- run_git


def _text(answer: str | Completed) -> str:
    out = answer.stdout if isinstance(answer, Completed) else answer
    return (out.decode() if isinstance(out, bytes) else out).strip()


def _two_repositories(tmp_path: Path) -> tuple[Path, Path]:
    named, other = tmp_path / "named", tmp_path / "other"
    for root in (named, other):
        subprocess.run(["git", "init", "-q", str(root)], check=True, env=isolated_git_env())
    return named, other


RUNNERS = pytest.mark.parametrize("run", [run_stdout, run_result, run_bytes], ids=["stdout", "result", "bytes"])


@RUNNERS
def test_run_git_reads_the_named_repository_despite_an_inherited_git_dir(
    run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    named, other = _two_repositories(tmp_path)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    asked = ["-C", str(named), "rev-parse", "--absolute-git-dir"]
    assert _text(run(["git", *asked], cwd=None, timeout=30)) == str((other / ".git").resolve())  # the trap works
    assert _text(run_git(run, asked, cwd=None, timeout=30)) == str((named / ".git").resolve())


@RUNNERS
def test_run_git_drops_inherited_configuration(run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A variable that names no repository: a drop narrowed to the location ones keeps it."""
    named, _ = _two_repositories(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "probe.value")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "inherited")
    asked = ["-C", str(named), "config", "--default", "none", "--get", "probe.value"]
    assert _text(run(["git", *asked], cwd=None, timeout=30)) == "inherited"  # the trap works
    assert _text(run_git(run, asked, cwd=None, timeout=30)) == "none"


def test_run_git_passes_on_only_what_the_call_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    for name in ("GIT_SSH", "GIT_SSH_COMMAND", "GIT_SSL_CAINFO", "GIT_SSL_KEY", "GIT_DIR", "GIT_PAGER"):
        monkeypatch.setenv(name, "inherited")
    seen = {}

    def record(argv, **kwargs):
        seen.update(kwargs, argv=argv)
        return "answer"

    assert run_git(record, ["status"], cwd=tmp_path, timeout=7, keep=["GIT_SSH", "GIT_SSL_*", "GIT_PAGER"],
                   add={"GIT_PAGER": "set", "GIT_NO_LAZY_FETCH": "1"}) == "answer"
    env = seen.pop("env")
    assert seen == {"argv": ["git", "status"], "cwd": tmp_path, "timeout": 7}
    assert {name: value for name, value in env.items() if name.startswith("GIT_")} == {
        "GIT_SSH": "inherited", "GIT_SSL_CAINFO": "inherited", "GIT_SSL_KEY": "inherited",
        "GIT_PAGER": "set", "GIT_NO_LAZY_FETCH": "1"}
    assert env["PATH"] == os.environ["PATH"]


def test_run_git_refuses_a_bare_string_to_keep() -> None:
    """`("GIT_SSL_*")` is a tuple missing its comma; its `*` alone would keep everything."""
    with pytest.raises(TypeError, match="sequence of names"):
        run_git(lambda *_, **__: pytest.fail("ran"), ["status"], cwd=None, timeout=1, keep=("GIT_SSL_*"))


def test_run_git_passes_stdin_to_its_runner(tmp_path: Path) -> None:
    named, _ = _two_repositories(tmp_path)
    stored = run_git(run_bytes, ["hash-object", "--stdin"], cwd=named, timeout=30, stdin_bytes=b"hello\n")
    assert stored.stdout == b"ce013625030ba8dba906f756967f9e9ca394464a\n"


def test_run_git_keeps_its_runners_errors(tmp_path: Path) -> None:
    named, _ = _two_repositories(tmp_path)
    with pytest.raises(CommandFailed, match=r"^git rev-parse --verify absent failed \(exit 128\): "):
        run_git(run_stdout, ["rev-parse", "--verify", "absent"], cwd=named, timeout=30)


RUNNER_NAMES = {"run_stdout", "run_result", "run_bytes"}
# What an engine may start through those directly, as written at the call.
OTHER_COMMANDS = {"'gh'", "'ps'", "PS", "sys.executable"}


def _outside_run_git(tree: ast.AST) -> list[str]:
    """Each use of a runner that could start Git without `run_git`, unparsed.

    Three uses pass: an import under its own name, `run_git`'s first argument, and a
    direct call whose first argument is a list literal starting with one of
    `OTHER_COMMANDS`. Another mention of a runner's name is returned, whatever it runs,
    among them an argv held in a variable, an import under another name and the name as
    a string. So is a star import from the runner module.
    It reads names, not what they are bound to. Not seen, among others: another function
    called `run_git`, a `PS` that holds Git, the runner module's private `_run`, a star
    import from a module that imported a runner, a name built at run time, a program that
    runs Git itself, and a `subprocess` call, which uses no runner.
    """
    found: list[str] = []

    def names_a_runner(node: ast.AST) -> bool:
        return (isinstance(node, ast.Name) and node.id in RUNNER_NAMES
                or isinstance(node, ast.Attribute) and node.attr in RUNNER_NAMES
                or isinstance(node, ast.Constant) and node.value in RUNNER_NAMES)

    def visit(node: ast.AST) -> None:
        passed: ast.AST | None = None
        if isinstance(node, ast.Call):
            first = node.args[0] if node.args else None
            if first is not None and names_a_runner(first) and ast.unparse(node.func).split(".")[-1] == "run_git":
                passed = first
            elif (names_a_runner(node.func) and isinstance(first, ast.List) and first.elts
                    and ast.unparse(first.elts[0]) in OTHER_COMMANDS):
                passed = node.func
        renamed = isinstance(node, ast.ImportFrom) and any(
            alias.name in RUNNER_NAMES and alias.asname
            or alias.name == "*" and (node.module or "").endswith("subprocess_runner") for alias in node.names)
        if renamed or names_a_runner(node):
            found.append(ast.unparse(node))
        for child in ast.iter_child_nodes(node):
            if child is not passed:
                visit(child)

    visit(tree)
    return found


def test_no_engine_starts_git_through_a_runner_outside_run_git() -> None:
    require_kit_source()
    engines = engine_dir(Path(__file__))
    read = [path for path in sorted(engines.rglob("*.py")) if "tests" not in path.relative_to(engines).parts]
    assert engines / "lib" / "triage" / "recovery.py" in read
    outside = {str(path.relative_to(engines)): found for path in read
               if (found := _outside_run_git(ast.parse(path.read_text(encoding="utf-8"))))}
    assert outside == {}, "run Git through run_git, or add another command to OTHER_COMMANDS"


@pytest.mark.parametrize("source", [
    'run_stdout(["git", "status"], cwd=None, timeout=1)', 'sr.run_result(["git"], cwd=None, timeout=1)',
    'argv = ["git"]\nrun_bytes(argv, cwd=None, timeout=1)', 'run_stdout(["/usr/bin/git"], cwd=None, timeout=1)',
    'run_stdout(["g" + "it"], cwd=None, timeout=1)', "run_stdout([*argv], cwd=None, timeout=1)",
    'run_stdout(argv=["git"], cwd=None, timeout=1)', "run = run_stdout", "wrap(run_stdout)",
    "run_git(wrap(run_stdout), [])", 'getattr(sr, "run_stdout")',
    "from subprocess_runner import run_stdout as out", "from subprocess_runner import *",
    "from triage.model import run_stdout as out",
])
def test_the_guard_returns_each_spelling(source) -> None:
    assert _outside_run_git(ast.parse(source))


@pytest.mark.parametrize("source", [
    "from subprocess_runner import run_git, run_stdout", 'run_git(run_stdout, ["status"], cwd=None, timeout=1)',
    'sr.run_git(sr.run_result, ["status"], cwd=None, timeout=1)', 'run_stdout(["gh", *args], cwd=None, timeout=1)',
    "run_result([PS, '-ax'], cwd=None, timeout=1)", "run_stdout([sys.executable, 'x.py'], cwd=None, timeout=1)",
])
def test_the_guard_passes_what_it_allows(source) -> None:
    assert _outside_run_git(ast.parse(source)) == []
