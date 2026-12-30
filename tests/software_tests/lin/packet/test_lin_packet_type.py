from unittest.mock import patch

import pytest

from uds.lin.packet.lin_packet_type import LinPacketType
from uds.packet import AbstractPacketType

SCRIPT_LOCATION = "uds.lin.packet.lin_packet_type"


class TestLinPacketType:
    """Unit tests for `LinPacketType` class."""

    # inheritance

    def test_inheritance__abstract_packet_type(self):
        assert issubclass(LinPacketType, AbstractPacketType)

    # is_initial_packet_type

    @pytest.mark.parametrize("value", [LinPacketType.CONSECUTIVE_FRAME])
    @patch(f"{SCRIPT_LOCATION}.LinPacketType.validate_member")
    def test_is_initial_packet_type__false(self, mock_validate_member, value):
        mock_validate_member.side_effect = lambda arg: arg
        assert LinPacketType.is_initial_packet_type(value) is False
        mock_validate_member.assert_called_once_with(value)

    @pytest.mark.parametrize("value", [LinPacketType.FIRST_FRAME, LinPacketType.SINGLE_FRAME])
    @patch(f"{SCRIPT_LOCATION}.LinPacketType.validate_member")
    def test_is_initial_packet_type__true(self, mock_validate_member, value):
        mock_validate_member.side_effect = lambda arg: arg
        assert LinPacketType.is_initial_packet_type(value) is True
        mock_validate_member.assert_called_once_with(value)
