from unittest.mock import Mock, patch

import pytest

from uds.lin.packet.lin_packet import (
    BROADCAST_NAD,
    DEFAULT_FILLER_BYTE,
    AbstractLinPacketContainer,
    AbstractPacket,
    AddressingType,
    DiagnosticLinId,
    LinPacket,
    LinPacketType,
    ValueWarning,
)
from uds.lin.packet.nad import FUNCTIONAL_NAD, GO_TO_SLEEP_NAD
from uds.utilities import InconsistencyError

SCRIPT_LOCATION = "uds.lin.packet.lin_packet"


class TestLinPacket:
    """Unit tests for 'LinPacket' class."""

    def setup_method(self):
        self.mock_lin_packet = Mock(spec=LinPacket)
        # patching
        self._patcher_validate_addressing_type = patch(f"{SCRIPT_LOCATION}.AddressingType.validate_member")
        self.mock_validate_addressing_type = self._patcher_validate_addressing_type.start()
        self._patcher_validate_lin_id = patch(f"{SCRIPT_LOCATION}.DiagnosticLinId.validate_member")
        self.mock_validate_lin_id = self._patcher_validate_lin_id.start()
        self._patcher_validate_lin_packet_type = patch(f"{SCRIPT_LOCATION}.LinPacketType.validate_member")
        self.mock_validate_lin_packet_type = self._patcher_validate_lin_packet_type.start()
        self._patcher_validate_nibble = patch(f"{SCRIPT_LOCATION}.validate_nibble")
        self.mock_validate_nibble = self._patcher_validate_nibble.start()
        self._patcher_validate_raw_byte = patch(f"{SCRIPT_LOCATION}.validate_raw_byte")
        self.mock_validate_raw_byte = self._patcher_validate_raw_byte.start()
        self._patcher_validate_raw_bytes = patch(f"{SCRIPT_LOCATION}.validate_raw_bytes")
        self.mock_validate_raw_bytes = self._patcher_validate_raw_bytes.start()
        self._patcher_warn = patch(f"{SCRIPT_LOCATION}.warn")
        self.mock_warn = self._patcher_warn.start()

    def teardown_method(self):
        self._patcher_validate_addressing_type.stop()
        self._patcher_validate_lin_id.stop()
        self._patcher_validate_lin_packet_type.stop()
        self._patcher_validate_nibble.stop()
        self._patcher_validate_raw_byte.stop()
        self._patcher_validate_raw_bytes.stop()
        self._patcher_warn.stop()

    # inheritance

    def test_inheritance__abstract_lin_packet_container(self):
        assert issubclass(LinPacket, AbstractLinPacketContainer)

    def test_inheritance__abstract_packet(self):
        assert issubclass(LinPacket, AbstractPacket)

    # __init__

    @pytest.mark.parametrize(
        "packet_type, addressing_type, lin_id, nad, packet_type_specific_kwargs",
        [
            (Mock(), Mock(), Mock(), Mock(), {}),
            (
                LinPacketType.FIRST_FRAME,
                AddressingType.PHYSICAL,
                DiagnosticLinId.MASTER_REQUEST,
                0x12,
                {"data_length": 123, "payload": [0x12, 0x34, 0x56, 0x78, 0x89]},
            ),
        ],
    )
    def test_init(self, packet_type, addressing_type, lin_id, nad, packet_type_specific_kwargs):
        assert (
            LinPacket.__init__(
                self.mock_lin_packet,
                packet_type=packet_type,
                addressing_type=addressing_type,
                lin_id=lin_id,
                nad=nad,
                **packet_type_specific_kwargs,
            )
            is None
        )
        self.mock_lin_packet.set_addressing_information.assert_called_once_with(
            addressing_type=addressing_type, lin_id=lin_id, nad=nad
        )
        self.mock_lin_packet.set_packet_data.assert_called_once_with(
            packet_type=packet_type, **packet_type_specific_kwargs
        )

    # __str__

    @pytest.mark.parametrize(
        "payload, raw_frame_data",
        [
            (None, b"\x00\xff\xf1\xb9\x8a"),
            ([0xBE, 0xEF, 0xFF, 0x00], bytearray([0x50, 0x61, 0x72, 0x83, 0x94, 0xA5, 0xB6, 0xC7])),
        ],
    )
    def test_str(self, payload, raw_frame_data):
        self.mock_lin_packet.payload = payload
        self.mock_lin_packet.raw_frame_data = raw_frame_data
        output_str = LinPacket.__str__(self=self.mock_lin_packet)
        assert output_str.startswith("LinPacket(") and output_str.endswith(")")
        assert "payload=" in output_str
        assert "addressing_type=" in output_str
        assert "raw_frame_data=" in output_str
        assert "packet_type=" in output_str
        assert "lin_id=" in output_str

    # lin_id

    def test_lin_id__get(self):
        self.mock_lin_packet._LinPacket__lin_id = Mock()
        assert LinPacket.lin_id.fget(self.mock_lin_packet) == self.mock_lin_packet._LinPacket__lin_id

    # raw_frame_data

    @pytest.mark.parametrize(
        "nad, packet_data, raw_frame_data",
        [
            (0x01, b"\x02\x3e\x00\xff\xff\xff\xff", b"\x01\x02\x3e\x00\xff\xff\xff\xff"),
            (0xFE, b"\x10\x07\x12\x34\x56\x78\x9a", b"\xfe\x10\x07\x12\x34\x56\x78\x9a"),
        ],
    )
    def test_raw_frame_data__get(self, nad, packet_data, raw_frame_data):
        self.mock_lin_packet._LinPacket__nad = nad
        self.mock_lin_packet._LinPacket__packet_data = packet_data
        assert LinPacket.raw_frame_data.fget(self.mock_lin_packet) == raw_frame_data

    # addressing_type

    def test_addressing_type__get(self):
        self.mock_lin_packet._LinPacket__addressing_type = Mock()
        assert LinPacket.addressing_type.fget(self.mock_lin_packet) == self.mock_lin_packet._LinPacket__addressing_type

    # set_addressing_information

    @pytest.mark.parametrize(
        "addressing_type, lin_id, nad",
        [
            (Mock(), Mock(), Mock()),
            (AddressingType.PHYSICAL, DiagnosticLinId.MASTER_REQUEST, 0x01),
            (AddressingType.FUNCTIONAL, DiagnosticLinId.MASTER_REQUEST, FUNCTIONAL_NAD),
        ],
    )
    def test_set_addressing_information(self, addressing_type, lin_id, nad):
        assert (
            LinPacket.set_addressing_information(
                self.mock_lin_packet, addressing_type=addressing_type, lin_id=lin_id, nad=nad
            )
            is None
        )
        assert self.mock_lin_packet._LinPacket__lin_id == self.mock_validate_lin_id.return_value
        assert self.mock_lin_packet._LinPacket__addressing_type == self.mock_validate_addressing_type.return_value
        assert self.mock_lin_packet._LinPacket__nad == nad
        self.mock_lin_packet.validate_nad.assert_called_once_with(nad=nad, addressing_type=addressing_type)
        self.mock_validate_addressing_type.assert_called_once_with(addressing_type)
        self.mock_validate_lin_id.assert_called_once_with(lin_id)
        self.mock_warn.assert_not_called()

    @pytest.mark.parametrize("addressing_type", list(AddressingType))
    def test_set_addressing_information__broadcast(self, addressing_type):
        assert (
            LinPacket.set_addressing_information(
                self.mock_lin_packet,
                addressing_type=addressing_type,
                lin_id=DiagnosticLinId.MASTER_REQUEST,
                nad=BROADCAST_NAD,
            )
            is None
        )
        assert self.mock_lin_packet._LinPacket__nad == BROADCAST_NAD
        self.mock_warn.assert_called_once()
        assert self.mock_warn.call_args.kwargs["category"] == ValueWarning

    # set_packet_data

    @pytest.mark.parametrize(
        "packet_params",
        [
            {"filler_byte": Mock(), "payload": Mock()},
            {"payload": [0xFF]},
        ],
    )
    def test_set_packet_data__single_frame(self, packet_params):
        mock_create_data = self.mock_lin_packet._LinPacket__create_single_frame_data
        assert (
            LinPacket.set_packet_data(self.mock_lin_packet, packet_type=LinPacketType.SINGLE_FRAME, **packet_params)
            is None
        )
        assert self.mock_lin_packet._LinPacket__packet_data == mock_create_data.return_value
        mock_create_data.assert_called_once_with(**packet_params)
        self.mock_validate_lin_packet_type.assert_called_once_with(LinPacketType.SINGLE_FRAME)

    @pytest.mark.parametrize(
        "packet_params",
        [
            {"data_length": Mock(), "payload": Mock()},
            {"data_length": 0x123, "payload": [0x22, 0x12, 0x34, 0x56, 0x78]},
        ],
    )
    def test_set_packet_data__first_frame(self, packet_params):
        mock_create_data = self.mock_lin_packet._LinPacket__create_first_frame_data
        assert (
            LinPacket.set_packet_data(self.mock_lin_packet, packet_type=LinPacketType.FIRST_FRAME, **packet_params)
            is None
        )
        assert self.mock_lin_packet._LinPacket__packet_data == mock_create_data.return_value
        mock_create_data.assert_called_once_with(**packet_params)
        self.mock_validate_lin_packet_type.assert_called_once_with(LinPacketType.FIRST_FRAME)

    @pytest.mark.parametrize(
        "packet_params",
        [
            {"filler_byte": Mock(), "payload": Mock(), "sequence_number": Mock()},
            {"payload": [0xFF], "sequence_number": 0xF},
        ],
    )
    def test_set_packet_data__consecutive_frame(self, packet_params):
        mock_create_data = self.mock_lin_packet._LinPacket__create_consecutive_frame_data
        assert (
            LinPacket.set_packet_data(
                self.mock_lin_packet, packet_type=LinPacketType.CONSECUTIVE_FRAME, **packet_params
            )
            is None
        )
        assert self.mock_lin_packet._LinPacket__packet_data == mock_create_data.return_value
        mock_create_data.assert_called_once_with(**packet_params)
        self.mock_validate_lin_packet_type.assert_called_once_with(LinPacketType.CONSECUTIVE_FRAME)

    def test_set_packet_data__not_implemented(self):
        mock_packet_type = Mock()
        with pytest.raises(NotImplementedError):
            LinPacket.set_packet_data(self.mock_lin_packet, packet_type=mock_packet_type)
        self.mock_validate_lin_packet_type.assert_called_once_with(mock_packet_type)

    # __create_single_frame_data

    @pytest.mark.parametrize("payload", [[], range(7)])
    def test_create_single_frame_data__value_error(self, payload):
        with pytest.raises(ValueError):
            LinPacket._LinPacket__create_single_frame_data(payload=payload)
        self.mock_validate_raw_bytes.assert_called_once_with(payload, allow_empty=True)

    def test_create_single_frame_data__mandatory_args(self):
        payload = [0x3E]
        assert LinPacket._LinPacket__create_single_frame_data(payload=payload) == bytes(
            [0x01, 0x3E] + [DEFAULT_FILLER_BYTE] * 5
        )
        self.mock_validate_raw_byte.assert_called_once_with(DEFAULT_FILLER_BYTE)
        self.mock_validate_raw_bytes.assert_called_once_with(payload, allow_empty=True)

    @pytest.mark.parametrize(
        "payload, filler_byte, packet_data",
        [
            ((0x3E, 0x00), 0xAA, b"\x02\x3e\x00\xaa\xaa\xaa\xaa"),
            (b"\x12\x34\x56\x78\x9a\xbc", 0x00, b"\x06\x12\x34\x56\x78\x9a\xbc"),
        ],
    )
    def test_create_single_frame_data__all_args(self, payload, filler_byte, packet_data):
        assert LinPacket._LinPacket__create_single_frame_data(payload=payload, filler_byte=filler_byte) == packet_data
        self.mock_validate_raw_byte.assert_called_once_with(filler_byte)
        self.mock_validate_raw_bytes.assert_called_once_with(payload, allow_empty=True)

    # __create_first_frame_data

    @pytest.mark.parametrize("data_length", [None, 8.0, "8"])
    def test_create_first_frame_data__type_error(self, data_length):
        with pytest.raises(TypeError):
            LinPacket._LinPacket__create_first_frame_data(payload=range(5), data_length=data_length)

    @pytest.mark.parametrize("data_length", [-1, 6, 0x1000])
    def test_create_first_frame_data__value_error__data_length(self, data_length):
        with pytest.raises(ValueError):
            LinPacket._LinPacket__create_first_frame_data(payload=range(5), data_length=data_length)

    @pytest.mark.parametrize("payload", [range(4), range(6)])
    def test_create_first_frame_data__value_error__payload(self, payload):
        with pytest.raises(ValueError):
            LinPacket._LinPacket__create_first_frame_data(payload=payload, data_length=8)
        self.mock_validate_raw_bytes.assert_called_once_with(payload)

    @pytest.mark.parametrize(
        "payload, data_length, packet_data",
        [
            ((0x12, 0x34, 0x56, 0x78, 0x9A), 7, b"\x10\x07\x12\x34\x56\x78\x9a"),
            (b"\x22\x12\x34\x56\x78", 0xABC, b"\x1a\xbc\x22\x12\x34\x56\x78"),
            ([0xFF, 0x00, 0xFF, 0x00, 0xFF], 0xFFF, b"\x1f\xff\xff\x00\xff\x00\xff"),
        ],
    )
    def test_create_first_frame_data__valid(self, payload, data_length, packet_data):
        assert LinPacket._LinPacket__create_first_frame_data(payload=payload, data_length=data_length) == packet_data
        self.mock_validate_raw_bytes.assert_called_once_with(payload)

    # __create_consecutive_frame_data

    def test_create_consecutive_frame_data__value_error(self):
        payload = range(7)
        with pytest.raises(ValueError):
            LinPacket._LinPacket__create_consecutive_frame_data(payload=payload, sequence_number=1)
        self.mock_validate_raw_bytes.assert_called_once_with(payload)

    def test_create_consecutive_frame_data__mandatory_args(self):
        payload = [0x9A]
        assert LinPacket._LinPacket__create_consecutive_frame_data(payload=payload, sequence_number=0) == bytes(
            [0x20, 0x9A] + [DEFAULT_FILLER_BYTE] * 5
        )
        self.mock_validate_nibble.assert_called_once_with(0)
        self.mock_validate_raw_byte.assert_called_once_with(DEFAULT_FILLER_BYTE)
        self.mock_validate_raw_bytes.assert_called_once_with(payload)

    @pytest.mark.parametrize(
        "payload, sequence_number, filler_byte, packet_data",
        [
            ((0x3E, 0x00), 1, 0xAA, b"\x21\x3e\x00\xaa\xaa\xaa\xaa"),
            (b"\x12\x34\x56\x78\x9a\xbc", 0xF, 0x00, b"\x2f\x12\x34\x56\x78\x9a\xbc"),
        ],
    )
    def test_create_consecutive_frame_data__all_args(self, payload, sequence_number, filler_byte, packet_data):
        assert (
            LinPacket._LinPacket__create_consecutive_frame_data(
                payload=payload, sequence_number=sequence_number, filler_byte=filler_byte
            )
            == packet_data
        )
        self.mock_validate_nibble.assert_called_once_with(sequence_number)
        self.mock_validate_raw_byte.assert_called_once_with(filler_byte)
        self.mock_validate_raw_bytes.assert_called_once_with(payload)


