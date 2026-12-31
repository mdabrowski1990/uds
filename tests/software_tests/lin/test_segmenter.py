from unittest.mock import Mock, call, patch

import pytest

from uds.lin import DiagnosticLinId
from uds.lin.packet import BROADCAST_NAD, FUNCTIONAL_NAD
from uds.lin.segmenter import (
    CF_PAYLOAD_SIZE,
    DEFAULT_FILLER_BYTE,
    FF_PAYLOAD_SIZE,
    MAX_FF_DL,
    MAX_SF_DL,
    AbstractSegmenter,
    AddressingType,
    LinAddressingInformation,
    LinPacket,
    LinPacketRecord,
    LinPacketType,
    LinSegmentationError,
    LinSegmenter,
    SegmentationError,
    UdsMessage,
    ValueWarning,
)

SCRIPT_LOCATION = "uds.lin.segmenter"


class TestLinSegmenter:
    """Unit tests for `LinSegmenter` class."""

    def setup_method(self):
        self.mock_lin_segmenter = Mock(spec=LinSegmenter)
        # patching
        self._patcher_warn = patch(f"{SCRIPT_LOCATION}.warn")
        self.mock_warn = self._patcher_warn.start()
        self._patcher_abstract_segmenter_init = patch(f"{SCRIPT_LOCATION}.AbstractSegmenter.__init__")
        self.mock_abstract_segmenter_init = self._patcher_abstract_segmenter_init.start()
        self._patcher_uds_message = patch(f"{SCRIPT_LOCATION}.UdsMessage")
        self.mock_uds_message = self._patcher_uds_message.start()
        self._patcher_uds_message_record = patch(f"{SCRIPT_LOCATION}.UdsMessageRecord")
        self.mock_uds_message_record = self._patcher_uds_message_record.start()
        self._patcher_lin_packet = patch(f"{SCRIPT_LOCATION}.LinPacket")
        self.mock_lin_packet = self._patcher_lin_packet.start()
        self._patcher_is_initial_packet_type = patch(f"{SCRIPT_LOCATION}.LinPacketType.is_initial_packet_type")
        self.mock_is_initial_packet_type = self._patcher_is_initial_packet_type.start()
        self._patcher_validate_raw_byte = patch(f"{SCRIPT_LOCATION}.validate_raw_byte")
        self.mock_validate_raw_byte = self._patcher_validate_raw_byte.start()

    def teardown_method(self):
        self._patcher_warn.stop()
        self._patcher_abstract_segmenter_init.stop()
        self._patcher_uds_message.stop()
        self._patcher_uds_message_record.stop()
        self._patcher_lin_packet.stop()
        self._patcher_is_initial_packet_type.stop()
        self._patcher_validate_raw_byte.stop()

    # inheritance

    def test_inheritance__abstract_segmenter(self):
        assert issubclass(LinSegmenter, AbstractSegmenter)

    def test_inheritance__segmentation_error(self):
        assert issubclass(LinSegmentationError, SegmentationError)

    # __init__

    @pytest.mark.parametrize("addressing_information", [Mock(), "some value"])
    def test_init__mandatory_args(self, addressing_information):
        assert (
            LinSegmenter.__init__(self=self.mock_lin_segmenter, addressing_information=addressing_information) is None
        )
        assert self.mock_lin_segmenter.filler_byte == DEFAULT_FILLER_BYTE
        self.mock_abstract_segmenter_init.assert_called_once_with(addressing_information=addressing_information)

    @pytest.mark.parametrize(
        "addressing_information, filler_byte",
        [
            (Mock(), Mock()),
            (Mock(spec=LinAddressingInformation), 0xA5),
        ],
    )
    def test_init__all_args(self, addressing_information, filler_byte):
        assert (
            LinSegmenter.__init__(
                self=self.mock_lin_segmenter, addressing_information=addressing_information, filler_byte=filler_byte
            )
            is None
        )
        assert self.mock_lin_segmenter.filler_byte == filler_byte
        self.mock_abstract_segmenter_init.assert_called_once_with(addressing_information=addressing_information)

    # supported_addressing_information_class

    def test_supported_addressing_information_class__get(self):
        assert (
            LinSegmenter.supported_addressing_information_class.fget(self.mock_lin_segmenter)
            == LinAddressingInformation
        )

    # supported_packet_class

    def test_supported_packet_class__get(self):
        assert LinSegmenter.supported_packet_class.fget(self.mock_lin_segmenter) == self.mock_lin_packet

    # supported_packet_record_class

    def test_supported_packet_record_class__get(self):
        assert LinSegmenter.supported_packet_record_class.fget(self.mock_lin_segmenter) == LinPacketRecord

    # filler_byte

    @pytest.mark.parametrize("value", ["something", 5.5])
    def test_filler_byte__get(self, value):
        self.mock_lin_segmenter._LinSegmenter__filler_byte = value
        assert LinSegmenter.filler_byte.fget(self.mock_lin_segmenter) == value

    @pytest.mark.parametrize("value", ["something", 5.5])
    def test_filler_byte__set(self, value):
        assert LinSegmenter.filler_byte.fset(self.mock_lin_segmenter, value) is None
        self.mock_validate_raw_byte.assert_called_once_with(value)
        assert self.mock_lin_segmenter._LinSegmenter__filler_byte == value

    # __physical_segmentation

    @pytest.mark.parametrize("message_payload_size", [MAX_FF_DL + 1, MAX_FF_DL + 23])
    def test_physical_segmentation__too_long(self, message_payload_size):
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.PHYSICAL, payload=range(message_payload_size)
        )
        with pytest.raises(LinSegmentationError):
            LinSegmenter._LinSegmenter__physical_segmentation(self=self.mock_lin_segmenter, message=mock_message)
        self.mock_lin_packet.assert_not_called()

    @pytest.mark.parametrize(
        "message_payload_size, physical_ai",
        [
            (1, {"p1": 1, "p2": 2, "p3": 3}),
            (MAX_SF_DL, {"abc": "something", "xyz": "else"}),
        ],
    )
    def test_physical_segmentation__sf(self, message_payload_size, physical_ai):
        self.mock_lin_segmenter.addressing_information.tx_physical_params = physical_ai
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.PHYSICAL, payload=range(message_payload_size)
        )
        assert LinSegmenter._LinSegmenter__physical_segmentation(
            self=self.mock_lin_segmenter, message=mock_message
        ) == (self.mock_lin_packet.return_value,)
        self.mock_lin_packet.assert_called_once_with(
            packet_type=LinPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            filler_byte=self.mock_lin_segmenter.filler_byte,
            **physical_ai,
        )

    @pytest.mark.parametrize(
        "message_payload_size, cf_number, physical_ai",
        [
            (MAX_SF_DL + 1, 1, {"p1": 1, "p2": 2, "p3": 3}),
            (FF_PAYLOAD_SIZE + CF_PAYLOAD_SIZE, 1, {"abc": "something", "xyz": "else"}),
            (FF_PAYLOAD_SIZE + CF_PAYLOAD_SIZE + 1, 2, {"abc": "something", "xyz": "else"}),
            # Sequence Number overflow
            (FF_PAYLOAD_SIZE + 17 * CF_PAYLOAD_SIZE, 17, {"p1": 1, "p2": 2, "p3": 3}),
            (MAX_FF_DL, 682, {"p1": 1, "p2": 2, "p3": 3}),
        ],
    )
    def test_physical_segmentation__ff_cf(self, message_payload_size, cf_number, physical_ai):
        self.mock_lin_segmenter.addressing_information.tx_physical_params = physical_ai
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.PHYSICAL, payload=range(message_payload_size)
        )
        assert LinSegmenter._LinSegmenter__physical_segmentation(
            self=self.mock_lin_segmenter, message=mock_message
        ) == tuple([self.mock_lin_packet.return_value] * (cf_number + 1))
        ff_call = call(
            packet_type=LinPacketType.FIRST_FRAME,
            payload=mock_message.payload[:FF_PAYLOAD_SIZE],
            data_length=message_payload_size,
            **physical_ai,
        )
        cf_calls = []
        for cf_i in range(cf_number):
            cf_payload_i_start = FF_PAYLOAD_SIZE + cf_i * CF_PAYLOAD_SIZE
            cf_payload_i_stop = cf_payload_i_start + CF_PAYLOAD_SIZE
            cf_call = call(
                packet_type=LinPacketType.CONSECUTIVE_FRAME,
                payload=mock_message.payload[cf_payload_i_start:cf_payload_i_stop],
                sequence_number=(cf_i + 1) % 0x10,
                filler_byte=self.mock_lin_segmenter.filler_byte,
                **physical_ai,
            )
            cf_calls.append(cf_call)
        assert self.mock_lin_packet.call_args_list == [ff_call, *cf_calls]

    # __functional_segmentation

    @pytest.mark.parametrize("message_payload_size", [MAX_SF_DL + 1, MAX_FF_DL])
    def test_functional_segmentation__too_long(self, message_payload_size):
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL, payload=range(message_payload_size)
        )
        with pytest.raises(LinSegmentationError):
            LinSegmenter._LinSegmenter__functional_segmentation(self=self.mock_lin_segmenter, message=mock_message)
        self.mock_lin_packet.assert_not_called()

    @pytest.mark.parametrize(
        "message_payload_size, functional_ai",
        [
            (1, {"p1": 1, "p2": 2, "p3": 3}),
            (MAX_SF_DL, {"abc": "something", "xyz": "else"}),
        ],
    )
    def test_functional_segmentation__sf(self, message_payload_size, functional_ai):
        self.mock_lin_segmenter.addressing_information.tx_functional_params = functional_ai
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL, payload=range(message_payload_size)
        )
        assert LinSegmenter._LinSegmenter__functional_segmentation(
            self=self.mock_lin_segmenter, message=mock_message
        ) == (self.mock_lin_packet.return_value,)
        self.mock_lin_packet.assert_called_once_with(
            packet_type=LinPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            filler_byte=self.mock_lin_segmenter.filler_byte,
            **functional_ai,
        )

    # is_desegmented_message

    @pytest.mark.parametrize("packets", ["some packets", range(4)])
    def test_is_desegmented_message__value_error(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = False
        with pytest.raises(ValueError):
            LinSegmenter.is_desegmented_message(self.mock_lin_segmenter, packets=packets)
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=LinPacket, lin_id=0x3C, nad=0x01, addressing_type=AddressingType.PHYSICAL)],
            (
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x7D, addressing_type=AddressingType.PHYSICAL),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x7D, addressing_type=AddressingType.PHYSICAL),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x7D, addressing_type=AddressingType.PHYSICAL),
            ),
        ],
    )
    def test_is_desegmented_message__false__not_initial_packet(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = False
        assert LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets) is False
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "lin_id, nad, addressing_type, expected_output",
        [
            (0x3D, 0x85, AddressingType.PHYSICAL, False),
            (0x3C, 0x86, AddressingType.PHYSICAL, False),
            # addressing type is not compared
            (0x3C, 0x85, AddressingType.FUNCTIONAL, True),
        ],
    )
    def test_is_desegmented_message__different_addressing(self, lin_id, nad, addressing_type, expected_output):
        packets = [
            Mock(
                spec=LinPacket,
                lin_id=0x3C,
                nad=0x85,
                addressing_type=AddressingType.PHYSICAL,
                packet_type=LinPacketType.FIRST_FRAME,
                data_length=11,
                payload=range(5),
            ),
            Mock(
                spec=LinPacket,
                lin_id=lin_id,
                nad=nad,
                addressing_type=addressing_type,
                packet_type=LinPacketType.CONSECUTIVE_FRAME,
                sequence_number=1,
                payload=range(6),
            ),
        ]
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets) is expected_output
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x12,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.SINGLE_FRAME,
                )
            ],
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x23,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.SINGLE_FRAME,
                ),
                Mock(spec=LinPacket, lin_id=0x3C, nad=0x23, addressing_type=AddressingType.PHYSICAL),
            ],
            (
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x34,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.SINGLE_FRAME,
                ),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x34, addressing_type=AddressingType.PHYSICAL),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x34, addressing_type=AddressingType.PHYSICAL),
            ),
        ],
    )
    def test_is_desegmented_message__single_frame(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets) is (len(packets) == 1)
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=LinPacket, lin_id=0x3C, nad=0x45, addressing_type=AddressingType.PHYSICAL)],
            (
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x56, addressing_type=AddressingType.PHYSICAL),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x56, addressing_type=AddressingType.PHYSICAL),
                Mock(spec=LinPacketRecord, lin_id=0x3C, nad=0x56, addressing_type=AddressingType.PHYSICAL),
            ),
        ],
    )
    def test_is_desegmented_message__not_implemented_error(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        with pytest.raises(NotImplementedError):
            LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets)
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            # Sequence Number not in order
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x67,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=11,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x67,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=0,
                    payload=range(6),
                ),
            ],
            (
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x78,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=17,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x78,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x78,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=3,
                    payload=range(6),
                ),
            ),
            # unexpected packet
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x0A,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=17,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x0A,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x0A,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.SINGLE_FRAME,
                    sequence_number=2,
                    payload=range(6),
                ),
            ],
            # too little packets
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x1B,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=7,
                    payload=range(5),
                )
            ],
            (
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x2C,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=12,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x2C,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
            ),
            # too many packets
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x3D,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=11,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x3D,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x3D,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=2,
                    payload=range(6),
                ),
            ],
        ],
    )
    def test_is_desegmented_message__first_frame__false(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets) is False
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x4E,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=11,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x4E,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
            ],
            (
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x5F,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=12,
                    payload=range(5),
                ),
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x5F,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=1,
                    payload=range(6),
                ),
                Mock(
                    spec=LinPacketRecord,
                    lin_id=0x3C,
                    nad=0x5F,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.CONSECUTIVE_FRAME,
                    sequence_number=2,
                    payload=range(6),
                ),
            ),
            # Sequence Number overflow
            [
                Mock(
                    spec=LinPacket,
                    lin_id=0x3C,
                    nad=0x80,
                    addressing_type=AddressingType.PHYSICAL,
                    packet_type=LinPacketType.FIRST_FRAME,
                    data_length=107,
                    payload=range(5),
                ),
                *(
                    Mock(
                        spec=LinPacket,
                        lin_id=0x3C,
                        nad=0x80,
                        addressing_type=AddressingType.PHYSICAL,
                        packet_type=LinPacketType.CONSECUTIVE_FRAME,
                        sequence_number=i % 16,
                        payload=range(6),
                    )
                    for i in range(1, 18)
                ),
            ],
        ],
    )
    def test_is_desegmented_message__first_frame__true(self, packets):
        self.mock_lin_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert LinSegmenter.is_desegmented_message(self=self.mock_lin_segmenter, packets=packets) is True
        self.mock_lin_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    # desegmentation

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock()),
        ],
    )
    def test_desegmentation__segmentation_error(self, packets):
        self.mock_lin_segmenter.is_desegmented_message.return_value = False
        with pytest.raises(LinSegmentationError):
            LinSegmenter.desegmentation(self=self.mock_lin_segmenter, packets=packets)
        self.mock_lin_segmenter.is_desegmented_message.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock()),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__not_implemented(self, mock_isinstance, packets):
        self.mock_lin_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.return_value = False
        with pytest.raises(NotImplementedError):
            LinSegmenter.desegmentation(self=self.mock_lin_segmenter, packets=packets)
        self.mock_lin_segmenter.is_desegmented_message.assert_called_once_with(packets)
        mock_isinstance.assert_called()

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=LinPacketRecord)],
            (Mock(spec=LinPacketRecord), Mock(spec=LinPacketRecord)),
        ],
    )
    def test_desegmentation__records(self, packets):
        self.mock_lin_segmenter.is_desegmented_message.return_value = True
        assert (
            LinSegmenter.desegmentation(self=self.mock_lin_segmenter, packets=packets)
            == self.mock_uds_message_record.return_value
        )
        self.mock_lin_segmenter.is_desegmented_message.assert_called_once_with(packets)
        self.mock_uds_message_record.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets, payload",
        [
            (
                [Mock(spec=LinPacket, packet_type=LinPacketType.SINGLE_FRAME, data_length=2, payload=b"\x3e\x00")],
                b"\x3e\x00",
            ),
            (
                (
                    Mock(spec=LinPacket, packet_type=LinPacketType.FIRST_FRAME, data_length=13, payload=b"\x62abcd"),
                    Mock(spec=LinPacket, packet_type=LinPacketType.CONSECUTIVE_FRAME, payload=b"efghij"),
                    Mock(spec=LinPacket, packet_type=LinPacketType.CONSECUTIVE_FRAME, payload=b"kl\xff\xff\xff\xff"),
                ),
                b"\x62abcdefghijkl",
            ),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__definitions(self, mock_isinstance, packets, payload):
        self.mock_lin_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.side_effect = lambda value, type_: (
            type_ == self.mock_lin_packet and isinstance(value, LinPacket)
        )
        assert (
            LinSegmenter.desegmentation(self=self.mock_lin_segmenter, packets=packets)
            == self.mock_uds_message.return_value
        )
        self.mock_lin_segmenter.is_desegmented_message.assert_called_once_with(packets)
        self.mock_uds_message.assert_called_once_with(payload=payload, addressing_type=packets[0].addressing_type)
        self.mock_warn.assert_not_called()

    @pytest.mark.parametrize(
        "packets, warning_expected",
        [
            ([Mock(spec=LinPacketRecord, nad=0x7E, addressing_type=AddressingType.FUNCTIONAL)], False),
            (
                (
                    Mock(spec=LinPacketRecord, nad=0x5C, addressing_type=AddressingType.PHYSICAL),
                    Mock(spec=LinPacketRecord, nad=0x5C, addressing_type=AddressingType.PHYSICAL),
                ),
                False,
            ),
            (
                (
                    Mock(spec=LinPacketRecord, nad=0x91, addressing_type=AddressingType.FUNCTIONAL),
                    Mock(spec=LinPacketRecord, nad=0x91, addressing_type=AddressingType.FUNCTIONAL),
                ),
                True,
            ),
        ],
    )
    def test_desegmentation__functional_multiple_packets_warning(self, packets, warning_expected):
        self.mock_lin_segmenter.is_desegmented_message.return_value = True
        assert (
            LinSegmenter.desegmentation(self=self.mock_lin_segmenter, packets=packets)
            == self.mock_uds_message_record.return_value
        )
        if warning_expected:
            self.mock_warn.assert_called_once()
            assert self.mock_warn.call_args.kwargs["category"] == ValueWarning
        else:
            self.mock_warn.assert_not_called()

    # segmentation

    @pytest.mark.parametrize("message", [Mock(), "not a message"])
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__type_error(self, mock_isinstance, message):
        mock_isinstance.return_value = False
        with pytest.raises(TypeError):
            LinSegmenter.segmentation(self=self.mock_lin_segmenter, message=message)
        mock_isinstance.assert_called_once_with(message, self.mock_uds_message)

    @pytest.mark.parametrize("message", [Mock(addressing_type=Mock()), Mock(addressing_type="weird addressing")])
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__not_implemented_error(self, mock_isinstance, message):
        mock_isinstance.return_value = True
        with pytest.raises(NotImplementedError):
            LinSegmenter.segmentation(self=self.mock_lin_segmenter, message=message)
        mock_isinstance.assert_called_once_with(message, self.mock_uds_message)

    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__functional(self, mock_isinstance):
        mock_isinstance.return_value = True
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL)
        assert (
            LinSegmenter.segmentation(self=self.mock_lin_segmenter, message=mock_message)
            == self.mock_lin_segmenter._LinSegmenter__functional_segmentation.return_value
        )
        mock_isinstance.assert_called_once_with(mock_message, self.mock_uds_message)
        self.mock_lin_segmenter._LinSegmenter__functional_segmentation.assert_called_once_with(mock_message)

    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__physical(self, mock_isinstance):
        mock_isinstance.return_value = True
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert (
            LinSegmenter.segmentation(self=self.mock_lin_segmenter, message=mock_message)
            == self.mock_lin_segmenter._LinSegmenter__physical_segmentation.return_value
        )
        mock_isinstance.assert_called_once_with(mock_message, self.mock_uds_message)
        self.mock_lin_segmenter._LinSegmenter__physical_segmentation.assert_called_once_with(mock_message)


