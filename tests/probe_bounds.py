"""One bounded runner for every child process this suite starts (OAIF-QA-020).

An unbounded ``subprocess`` call makes a hung probe indistinguishable from a slow machine: the
runner-level timeout kills the whole job and nothing names the command that hung. Every probe
routed through this module declares a numeric bound, cancels the child when that bound fires,
and then fails with the command and the bound both named, so a hang reports itself instead of
consuming the consolidated verdict.

``ProbeTimeout`` subclasses ``AssertionError`` on purpose. A raw ``TimeoutExpired`` escaping a
test is reported by unittest as an *error* with a truncated ``repr`` of the command; the
register asks for a readable *failure*, so the conversion happens here once rather than at
each call site.

The bounds are measured, not guessed. On this host, read-only git plumbing
(``rev-parse``, ``ls-files``, ``status --porcelain``) ran in 0.07-0.09s and a
``python -m oaif`` probe (``validate``, ``normalize``, ``card``, ``compare``, ``composition``,
``inspect``) ran in 1.2-2.6s. Each bound below leaves roughly an order of magnitude of
headroom over the slowest measured case, so a bound that fires means a stall rather than a
busy runner. Worst-case wall time per probe is ``bound + CANCEL_GRACE_SECONDS``.
"""
import subprocess

# A CLI probe imports the package under test, so its bound covers interpreter start-up.
CLI_BOUND_SECONDS = 60
# Plumbing probes read the index or a ref; they are bounded far tighter than the CLI.
GIT_BOUND_SECONDS = 20
# Creating a junction or a symlink is a metadata write: measured 0.031-0.040s per `mklink /J` on
# this host class, so this bound carries ~500x headroom over the slowest observed creation.
LINK_BOUND_SECONDS = 20
# Extra wall time allowed to reap a child that was cancelled for overrunning its bound.
CANCEL_GRACE_SECONDS = 5


class ProbeTimeout(AssertionError):
    """A managed probe outlived its bound and was cancelled.

    Raised as an ``AssertionError`` so unittest counts the overrun as a failure and prints the
    message as the reason, which is what makes an attributed hang distinguishable from a job
    that the runner killed for having no attribution at all.
    """


def command_text(argv):
    """The probe command as one pasteable line, for a failure a reader can reproduce."""
    return " ".join(str(part) for part in argv)


def _excerpt(value, limit=400):
    """A bounded tail of whatever the child managed to write, decoded without raising."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    value = " ".join(value.split())
    return value[-limit:] if len(value) > limit else value


def _cancel(proc):
    """Kill the child and reclaim it, never blocking longer than the documented grace.

    ``subprocess.run`` re-raises a timeout and then drains the pipes with an unbounded
    ``communicate()``, which a grandchild holding the write end can keep blocked forever -- the
    very stall this module exists to bound. Here only the exit status is waited on, with its own
    deadline, and our handles are closed either way so no pipe outlives the probe.
    """
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.wait(timeout=CANCEL_GRACE_SECONDS)
        reaped = True
    except subprocess.TimeoutExpired:
        reaped = False
    finally:
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
    return reaped


def _overrun(argv, bound, proc, reaped, stdout, stderr):
    """The failure text: the command, the bound that fired, and what the child said."""
    label = command_text(argv)
    if reaped:
        cleanup = "child killed and reaped"
    else:
        cleanup = (f"child still alive after the {CANCEL_GRACE_SECONDS}s reap grace "
                   f"(pid {proc.pid})")
    return (f"managed probe exceeded its {bound}s bound and was cancelled: {label}\n"
            f"  bound:   {bound}s, documented in tests/probe_bounds.py\n"
            f"  command: {label}\n"
            f"  cleanup: {cleanup}\n"
            f"  stdout:  {_excerpt(stdout)!r}\n"
            f"  stderr:  {_excerpt(stderr)!r}")


def run_bounded(argv, *, bound=CLI_BOUND_SECONDS, input=None, **kwargs):
    """Run ``argv`` under ``bound`` and return a ``CompletedProcess``.

    Accepts the keyword arguments ``subprocess.run`` would take for this purpose, including
    ``capture_output`` and ``input`` (bytes fed to the child's stdin, which gets a pipe for it),
    except ``timeout`` and ``check``, which this runner owns so a call site cannot silently drop
    the bound. A stall raises ``ProbeTimeout``; a non-zero exit is returned for the caller to
    assert on, because these tests report the exit status themselves.
    """
    argv = [str(part) for part in argv]
    if not isinstance(bound, (int, float)) or isinstance(bound, bool) or bound <= 0:
        raise ValueError(f"probe_bounds: the bound must be a positive number of seconds, "
                         f"got {bound!r} for {command_text(argv)}")
    if "timeout" in kwargs:
        raise ValueError(f"probe_bounds: pass bound=, not timeout=, so the bound is named "
                         f"({command_text(argv)})")
    if kwargs.pop("capture_output", False):
        kwargs.setdefault("stdout", subprocess.PIPE)
        kwargs.setdefault("stderr", subprocess.PIPE)
    if input is not None:
        kwargs.setdefault("stdin", subprocess.PIPE)
    proc = subprocess.Popen(argv, **kwargs)
    stdout = stderr = None
    try:
        stdout, stderr = proc.communicate(input=input, timeout=bound)
    except subprocess.TimeoutExpired as stalled:
        reaped = _cancel(proc)
        raise ProbeTimeout(_overrun(argv, bound, proc, reaped,
                                    stalled.stdout if stalled.stdout is not None else stdout,
                                    stalled.stderr if stalled.stderr is not None else stderr)) from None
    except BaseException:
        _cancel(proc)
        raise
    return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)


def check_output_bounded(argv, *, bound=GIT_BOUND_SECONDS, **kwargs):
    """``subprocess.check_output`` under the same discipline: stdout, or a named failure.

    Non-zero exit still raises ``CalledProcessError`` so the callers that rely on the checking
    behaviour keep it; only the stall path is added, and it reports through ``ProbeTimeout``.
    """
    argv = [str(part) for part in argv]
    kwargs["stdout"] = subprocess.PIPE
    done = run_bounded(argv, bound=bound, **kwargs)
    if done.returncode:
        raise subprocess.CalledProcessError(done.returncode, argv, done.stdout, done.stderr)
    return done.stdout