@pytest.mark.integration
class TestLinPacketIntegration:
    """Integration tests for `LinPacket` class."""

    # __init__

    @pytest.mark.parametrize(
        "init_kwargs, expected_attribute_values",
        [
            # SF
            (
                {
                    "packet_type": LinPacketType.SINGLE_FRAME,
                    "addressing_type": AddressingType.FUNCTIONAL,
                    "lin_id": DiagnosticLinId.MASTER_REQUEST,
                    "nad": FUNCTIONAL_NAD,
                    "payload": b"\x3e\x80",
                },
                {
                    "raw_frame_data": b"\x7e\x02\x3e\x80\xff\xff\xff\xff",
                    "addressing_type": AddressingType.FUNCTIONAL,
                    "packet_type": LinPacketType.SINGLE_FRAME,
                    "lin_id": DiagnosticLinId.MASTER_REQUEST,
                    "lin_pid": 0x3C,
                    "nad": FUNCTIONAL_NAD,
                    "payload": b"\x3e\x80",
                    "data_length": 2,
                    "sequence_number": None,
                },
            ),
            # FF
            (
                {
                    "packet_type": LinPacketType.FIRST_FRAME,
                    "addressing_type": AddressingType.PHYSICAL,
                    "lin_id": 0x3D,
                    "nad": 0x01,
                    "payload": [0x62, 0x12, 0x34, 0x56, 0x78],
                    "data_length": 0xFED,
                },
                {
                    "raw_frame_data": b"\x01\x1f\xed\x62\x12\x34\x56\x78",
                    "addressing_type": AddressingType.PHYSICAL,
                    "packet_type": LinPacketType.FIRST_FRAME,
                    "lin_id": DiagnosticLinId.SLAVE_RESPONSE,
                    "lin_pid": 0x7D,
                    "nad": 0x01,
                    "payload": b"\x62\x12\x34\x56\x78",
                    "data_length": 0xFED,
                    "sequence_number": None,
                },
            ),
            # CF
            (
                {
                    "packet_type": LinPacketType.CONSECUTIVE_FRAME,
                    "addressing_type": AddressingType.PHYSICAL,
                    "lin_id": DiagnosticLinId.SLAVE_RESPONSE,
                    "nad": 0x7D,
                    "payload": (0x9A, 0xBC),
                    "sequence_number": 0xE,
                    "filler_byte": 0x55,
                },
                {
                    "raw_frame_data": b"\x7d\x2e\x9a\xbc\x55\x55\x55\x55",
                    "addressing_type": AddressingType.PHYSICAL,
                    "packet_type": LinPacketType.CONSECUTIVE_FRAME,
                    "lin_id": DiagnosticLinId.SLAVE_RESPONSE,
                    "lin_pid": 0x7D,
                    "nad": 0x7D,
                    "payload": b"\x9a\xbc\x55\x55\x55\x55",
                    "data_length": None,
                    "sequence_number": 0xE,
                },
            ),
        ],
    )
    def test_init__valid(self, init_kwargs, expected_attribute_values):
        packet = LinPacket(**init_kwargs)
        for attr_name, attr_value in expected_attribute_values.items():
            assert getattr(packet, attr_name) == attr_value

    @pytest.mark.parametrize("addressing_type", list(AddressingType))
    def test_init__broadcast(self, addressing_type):
        with pytest.warns(ValueWarning):
            packet = LinPacket(
                packet_type=LinPacketType.SINGLE_FRAME,
                addressing_type=addressing_type,
                lin_id=DiagnosticLinId.MASTER_REQUEST,
                nad=BROADCAST_NAD,
                payload=[0x3E, 0x00],
            )
        assert packet.nad == BROADCAST_NAD
        assert packet.addressing_type == addressing_type

    @pytest.mark.parametrize(
        "changed_kwargs, error",
        [
            ({"nad": GO_TO_SLEEP_NAD}, ValueError),
            ({"nad": 0x100}, ValueError),
            ({"nad": FUNCTIONAL_NAD}, InconsistencyError),
            ({"nad": 0x01, "addressing_type": AddressingType.FUNCTIONAL}, InconsistencyError),
            ({"lin_id": 0x7D}, ValueError),
            ({"addressing_type": "unknown"}, ValueError),
            ({"packet_type": 3}, ValueError),
            ({"payload": []}, ValueError),
            ({"payload": [0x00] * 7}, ValueError),
            ({"filler_byte": 0x100}, ValueError),
            ({"packet_type": LinPacketType.CONSECUTIVE_FRAME, "sequence_number": 0x10}, ValueError),
            ({"packet_type": LinPacketType.CONSECUTIVE_FRAME, "sequence_number": 1, "payload": []}, ValueError),
        ],
    )
    def test_init__error(self, changed_kwargs, error):
        kwargs = {
            "packet_type": LinPacketType.SINGLE_FRAME,
            "addressing_type": AddressingType.PHYSICAL,
            "lin_id": DiagnosticLinId.MASTER_REQUEST,
            "nad": 0x01,
            "payload": [0x3E, 0x00],
        }
        kwargs.update(changed_kwargs)
        with pytest.raises(error):
            LinPacket(**kwargs)

    # set_addressing_information, set_packet_data

    def test_change_values(self):
        packet = LinPacket(
            packet_type=LinPacketType.SINGLE_FRAME,
            addressing_type=AddressingType.PHYSICAL,
            lin_id=DiagnosticLinId.MASTER_REQUEST,
            nad=0x01,
            payload=[0x3E, 0x00],
        )
        packet.set_addressing_information(
            addressing_type=AddressingType.FUNCTIONAL, lin_id=DiagnosticLinId.MASTER_REQUEST, nad=FUNCTIONAL_NAD
        )
        assert packet.addressing_type == AddressingType.FUNCTIONAL
        assert packet.raw_frame_data == b"\x7e\x02\x3e\x00\xff\xff\xff\xff"
        packet.set_packet_data(packet_type=LinPacketType.SINGLE_FRAME, payload=[0x10, 0x03, 0x01], filler_byte=0xCC)
        assert packet.addressing_type == AddressingType.FUNCTIONAL
        assert packet.raw_frame_data == b"\x7e\x03\x10\x03\x01\xcc\xcc\xcc"
