"""Shared offline guard for regression test modules.

Moved unchanged from test_stable_regressions.py. A test module enables it with
    from health_web.offline_test_guard import setUpModule, tearDownModule
Any network use (including name resolution) then fails while that module runs.
"""
from contextlib import ExitStack
from unittest.mock import patch


def setUpModule():
    # Flask's in-process client needs no sockets. Fail any attempted network use,
    # including name resolution, instead of silently relying on internet access.
    global _network_guards
    _network_guards = ExitStack()
    try:
        for target in ('socket.create_connection', 'socket.getaddrinfo',
                       'socket.socket.connect', 'socket.socket.connect_ex'):
            _network_guards.enter_context(patch(
                target, side_effect=AssertionError('Network access is forbidden in offline regressions')))
    except BaseException:
        _network_guards.close()
        raise


def tearDownModule():
    _network_guards.close()
