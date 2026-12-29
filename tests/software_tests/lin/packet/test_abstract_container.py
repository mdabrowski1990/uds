from unittest.mock import Mock, patch

import pytest

from uds.lin.packet.abstract_container import (
    FUNCTIONAL_NAD,
    GO_TO_SLEEP_NAD,
    MAX_PHYSICAL_NAD,
    MIN_PHYSICAL_NAD,
    AbstractLinPacketContainer,
    AddressingType,
    DiagnosticLinId,
    InconsistencyError,
    LinPacketType,
)
from uds.lin.packet.nad import BROADCAST_NAD
from uds.packet import AbstractPacketContainer

SCRIPT_LOCATION = "uds.lin.packet.abstract_container"


class TestAbstractLinPacketContainer:
    """Unit tests for 'AbstractLinPacketContainer' class."""

    def setup_method(self):
        self.mock_lin_packet_container = Mock(spec=AbstractLinPacketContainer)
        mock_lin_packet_type_class = Mock(
            SINGLE_FRAME=LinPacketType.SINGLE_FRAME,
            FIRST_FRAME=LinPacketType.FIRST_FRAME,
            CONSECUTIVE_FRAME=LinPacketType.CONSECUTIVE_FRAME,
        )
        # patching
        self._patcher_lin_packet_type_class = patch(f"{SCRIPT_LOCATION}.LinPacketType", mock_lin_packet_type_class)
        self.mock_lin_packet_type_class = self._patcher_lin_packet_type_class.start()
        self._patcher_validate_raw_byte = patch(f"{SCRIPT_LOCATION}.validate_raw_byte")
        self.mock_validate_raw_byte = self._patcher_validate_raw_byte.start()
        self._patcher_validate_addressing_type = patch(f"{SCRIPT_LOCATION}.AddressingType.validate_member")
        self.mock_validate_addressing_type = self._patcher_validate_addressing_type.start()

    def teardown_method(self):
        self._patcher_lin_packet_type_class.stop()
        self._patcher_validate_raw_byte.stop()
        self._patcher_validate_addressing_type.stop()

    # inheritance

    def test_inheritance__abstract_packet_container(self):
        assert issubclass(AbstractLinPacketContainer, AbstractPacketContainer)

    # lin_pid

    @pytest.mark.parametrize(
        "lin_id, lin_pid",
        [
            (DiagnosticLinId.MASTER_REQUEST, 0x3C),
            (DiagnosticLinId.SLAVE_RESPONSE, 0x7D),
        ],
    )
    def test_lin_pid__get(self, lin_id, lin_pid):
        self.mock_lin_packet_container.lin_id = lin_id
        assert AbstractLinPacketContainer.lin_pid.fget(self.mock_lin_packet_container) == lin_pid

    @pytest.mark.parametrize("lin_id", [Mock(), 0x00, 0x7D])
    def test_lin_pid__get__value_error(self, lin_id):
        self.mock_lin_packet_container.lin_id = lin_id
        with pytest.raises(ValueError):
            AbstractLinPacketContainer.lin_pid.fget(self.mock_lin_packet_container)

    # nad

    @pytest.mark.parametrize("raw_frame_data", [b"\x12\x34\x56\x78\x9a\xbc\xde\xf0", range(0x7F, 0x87)])
    def test_nad__get(self, raw_frame_data):
        self.mock_lin_packet_container.raw_frame_data = raw_frame_data
        assert AbstractLinPacketContainer.nad.fget(self.mock_lin_packet_container) == raw_frame_data[0]

    # packet_type

    @pytest.mark.parametrize(
        "raw_frame_data, n_pci",
        [
            (b"\x12\x06\x56\x78\x9a\xbc\xde\xf0", 0),
            (b"\x34\x1f\x56\x78\x9a\xbc\xde\xf0", 1),
            (b"\x56\xf2\x56\x78\x9a\xbc\xde\xf0", 0xF),
        ],
    )
    def test_packet_type__get(self, raw_frame_data, n_pci):
        self.mock_lin_packet_container.raw_frame_data = raw_frame_data
        assert (
            AbstractLinPacketContainer.packet_type.fget(self.mock_lin_packet_container)
            == self.mock_lin_packet_type_class.return_value
        )
        self.mock_lin_packet_type_class.assert_called_once_with(n_pci)

    # data_length

    @pytest.mark.parametrize(
        "packet_type, raw_frame_data, data_length",
        [
            (LinPacketType.SINGLE_FRAME, b"\x12\x01\x3e\xff\xff\xff\xff\xff", 1),
            (LinPacketType.SINGLE_FRAME, b"\x12\x06\x12\x34\x56\x78\x9a\xbc", 6),
            (LinPacketType.FIRST_FRAME, b"\x12\x10\x07\x34\x56\x78\x9a\xbc", 7),
            (LinPacketType.FIRST_FRAME, b"\x12\x1a\xbc\x34\x56\x78\x9a\xbc", 0xABC),
            (LinPacketType.FIRST_FRAME, b"\x12\x1f\xff\x34\x56\x78\x9a\xbc", 0xFFF),
        ],
    )
    def test_data_length__get(self, packet_type, raw_frame_data, data_length):
        self.mock_lin_packet_container.packet_type = packet_type
        self.mock_lin_packet_container.raw_frame_data = raw_frame_data
        assert AbstractLinPacketContainer.data_length.fget(self.mock_lin_packet_container) == data_length

    def test_data_length__get__none(self):
        self.mock_lin_packet_container.packet_type = LinPacketType.CONSECUTIVE_FRAME
        assert AbstractLinPacketContainer.data_length.fget(self.mock_lin_packet_container) is None

    def test_data_length__get__not_implemented(self):
        self.mock_lin_packet_container.packet_type = Mock()
        with pytest.raises(NotImplementedError):
            AbstractLinPacketContainer.data_length.fget(self.mock_lin_packet_container)

    # sequence_number

    @pytest.mark.parametrize(
        "raw_frame_data, sequence_number",
        [
            (b"\x12\x20\x3e\xff\xff\xff\xff\xff", 0),
            (b"\x12\x2f\x12\x34\x56\x78\x9a\xbc", 0xF),
        ],
    )
    def test_sequence_number__get(self, raw_frame_data, sequence_number):
        self.mock_lin_packet_container.packet_type = LinPacketType.CONSECUTIVE_FRAME
        self.mock_lin_packet_container.raw_frame_data = raw_frame_data
        assert AbstractLinPacketContainer.sequence_number.fget(self.mock_lin_packet_container) == sequence_number

    @pytest.mark.parametrize("packet_type", [Mock(), LinPacketType.SINGLE_FRAME, LinPacketType.FIRST_FRAME])
    def test_sequence_number__get__none(self, packet_type):
        self.mock_lin_packet_container.packet_type = packet_type
        assert AbstractLinPacketContainer.sequence_number.fget(self.mock_lin_packet_container) is None

    # payload

    @pytest.mark.parametrize(
        "packet_type, raw_frame_data, data_length, payload",
        [
            (LinPacketType.SINGLE_FRAME, b"\x12\x01\x3e\xff\xff\xff\xff\xff", 1, b"\x3e"),
            (
                LinPacketType.SINGLE_FRAME,
                bytearray(b"\x12\x06\x12\x34\x56\x78\x9a\xbc"),
                6,
                b"\x12\x34\x56\x78\x9a\xbc",
            ),
            (LinPacketType.FIRST_FRAME, bytearray(b"\x12\x1a\xbc\x34\x56\x78\x9a\xbc"), 0xABC, b"\x34\x56\x78\x9a\xbc"),
            (LinPacketType.CONSECUTIVE_FRAME, b"\x12\x2f\x12\x34\x56\xff\xff\xff", None, b"\x12\x34\x56\xff\xff\xff"),
        ],
    )
    def test_payload__get(self, packet_type, raw_frame_data, data_length, payload):
        self.mock_lin_packet_container.packet_type = packet_type
        self.mock_lin_packet_container.raw_frame_data = raw_frame_data
        self.mock_lin_packet_container.data_length = data_length
        output = AbstractLinPacketContainer.payload.fget(self.mock_lin_packet_container)
        assert isinstance(output, bytes)
        assert output == payload

    def test_payload__get__not_implemented(self):
        self.mock_lin_packet_container.packet_type = Mock()
        with pytest.raises(NotImplementedError):
            AbstractLinPacketContainer.payload.fget(self.mock_lin_packet_container)

    # validate_nad

    @pytest.mark.parametrize("addressing_type", list(AddressingType))
    def test_validate_nad__value_error(self, addressing_type):
        with pytest.raises(ValueError):
            AbstractLinPacketContainer.validate_nad(nad=GO_TO_SLEEP_NAD, addressing_type=addressing_type)
        self.mock_validate_raw_byte.assert_called_once_with(GO_TO_SLEEP_NAD)
        self.mock_validate_addressing_type.assert_called_once_with(addressing_type)

    @pytest.mark.parametrize(
        "nad, addressing_type",
        [
            (FUNCTIONAL_NAD, AddressingType.PHYSICAL),
            (MIN_PHYSICAL_NAD, AddressingType.FUNCTIONAL),
            (0x3C, AddressingType.FUNCTIONAL),
            (MAX_PHYSICAL_NAD, AddressingType.FUNCTIONAL),
        ],
    )
    def test_validate_nad__inconsistency_error(self, nad, addressing_type):
        with pytest.raises(InconsistencyError):
            AbstractLinPacketContainer.validate_nad(nad=nad, addressing_type=addressing_type)
        self.mock_validate_raw_byte.assert_called_once_with(nad)
        self.mock_validate_addressing_type.assert_called_once_with(addressing_type)

    @pytest.mark.parametrize(
        "nad, addressing_type",
        [
            (MIN_PHYSICAL_NAD, AddressingType.PHYSICAL),
            (MAX_PHYSICAL_NAD, AddressingType.PHYSICAL),
            (FUNCTIONAL_NAD, AddressingType.FUNCTIONAL),
            (BROADCAST_NAD, AddressingType.PHYSICAL),
            (BROADCAST_NAD, AddressingType.FUNCTIONAL),
            (0x80, AddressingType.PHYSICAL),
            (0x80, AddressingType.FUNCTIONAL),
            (0xFF, AddressingType.PHYSICAL),
            (0xFF, AddressingType.FUNCTIONAL),
        ],
    )
    def test_validate_nad__valid(self, nad, addressing_type):
        assert AbstractLinPacketContainer.validate_nad(nad=nad, addressing_type=addressing_type) is None
        self.mock_validate_raw_byte.assert_called_once_with(nad)
        self.mock_validate_addressing_type.assert_called_once_with(addressing_type)
