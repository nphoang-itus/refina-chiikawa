import socket

import pytest
from pytest_socket import SocketBlockedError


@pytest.mark.filterwarnings("ignore:A test tried to use socket:UserWarning")
def test_network_sockets_are_disabled() -> None:
    with pytest.raises(SocketBlockedError), socket.socket():
        pytest.fail("The test suite can open a network socket.")
