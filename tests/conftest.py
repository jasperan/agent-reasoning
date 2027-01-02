"""Tests run fully offline: any attempt to reach a non-loopback host fails the test."""

import socket

import pytest

_real_connect = socket.socket.connect


@pytest.fixture(autouse=True)
def _no_muse_server(monkeypatch):
    """A Muse-Glimmer server running on this machine must not change the results."""
    monkeypatch.setenv("AGENT_REASONING_MUSE_URL", "http://127.0.0.1:9/v1")


@pytest.fixture(autouse=True)
def _block_non_loopback_connections(monkeypatch):
    def guarded(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and address[0] not in (
            "127.0.0.1",
            "::1",
            "localhost",
        ):
            raise RuntimeError(f"test tried to open a network connection to {address[0]}")
        return _real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
