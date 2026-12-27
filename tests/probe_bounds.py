"""Bounded subprocess helpers for contract tests."""
import subprocess

CLI_BOUND_SECONDS = 60
GIT_BOUND_SECONDS = 20
LINK_BOUND_SECONDS = 20
CANCEL_GRACE_SECONDS = 5


class ProbeTimeout(AssertionError):
    pass


def _text(argv):
    return " ".join(str(part) for part in argv)


def run_bounded(argv, *, bound=CLI_BOUND_SECONDS, input=None, **kwargs):
    if "timeout" in kwargs or "check" in kwargs:
        raise ValueError("run_bounded owns timeout and check")
    argv = [str(part) for part in argv]
    if kwargs.pop("capture_output", False):
        kwargs.setdefault("stdout", subprocess.PIPE)
        kwargs.setdefault("stderr", subprocess.PIPE)
    if input is not None:
        kwargs.setdefault("stdin", subprocess.PIPE)
    process = subprocess.Popen(argv, **kwargs)
    try:
        stdout, stderr = process.communicate(input=input, timeout=bound)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        try:
            process.wait(timeout=CANCEL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            pass
        raise ProbeTimeout(
            f"probe exceeded its {bound}s bound: {_text(argv)}; child killed and reaped"
        ) from exc
    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)


def check_output_bounded(argv, *, bound=GIT_BOUND_SECONDS, **kwargs):
    kwargs["capture_output"] = True
    result = run_bounded(argv, bound=bound, **kwargs)
    if result.returncode:
        raise subprocess.CalledProcessError(result.returncode, argv, result.stdout, result.stderr)
    return result.stdout