@pytest.mark.integration
class TestLinSegmenterIntegration:
    """Integration tests for `LinSegmenter` class."""

    @staticmethod
    def get_segmenter(physical_nad=0x12, functional_nad=FUNCTIONAL_NAD, **kwargs):
        """Get segmenter of a Master node."""
        master_request, slave_response = DiagnosticLinId.MASTER_REQUEST, DiagnosticLinId.SLAVE_RESPONSE
        return LinSegmenter(
            addressing_information=LinAddressingInformation(
                rx_physical_params={"lin_id": slave_response, "nad": physical_nad},
                tx_physical_params={"lin_id": master_request, "nad": physical_nad},
                rx_functional_params={"lin_id": slave_response, "nad": functional_nad},
                tx_functional_params={"lin_id": master_request, "nad": functional_nad},
            ),
            **kwargs,
        )

    # __init__

    def test_init__type_error(self):
        with pytest.raises(TypeError):
            LinSegmenter(addressing_information="not an addressing information")

    @pytest.mark.parametrize("filler_byte, error", [(0x100, ValueError), (-1, ValueError), ("0xFF", TypeError)])
    def test_init__invalid_filler_byte(self, filler_byte, error):
        with pytest.raises(error):
            self.get_segmenter(filler_byte=filler_byte)

    # segmentation

    @pytest.mark.parametrize(
        "nads, uds_message, filler_byte, raw_frames",
        [
            # Single Frame
            (
                (0x01, FUNCTIONAL_NAD),
                UdsMessage(payload=[0x3E, 0x00], addressing_type=AddressingType.PHYSICAL),
                0xFF,
                [b"\x01\x02\x3e\x00\xff\xff\xff\xff"],
            ),
            (
                (0x12, 0x80),
                UdsMessage(payload=[0x3E, 0x80], addressing_type=AddressingType.FUNCTIONAL),
                0xAA,
                [b"\x80\x02\x3e\x80\xaa\xaa\xaa\xaa"],
            ),
            (
                (0x7D, FUNCTIONAL_NAD),
                UdsMessage(payload=b"\x2e\x12\x34\x56\x78\x9a", addressing_type=AddressingType.PHYSICAL),
                0xFF,
                [b"\x7d\x06\x2e\x12\x34\x56\x78\x9a"],
            ),
            # First Frame and Consecutive Frames
            (
                (0x5A, FUNCTIONAL_NAD),
                UdsMessage(payload=b"\x2e\x12\x34\x56\x78\x9a\xbc", addressing_type=AddressingType.PHYSICAL),
                0x55,
                [b"\x5a\x10\x07\x2e\x12\x34\x56\x78", b"\x5a\x21\x9a\xbc\x55\x55\x55\x55"],
            ),
            (
                (0xC3, FUNCTIONAL_NAD),
                UdsMessage(payload=list(range(17)), addressing_type=AddressingType.PHYSICAL),
                0xFF,
                [
                    b"\xc3\x10\x11\x00\x01\x02\x03\x04",
                    b"\xc3\x21\x05\x06\x07\x08\x09\x0a",
                    b"\xc3\x22\x0b\x0c\x0d\x0e\x0f\x10",
                ],
            ),
        ],
    )
    def test_segmentation(self, nads, uds_message, filler_byte, raw_frames):
        packets = self.get_segmenter(*nads, filler_byte=filler_byte).segmentation(uds_message)
        assert [packet.raw_frame_data for packet in packets] == raw_frames
        assert all(packet.lin_id == DiagnosticLinId.MASTER_REQUEST for packet in packets)
        assert all(packet.addressing_type == uds_message.addressing_type for packet in packets)

    @pytest.mark.parametrize(
        "payload_length, addressing_type",
        [
            (MAX_FF_DL + 1, AddressingType.PHYSICAL),
            (MAX_SF_DL + 1, AddressingType.FUNCTIONAL),
        ],
    )
    def test_segmentation__too_long(self, payload_length, addressing_type):
        with pytest.raises(LinSegmentationError):
            self.get_segmenter().segmentation(
                UdsMessage(payload=[0x00] * payload_length, addressing_type=addressing_type)
            )

    # segmentation and desegmentation

    @pytest.mark.parametrize("nads", [(0x01, FUNCTIONAL_NAD), (0x7D, 0x80), (0xFF, 0x80)])
    @pytest.mark.parametrize(
        "uds_message, packets_number",
        [
            (UdsMessage(payload=bytearray([0x54]), addressing_type=AddressingType.PHYSICAL), 1),
            (UdsMessage(payload=(0x3E, 0x00), addressing_type=AddressingType.FUNCTIONAL), 1),
            (UdsMessage(payload=[0xFF] * MAX_SF_DL, addressing_type=AddressingType.FUNCTIONAL), 1),
            (UdsMessage(payload=[0xFF] * (MAX_SF_DL + 1), addressing_type=AddressingType.PHYSICAL), 2),
            (UdsMessage(payload=[0x62, *range(0xFF)], addressing_type=AddressingType.PHYSICAL), 43),
            (UdsMessage(payload=[0xA5] * MAX_FF_DL, addressing_type=AddressingType.PHYSICAL), 683),
        ],
    )
    def test_segmentation_desegmentation(self, nads, uds_message, packets_number):
        segmenter = self.get_segmenter(*nads)
        packets = segmenter.segmentation(uds_message)
        assert len(packets) == packets_number
        assert segmenter.is_desegmented_message(packets) is True
        assert segmenter.desegmentation(packets) == uds_message

    def test_segmentation_desegmentation__broadcast__physical(self):
        segmenter = self.get_segmenter(physical_nad=BROADCAST_NAD)
        uds_message = UdsMessage(payload=list(range(20)), addressing_type=AddressingType.PHYSICAL)
        packets = segmenter.segmentation(uds_message)
        assert len(packets) == 4
        assert all(packet.nad == BROADCAST_NAD for packet in packets)
        assert segmenter.desegmentation(packets) == uds_message

    def test_segmentation_desegmentation__broadcast__functional(self):
        segmenter = self.get_segmenter(functional_nad=BROADCAST_NAD)
        uds_message = UdsMessage(payload=[0x3E, 0x80], addressing_type=AddressingType.FUNCTIONAL)
        packets = segmenter.segmentation(uds_message)
        assert [packet.raw_frame_data for packet in packets] == [b"\x7f\x02\x3e\x80\xff\xff\xff\xff"]
        assert segmenter.desegmentation(packets) == uds_message
        with pytest.raises(LinSegmentationError):
            segmenter.segmentation(UdsMessage(payload=[0x00] * 7, addressing_type=AddressingType.FUNCTIONAL))

    # desegmentation

    @pytest.mark.parametrize("packets_indexes", [[0], [0, 1], [1, 2], [0, 2, 1], [0, 1, 1], [0, 1, 2, 2], [0, 0, 1, 2]])
    def test_desegmentation__incomplete_sequence(self, packets_indexes):
        segmenter = self.get_segmenter(physical_nad=0x2B)
        packets = segmenter.segmentation(UdsMessage(payload=list(range(17)), addressing_type=AddressingType.PHYSICAL))
        changed_packets = [packets[i] for i in packets_indexes]
        assert segmenter.is_desegmented_message(changed_packets) is False
        with pytest.raises(LinSegmentationError):
            segmenter.desegmentation(changed_packets)

    @pytest.mark.parametrize("nad", [FUNCTIONAL_NAD, 0xA7])
    def test_desegmentation__functional_multiple_packets(self, nad):
        packets_params = {
            "addressing_type": AddressingType.FUNCTIONAL,
            "lin_id": DiagnosticLinId.MASTER_REQUEST,
            "nad": nad,
        }
        packets = [
            LinPacket(packet_type=LinPacketType.FIRST_FRAME, payload=[0, 1, 2, 3, 4], data_length=7, **packets_params),
            LinPacket(packet_type=LinPacketType.CONSECUTIVE_FRAME, payload=[5, 6], sequence_number=1, **packets_params),
        ]
        segmenter = self.get_segmenter()
        assert segmenter.is_desegmented_message(packets) is True
        with pytest.warns(ValueWarning):
            uds_message = segmenter.desegmentation(packets)
        assert uds_message == UdsMessage(payload=list(range(7)), addressing_type=AddressingType.FUNCTIONAL)

    @pytest.mark.parametrize("nad", [BROADCAST_NAD, 0xB4])
    def test_desegmentation__different_addressing_types(self, nad):
        packets_params = {"lin_id": DiagnosticLinId.SLAVE_RESPONSE, "nad": nad}
        packets = [
            LinPacket(
                packet_type=LinPacketType.FIRST_FRAME,
                addressing_type=AddressingType.PHYSICAL,
                payload=[0, 1, 2, 3, 4],
                data_length=7,
                **packets_params,
            ),
            LinPacket(
                packet_type=LinPacketType.CONSECUTIVE_FRAME,
                addressing_type=AddressingType.FUNCTIONAL,
                payload=[5, 6],
                sequence_number=1,
                **packets_params,
            ),
        ]
        assert self.get_segmenter().desegmentation(packets) == UdsMessage(
            payload=list(range(7)), addressing_type=AddressingType.PHYSICAL
        )

    def test_desegmentation__packets_of_different_nodes(self):
        uds_message = UdsMessage(payload=list(range(10)), addressing_type=AddressingType.PHYSICAL)
        segmenter = self.get_segmenter(physical_nad=0x34)
        first_frame, _ = segmenter.segmentation(uds_message)
        _, consecutive_frame = self.get_segmenter(physical_nad=0x35).segmentation(uds_message)
        with pytest.raises(LinSegmentationError):
            segmenter.desegmentation([first_frame, consecutive_frame])

    @pytest.mark.parametrize("packets", [[], None, ["not a packet"]])
    def test_desegmentation__value_error(self, packets):
        with pytest.raises(ValueError):
            self.get_segmenter().desegmentation(packets)
