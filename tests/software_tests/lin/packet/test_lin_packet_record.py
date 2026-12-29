from time import perf_counter, time
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from uds.lin.packet.lin_packet_record import (
    DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER,
    MAX_FF_DL,
    MAX_SF_DL,
    MIN_FF_DL,
    MIN_SF_DL,
    AbstractLinPacketContainer,
    AbstractPacketRecord,
    AddressingType,
    DiagnosticLinId,
    InconsistencyError,
    LinPacketRecord,
    LinPacketType,
    ReassignmentError,
    TransmissionDirection,
    datetime,
)
from uds.lin.packet.nad import BROADCAST_NAD, FUNCTIONAL_NAD, GO_TO_SLEEP_NAD

SCRIPT_LOCATION = "uds.lin.packet.lin_packet_record"


class TestLinPacketRecord:
    """Unit tests for `LinPacketRecord` class."""

    def setup_method(self):
        self.mock_lin_packet_record = Mock(spec=LinPacketRecord)
        # patching
        self._patcher_abstract_packet_record_init = patch(f"{SCRIPT_LOCATION}.AbstractPacketRecord.__init__")
        self.mock_abstract_packet_record_init = self._patcher_abstract_packet_record_init.start()
        self._patcher_addressing_type = patch(f"{SCRIPT_LOCATION}.AddressingType")
        self.mock_addressing_type = self._patcher_addressing_type.start()
        self._patcher_diagnostic_lin_id = patch(f"{SCRIPT_LOCATION}.DiagnosticLinId")
        self.mock_diagnostic_lin_id = self._patcher_diagnostic_lin_id.start()
        self._patcher_validate_lin_packet_type = patch(f"{SCRIPT_LOCATION}.LinPacketType.validate_member")
        self.mock_validate_lin_packet_type = self._patcher_validate_lin_packet_type.start()

    def teardown_method(self):
        self._patcher_abstract_packet_record_init.stop()
        self._patcher_addressing_type.stop()
        self._patcher_diagnostic_lin_id.stop()
        self._patcher_validate_lin_packet_type.stop()

    # inheritance

    def test_inheritance__abstract_lin_packet_container(self):
        assert issubclass(LinPacketRecord, AbstractLinPacketContainer)

    def test_inheritance__abstract_packet_record(self):
        assert issubclass(LinPacketRecord, AbstractPacketRecord)

    # __init__

    @pytest.mark.parametrize(
        "frame, direction, addressing_type, transmission_time, transmission_timestamp, transmission_native_timestamp",
        [
            (Mock(), Mock(), Mock(), Mock(), Mock(), Mock()),
            (
                Mock(),
                TransmissionDirection.RECEIVED,
                AddressingType.FUNCTIONAL,
                Mock(spec=datetime),
                Mock(spec=float),
                None,
            ),
        ],
    )
    def test_init(
        self,
        frame,
        direction,
        addressing_type,
        transmission_time,
        transmission_timestamp,
        transmission_native_timestamp,
    ):
        assert (
            LinPacketRecord.__init__(
                self=self.mock_lin_packet_record,
                frame=frame,
                addressing_type=addressing_type,
                direction=direction,
                transmission_time=transmission_time,
                transmission_timestamp=transmission_timestamp,
                transmission_native_timestamp=transmission_native_timestamp,
            )
            is None
        )
        assert self.mock_lin_packet_record.addressing_type == addressing_type
        self.mock_abstract_packet_record_init.assert_called_once_with(
            frame=frame,
            direction=direction,
            transmission_time=transmission_time,
            transmission_timestamp=transmission_timestamp,
            transmission_native_timestamp=transmission_native_timestamp,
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
        self.mock_lin_packet_record.payload = payload
        self.mock_lin_packet_record.raw_frame_data = raw_frame_data
        output_str = LinPacketRecord.__str__(self=self.mock_lin_packet_record)
        assert output_str.startswith("LinPacketRecord(") and output_str.endswith(")")
        assert "payload=" in output_str
        assert "addressing_type=" in output_str
        assert "raw_frame_data=" in output_str
        assert "packet_type=" in output_str
        assert "lin_id=" in output_str
        assert "direction=" in output_str
        assert "transmission_time=" in output_str
        assert "transmission_timestamp=" in output_str
        assert "transmission_native_timestamp=" in output_str

    # lin_id

    def test_lin_id__get(self):
        self.mock_lin_packet_record.frame = Mock()
        assert LinPacketRecord.lin_id.fget(self.mock_lin_packet_record) == self.mock_diagnostic_lin_id.return_value
        self.mock_diagnostic_lin_id.assert_called_once_with(self.mock_lin_packet_record.frame.lin_id)

    # raw_frame_data

    @pytest.mark.parametrize("raw_frame_data", [b"raw data", range(8), [0xFF] * 8])
    def test_raw_frame_data__get(self, raw_frame_data):
        self.mock_lin_packet_record.frame = Mock(data=raw_frame_data)
        assert LinPacketRecord.raw_frame_data.fget(self.mock_lin_packet_record) == bytes(raw_frame_data)

    # addressing_type

    def test_addressing_type__get(self):
        self.mock_lin_packet_record._LinPacketRecord__addressing_type = Mock()
        assert (
            LinPacketRecord.addressing_type.fget(self.mock_lin_packet_record)
            == self.mock_lin_packet_record._LinPacketRecord__addressing_type
        )

    def test_addressing_type__set__reassignment_error(self):
        self.mock_lin_packet_record._LinPacketRecord__addressing_type = Mock()
        with pytest.raises(ReassignmentError):
            LinPacketRecord.addressing_type.fset(self.mock_lin_packet_record, Mock())

    @pytest.mark.parametrize("value", [Mock(), AddressingType.PHYSICAL])
    def test_addressing_type__set__valid(self, value):
        assert LinPacketRecord.addressing_type.fset(self.mock_lin_packet_record, value) is None
        assert (
            self.mock_lin_packet_record._LinPacketRecord__addressing_type
            == self.mock_addressing_type.validate_member.return_value
        )
        self.mock_addressing_type.validate_member.assert_called_once_with(value)

    # _validate_frame

    @pytest.mark.parametrize("frame", [None, Mock(), object()])
    def test_validate_frame(self, frame):
        assert LinPacketRecord._validate_frame(frame) is None

    # _validate_attributes

    @pytest.mark.parametrize("bytes_number", [0, 7, 9])
    def test_validate_attributes__value_error(self, bytes_number):
        self.mock_lin_packet_record.raw_frame_data = bytes(bytes_number)
        with pytest.raises(ValueError):
            LinPacketRecord._validate_attributes(self.mock_lin_packet_record)

    @pytest.mark.parametrize(
        "packet_type, min_value, max_value",
        [
            (LinPacketType.SINGLE_FRAME, MIN_SF_DL, MAX_SF_DL),
            (LinPacketType.FIRST_FRAME, MIN_FF_DL, MAX_FF_DL),
        ],
    )
    def test_validate_attributes__with_data_length(self, packet_type, min_value, max_value):
        self.mock_lin_packet_record.raw_frame_data = bytes(DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER)
        self.mock_validate_lin_packet_type.return_value = packet_type
        assert LinPacketRecord._validate_attributes(self.mock_lin_packet_record) is None
        self.mock_diagnostic_lin_id.validate_member.assert_called_once_with(self.mock_lin_packet_record.lin_id)
        self.mock_lin_packet_record.validate_nad.assert_called_once_with(
            nad=self.mock_lin_packet_record.nad, addressing_type=self.mock_lin_packet_record.addressing_type
        )
        self.mock_validate_lin_packet_type.assert_called_once_with(self.mock_lin_packet_record.packet_type)
        self.mock_lin_packet_record._LinPacketRecord__validate_data_length.assert_called_once_with(
            min_value=min_value, max_value=max_value
        )

    def test_validate_attributes__without_data_length(self):
        self.mock_lin_packet_record.raw_frame_data = bytes(DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER)
        self.mock_validate_lin_packet_type.return_value = LinPacketType.CONSECUTIVE_FRAME
        assert LinPacketRecord._validate_attributes(self.mock_lin_packet_record) is None
        self.mock_diagnostic_lin_id.validate_member.assert_called_once_with(self.mock_lin_packet_record.lin_id)
        self.mock_lin_packet_record.validate_nad.assert_called_once_with(
            nad=self.mock_lin_packet_record.nad, addressing_type=self.mock_lin_packet_record.addressing_type
        )
        self.mock_validate_lin_packet_type.assert_called_once_with(self.mock_lin_packet_record.packet_type)
        self.mock_lin_packet_record._LinPacketRecord__validate_data_length.assert_not_called()

    # __validate_data_length

    @pytest.mark.parametrize("data_length, min_value, max_value", [(0, 1, 6), (7, 1, 6), (6, 7, 0xFFF)])
    def test_validate_data_length__inconsistency_error(self, data_length, min_value, max_value):
        self.mock_lin_packet_record.data_length = data_length
        with pytest.raises(InconsistencyError):
            LinPacketRecord._LinPacketRecord__validate_data_length(
                self.mock_lin_packet_record, min_value=min_value, max_value=max_value
            )

    @pytest.mark.parametrize("data_length, min_value, max_value", [(1, 1, 6), (6, 1, 6), (0xFFF, 7, 0xFFF)])
    def test_validate_data_length__valid(self, data_length, min_value, max_value):
        self.mock_lin_packet_record.data_length = data_length
        assert (
            LinPacketRecord._LinPacketRecord__validate_data_length(
                self.mock_lin_packet_record, min_value=min_value, max_value=max_value
            )
            is None
        )


@pytest.mark.integration
class TestLinPacketRecordIntegration:
    """Integration tests for `LinPacketRecord` class."""

    @pytest.mark.parametrize(
        "kwargs, expected_attribute_values",
        [
            # SF
            (
                {
                    "frame": SimpleNamespace(lin_id=0x3C, data=[0x7E, 0x02, 0x3E, 0x80, 0xFF, 0xFF, 0xFF, 0xFF]),
                    "direction": TransmissionDirection.TRANSMITTED,
                    "addressing_type": AddressingType.FUNCTIONAL,
                    "transmission_time": datetime.now(),
                    "transmission_timestamp": perf_counter(),
                    "transmission_native_timestamp": 123.456,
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
                    "direction": TransmissionDirection.TRANSMITTED,
                },
            ),
            # FF
            (
                {
                    "frame": SimpleNamespace(lin_id=0x3D, data=b"\x01\x10\x07\x62\x12\x34\x56\x78"),
                    "direction": TransmissionDirection.RECEIVED,
                    "addressing_type": AddressingType.PHYSICAL,
                    "transmission_time": datetime.now(),
                    "transmission_timestamp": perf_counter(),
                    "transmission_native_timestamp": time(),
                },
                {
                    "raw_frame_data": b"\x01\x10\x07\x62\x12\x34\x56\x78",
                    "addressing_type": AddressingType.PHYSICAL,
                    "packet_type": LinPacketType.FIRST_FRAME,
                    "lin_id": DiagnosticLinId.SLAVE_RESPONSE,
                    "lin_pid": 0x7D,
                    "nad": 0x01,
                    "payload": b"\x62\x12\x34\x56\x78",
                    "data_length": 7,
                    "sequence_number": None,
                    "direction": TransmissionDirection.RECEIVED,
                },
            ),
            # CF
            (
                {
                    "frame": SimpleNamespace(lin_id=0x3D, data=b"\x01\x21\x9a\xbc\xff\xff\xff\xff"),
                    "direction": TransmissionDirection.RECEIVED,
                    "addressing_type": AddressingType.PHYSICAL,
                    "transmission_time": datetime.now(),
                    "transmission_timestamp": perf_counter(),
                    "transmission_native_timestamp": None,
                },
                {
                    "raw_frame_data": b"\x01\x21\x9a\xbc\xff\xff\xff\xff",
                    "addressing_type": AddressingType.PHYSICAL,
                    "packet_type": LinPacketType.CONSECUTIVE_FRAME,
                    "lin_id": DiagnosticLinId.SLAVE_RESPONSE,
                    "lin_pid": 0x7D,
                    "nad": 0x01,
                    "payload": b"\x9a\xbc\xff\xff\xff\xff",
                    "data_length": None,
                    "sequence_number": 1,
                    "direction": TransmissionDirection.RECEIVED,
                },
            ),
        ],
    )
    def test_init(self, kwargs, expected_attribute_values):
        packet_record = LinPacketRecord(**kwargs)
        for attr_name, attr_value in expected_attribute_values.items():
            assert getattr(packet_record, attr_name) == attr_value
        assert packet_record.frame == kwargs["frame"]
        assert packet_record.transmission_time == kwargs["transmission_time"]
        assert packet_record.transmission_timestamp == kwargs["transmission_timestamp"]
        assert packet_record.transmission_native_timestamp == kwargs["transmission_native_timestamp"]

    @pytest.mark.parametrize(
        "lin_id, data, addressing_type, error",
        [
            # incorrect frame
            (0x7D, b"\x01\x02\x3e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, ValueError),
            (0x3C, b"\x01\x02\x3e\x00", AddressingType.PHYSICAL, ValueError),
            # incorrect addressing
            (0x3C, bytes([GO_TO_SLEEP_NAD]) + b"\xff" * 7, AddressingType.PHYSICAL, ValueError),
            (0x3C, bytes([FUNCTIONAL_NAD]) + b"\x01" * 7, AddressingType.PHYSICAL, InconsistencyError),
            (0x3C, b"\x01\x02\x3e\x00\xff\xff\xff\xff", "unknown", ValueError),
            # incorrect N_PCI, SF_DL, FF_DL
            (0x3C, b"\x01\x32\x3e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, ValueError),
            (0x3C, b"\x01\x00\x3e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, InconsistencyError),
            (0x3C, b"\x01\x07\x3e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, InconsistencyError),
            (0x3C, b"\x01\x10\x06\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, InconsistencyError),
        ],
    )
    def test_init__error(self, lin_id, data, addressing_type, error):
        with pytest.raises(error):
            LinPacketRecord(
                frame=SimpleNamespace(lin_id=lin_id, data=data),
                direction=TransmissionDirection.RECEIVED,
                addressing_type=addressing_type,
                transmission_time=datetime.now(),
                transmission_timestamp=perf_counter(),
                transmission_native_timestamp=None,
            )

    @pytest.mark.parametrize("addressing_type", list(AddressingType))
    def test_init__broadcast(self, addressing_type):
        packet_record = LinPacketRecord(
            frame=SimpleNamespace(lin_id=0x3C, data=bytes([BROADCAST_NAD]) + b"\x02\x3e\x00\xff\xff\xff\xff"),
            direction=TransmissionDirection.TRANSMITTED,
            addressing_type=addressing_type,
            transmission_time=datetime.now(),
            transmission_timestamp=perf_counter(),
            transmission_native_timestamp=None,
        )
        assert packet_record.nad == BROADCAST_NAD
        assert packet_record.addressing_type == addressing_type
