#!/usr/bin/env python3
"""Run the tools/tests suite with outbound network blocked (stdlib only).

Live-fetch code must be tested against recorded responses in tests/fixtures/,
not against the network. This runner makes that enforceable: before the suite
starts, every socket connect and name lookup raises OSError, so a test that
reaches for the network fails with the host it tried to reach.

It also runs a negative control first: a connect to a host that cannot be
reached must be refused by the guard with our message. If the guard does not
fire, the runner exits 1 instead of reporting a clean run.

Usage:  python3 tools/run_offline_tests.py
Exit:   0 when the control is rejected and every test passes; 1 otherwise.
"""

import os
import socket
import sys
import unittest

BLOCK_MESSAGE = "network blocked by tools/run_offline_tests.py"


def _blocked(*args, **kwargs):
    host = args[0] if args else kwargs.get("address", kwargs.get("host", "?"))
    if isinstance(host, tuple):
        host = host[0]
    raise OSError(f"{BLOCK_MESSAGE}: attempted to reach {host!r}")


def install_guard():
    socket.socket.connect = _blocked
    socket.socket.connect_ex = _blocked
    socket.create_connection = _blocked
    socket.getaddrinfo = _blocked
    socket.gethostbyname = _blocked


def negative_control():
    """The guard must refuse a real connect attempt; otherwise it proves nothing."""
    try:
        socket.create_connection(("example.invalid", 80), timeout=2)
    except OSError as exc:
        if BLOCK_MESSAGE in str(exc):
            print(f"::notice::offline negative control rejected: {exc}")
            return True
        print(f"::error::offline negative control failed with an unexpected error: {exc}")
        return False
    print("::error::offline negative control was NOT rejected: the network guard did not fire")
    return False


def main():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(repo)
    sys.path.insert(0, repo)

    install_guard()
    if not negative_control():
        return 1

    suite = unittest.defaultTestLoader.discover(
        start_dir=os.path.join(repo, "tools", "tests"), top_level_dir=repo
    )
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    skipped = len(result.skipped)
    print(
        f"OFFLINE: ran {result.testsRun} tests, {len(result.failures) + len(result.errors)} "
        f"failed, {skipped} skipped, network blocked for the whole run"
    )
    for test, trace in result.failures + result.errors:
        last = trace.strip().splitlines()[-1] if trace.strip() else "(no detail)"
        print(f"::error::offline test {test.id()}: {last}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
