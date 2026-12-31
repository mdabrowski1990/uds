from unittest.mock import MagicMock, Mock, call, patch

import pytest

from uds.can import CanAddressingFormat, CanFlowStatus
from uds.can.addressing import CanAddressingInformation
from uds.can.segmenter import (
    DEFAULT_FILLER_BYTE,
    MAX_LONG_FF_DL_VALUE,
    AbstractCanAddressingInformation,
    AddressingType,
    CanDlcHandler,
    CanPacket,
    CanPacketRecord,
    CanPacketType,
    CanSegmentationError,
    CanSegmenter,
    UdsMessage,
    ValueWarning,
)

SCRIPT_LOCATION = "uds.can.segmenter"


class TestCanSegmenter:
    """Unit tests for `CanSegmenter` class."""

    def setup_method(self):
        self.mock_can_segmenter = Mock(spec=CanSegmenter)
        # patching
        self._patcher_warn = patch(f"{SCRIPT_LOCATION}.warn")
        self.mock_warn = self._patcher_warn.start()
        self._patcher_abstract_segmenter_init = patch(f"{SCRIPT_LOCATION}.AbstractSegmenter.__init__")
        self.mock_abstract_segmenter_init = self._patcher_abstract_segmenter_init.start()
        self._patcher_uds_message = patch(f"{SCRIPT_LOCATION}.UdsMessage")
        self.mock_uds_message = self._patcher_uds_message.start()
        self._patcher_uds_message_record = patch(f"{SCRIPT_LOCATION}.UdsMessageRecord")
        self.mock_uds_message_record = self._patcher_uds_message_record.start()
        self._patcher_dlc_handler = patch(
            f"{SCRIPT_LOCATION}.CanDlcHandler",
            Mock(MIN_BASE_UDS_DLC=CanDlcHandler.MIN_BASE_UDS_DLC, MAX_DLC_VALUE=CanDlcHandler.MAX_DLC_VALUE),
        )
        self.mock_dlc_handler = self._patcher_dlc_handler.start()
        self._patcher_can_packet = patch(f"{SCRIPT_LOCATION}.CanPacket")
        self.mock_can_packet = self._patcher_can_packet.start()
        self._patcher_is_initial_packet_type = patch(f"{SCRIPT_LOCATION}.CanPacketType.is_initial_packet_type")
        self.mock_is_initial_packet_type = self._patcher_is_initial_packet_type.start()
        self._patcher_get_first_frame_payload_size = patch(f"{SCRIPT_LOCATION}.get_first_frame_payload_size")
        self.mock_get_first_frame_payload_size = self._patcher_get_first_frame_payload_size.start()
        self._patcher_get_consecutive_frame_max_payload_size = patch(
            f"{SCRIPT_LOCATION}.get_consecutive_frame_max_payload_size"
        )
        self.mock_get_consecutive_frame_max_payload_size = self._patcher_get_consecutive_frame_max_payload_size.start()
        self._patcher_get_single_frame_min_dlc = patch(f"{SCRIPT_LOCATION}.get_single_frame_min_dlc")
        self.mock_get_single_frame_min_dlc = self._patcher_get_single_frame_min_dlc.start()
        self._patcher_get_consecutive_frame_min_dlc = patch(f"{SCRIPT_LOCATION}.get_consecutive_frame_min_dlc")
        self.mock_get_consecutive_frame_min_dlc = self._patcher_get_consecutive_frame_min_dlc.start()
        self._patcher_validate_raw_byte = patch(f"{SCRIPT_LOCATION}.validate_raw_byte")
        self.mock_validate_raw_byte = self._patcher_validate_raw_byte.start()

    def teardown_method(self):
        self._patcher_warn.stop()
        self._patcher_abstract_segmenter_init.stop()
        self._patcher_uds_message.stop()
        self._patcher_uds_message_record.stop()
        self._patcher_dlc_handler.stop()
        self._patcher_can_packet.stop()
        self._patcher_is_initial_packet_type.stop()
        self._patcher_get_first_frame_payload_size.stop()
        self._patcher_get_consecutive_frame_max_payload_size.stop()
        self._patcher_get_single_frame_min_dlc.stop()
        self._patcher_get_consecutive_frame_min_dlc.stop()
        self._patcher_validate_raw_byte.stop()

    # __init__

    @pytest.mark.parametrize("addressing_information", [Mock(), "some value"])
    def test_init__mandatory_args(self, addressing_information):
        assert (
            CanSegmenter.__init__(self=self.mock_can_segmenter, addressing_information=addressing_information) is None
        )
        assert self.mock_can_segmenter.dlc == CanDlcHandler.MIN_BASE_UDS_DLC
        assert self.mock_can_segmenter.min_dlc is None
        assert self.mock_can_segmenter.use_data_optimization is False
        assert self.mock_can_segmenter.filler_byte == DEFAULT_FILLER_BYTE
        self.mock_abstract_segmenter_init.assert_called_once_with(addressing_information=addressing_information)

    @pytest.mark.parametrize(
        "addressing_information, dlc, min_dlc, use_data_optimization, filler_byte",
        [
            (Mock(), Mock(), Mock(), Mock(), Mock()),
            (Mock(spec=CanAddressingInformation), 0xF, None, True, 0xA5),
        ],
    )
    def test_init__all_args(self, addressing_information, dlc, min_dlc, use_data_optimization, filler_byte):
        assert (
            CanSegmenter.__init__(
                self=self.mock_can_segmenter,
                addressing_information=addressing_information,
                dlc=dlc,
                min_dlc=min_dlc,
                use_data_optimization=use_data_optimization,
                filler_byte=filler_byte,
            )
            is None
        )
        assert self.mock_can_segmenter.dlc == dlc
        assert self.mock_can_segmenter.min_dlc == min_dlc
        assert self.mock_can_segmenter.use_data_optimization == use_data_optimization
        assert self.mock_can_segmenter.filler_byte == filler_byte
        self.mock_abstract_segmenter_init.assert_called_once_with(addressing_information=addressing_information)

    # supported_addressing_information_class

    def test_supported_addressing_information_class__get(self):
        assert (
            CanSegmenter.supported_addressing_information_class.fget(self.mock_can_segmenter)
            == AbstractCanAddressingInformation
        )

    # supported_packet_class

    def test_supported_packet_class__get(self):
        assert CanSegmenter.supported_packet_class.fget(self.mock_can_segmenter) == self.mock_can_packet

    # supported_packet_record_class

    def test_supported_packet_record_class__get(self):
        assert CanSegmenter.supported_packet_record_class.fget(self.mock_can_segmenter) == CanPacketRecord

    # addressing_format

    def test_addressing_format__get(self):
        assert (
            CanSegmenter.addressing_format.fget(self.mock_can_segmenter)
            == self.mock_can_segmenter.addressing_information.ADDRESSING_FORMAT
        )

    # dlc

    def test_dlc__get(self):
        self.mock_can_segmenter._CanSegmenter__dlc = Mock()
        assert CanSegmenter.dlc.fget(self.mock_can_segmenter) == self.mock_can_segmenter._CanSegmenter__dlc

    @pytest.mark.parametrize("value", [0, CanDlcHandler.MIN_BASE_UDS_DLC - 1])
    def test_dlc__set__value_error(self, value):
        with pytest.raises(ValueError):
            CanSegmenter.dlc.fset(self.mock_can_segmenter, value)
        self.mock_dlc_handler.validate_dlc.assert_called_once_with(value)

    @pytest.mark.parametrize(
        "value, min_dlc",
        [
            (CanDlcHandler.MIN_BASE_UDS_DLC, None),
            (CanDlcHandler.MAX_DLC_VALUE, CanDlcHandler.MAX_DLC_VALUE),
        ],
    )
    def test_dlc__set__without_min_dlc(self, value, min_dlc):
        assert CanSegmenter.dlc.fset(self.mock_can_segmenter, value) is None
        assert self.mock_can_segmenter._CanSegmenter__dlc == value
        self.mock_dlc_handler.validate_dlc.assert_called_once_with(value)
        self.mock_warn.assert_not_called()

    @pytest.mark.parametrize(
        "value, min_dlc",
        [
            (8, 9),
            (10, 0xF),
        ],
    )
    def test_dlc__set__with_warning(self, value, min_dlc):
        self.mock_can_segmenter._CanSegmenter__min_dlc = min_dlc
        self.mock_can_segmenter.min_dlc = min_dlc
        assert CanSegmenter.dlc.fset(self.mock_can_segmenter, value) is None
        assert self.mock_can_segmenter._CanSegmenter__dlc == value
        assert self.mock_can_segmenter.min_dlc == value
        self.mock_dlc_handler.validate_dlc.assert_called_once_with(value)
        self.mock_warn.assert_called_once()

    @pytest.mark.parametrize(
        "value, min_dlc",
        [
            (CanDlcHandler.MIN_BASE_UDS_DLC, None),
            (CanDlcHandler.MAX_DLC_VALUE, CanDlcHandler.MAX_DLC_VALUE),
        ],
    )
    def test_dlc__set__without_warning(self, value, min_dlc):
        self.mock_can_segmenter.min_dlc = min_dlc
        assert CanSegmenter.dlc.fset(self.mock_can_segmenter, value) is None
        assert self.mock_can_segmenter._CanSegmenter__dlc == value
        assert self.mock_can_segmenter.min_dlc == min_dlc
        self.mock_dlc_handler.validate_dlc.assert_called_once_with(value)
        self.mock_warn.assert_not_called()

    # min_dlc

    def test_min_dlc__get(self):
        self.mock_can_segmenter._CanSegmenter__min_dlc = Mock()
        assert CanSegmenter.min_dlc.fget(self.mock_can_segmenter) == self.mock_can_segmenter._CanSegmenter__min_dlc

    @pytest.mark.parametrize(
        "value, dlc",
        [
            (9, 8),
            (15, 13),
        ],
    )
    def test_min_dlc__set__value_error(self, value, dlc):
        self.mock_can_segmenter.dlc = dlc
        with pytest.raises(ValueError):
            CanSegmenter.min_dlc.fset(self.mock_can_segmenter, value)

    @pytest.mark.parametrize(
        "value, dlc",
        [
            (None, 8),
            (8, 9),
            (15, 15),
        ],
    )
    def test_min_dlc__set(self, value, dlc):
        self.mock_can_segmenter.dlc = dlc
        assert CanSegmenter.min_dlc.fset(self.mock_can_segmenter, value) is None
        assert self.mock_can_segmenter._CanSegmenter__min_dlc == value

    # use_data_optimization

    @pytest.mark.parametrize("value", [False, True])
    def test_use_data_optimization__get(self, value):
        self.mock_can_segmenter._CanSegmenter__use_data_optimization = value
        assert CanSegmenter.use_data_optimization.fget(self.mock_can_segmenter) == value

    @pytest.mark.parametrize("value", [False, True])
    def test_use_data_optimization__set(self, value):
        CanSegmenter.use_data_optimization.fset(self.mock_can_segmenter, value)
        assert self.mock_can_segmenter._CanSegmenter__use_data_optimization == bool(value)

    # filler_byte

    @pytest.mark.parametrize("value", ["something", 5.5])
    def test_filler_byte__get(self, value):
        self.mock_can_segmenter._CanSegmenter__filler_byte = value
        assert CanSegmenter.filler_byte.fget(self.mock_can_segmenter) == value

    @pytest.mark.parametrize("value", ["something", 5.5])
    def test_filler_byte__set(self, value):
        CanSegmenter.filler_byte.fset(self.mock_can_segmenter, value)
        self.mock_validate_raw_byte.assert_called_once_with(value)
        assert self.mock_can_segmenter._CanSegmenter__filler_byte == value

    # __physical_segmentation

    @pytest.mark.parametrize("message_payload_size", [MAX_LONG_FF_DL_VALUE + 1, MAX_LONG_FF_DL_VALUE + 23])
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_physical_segmentation__too_long(self, mock_len, message_payload_size):
        mock_len.return_value = message_payload_size
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        with pytest.raises(CanSegmentationError):
            CanSegmenter._CanSegmenter__physical_segmentation(self=self.mock_can_segmenter, message=mock_message)
        mock_len.assert_called_once_with(mock_message.payload)

    @pytest.mark.parametrize(
        "message_payload_size, min_sf_dlc, min_dlc, dlc, physical_ai",
        [
            (2, 5, None, None, {"p1": 1, "p2": 2, "p3": 3}),
            (60, 4, 8, 8, {"abc": "something", "xyz": "else"}),
            (52, 12, 10, 12, {"abc": "something", "xyz": "else"}),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_physical_segmentation__sf_with_data_optimization(
        self, mock_len, message_payload_size, min_sf_dlc, min_dlc, dlc, physical_ai
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.return_value = min_sf_dlc
        self.mock_can_segmenter.use_data_optimization = True
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        self.mock_can_segmenter.min_dlc = min_dlc
        self.mock_can_segmenter.dlc = float("inf")
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert CanSegmenter._CanSegmenter__physical_segmentation(self.mock_can_segmenter, message=mock_message) == (
            self.mock_can_packet.return_value,
        )
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            dlc=dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            **physical_ai,
        )

    @pytest.mark.parametrize(
        "message_payload_size, min_sf_dlc, dlc, physical_ai",
        [(2, 8, 8, {"p1": 1, "p2": 2, "p3": 3}), (60, 10, 15, {"abc": "something", "xyz": "else"})],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_physical_segmentation__sf_without_data_optimization(
        self, mock_len, message_payload_size, min_sf_dlc, dlc, physical_ai
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.return_value = min_sf_dlc
        self.mock_can_segmenter.use_data_optimization = False
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        self.mock_can_segmenter.dlc = dlc
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert CanSegmenter._CanSegmenter__physical_segmentation(self.mock_can_segmenter, message=mock_message) == (
            self.mock_can_packet.return_value,
        )
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            dlc=dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            **physical_ai,
        )

    @pytest.mark.parametrize(
        "message_payload_size, min_sf_dlc, dlc, min_dlc, min_cf_dlc, last_dlc, ff_size, cf_size, physical_ai",
        [
            (60, 15, 8, None, 4, None, 4, 6, {"p1": 1, "p2": 2, "p3": 3}),
            (150, 15, 12, 8, 11, 11, 20, 21, {"abc": "something", "xyz": "else"}),
            (75, 15, 8, 4, 1, 4, 6, 7, {"abc": "something", "xyz": "else"}),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_physical_segmentation__ff_cf__with_data_optimization(
        self,
        mock_len,
        message_payload_size,
        min_sf_dlc,
        dlc,
        min_dlc,
        min_cf_dlc,
        last_dlc,
        ff_size,
        cf_size,
        physical_ai,
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.return_value = min_sf_dlc
        self.mock_get_consecutive_frame_min_dlc.return_value = min_cf_dlc
        self.mock_get_first_frame_payload_size.return_value = ff_size
        self.mock_get_consecutive_frame_max_payload_size.return_value = cf_size
        self.mock_can_segmenter.use_data_optimization = True
        self.mock_can_segmenter.dlc = dlc
        self.mock_can_segmenter.min_dlc = min_dlc
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.PHYSICAL, payload=range(message_payload_size)
        )
        cf_number = (message_payload_size - ff_size) // cf_size
        if (message_payload_size - ff_size) % cf_size:
            cf_number += 1
        assert CanSegmenter._CanSegmenter__physical_segmentation(
            self=self.mock_can_segmenter, message=mock_message
        ) == tuple([self.mock_can_packet.return_value] * (cf_number + 1))
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        last_cf_payload = (message_payload_size - ff_size) % cf_size
        if last_cf_payload == 0:
            last_cf_payload = cf_size
        ff_call = call(
            packet_type=CanPacketType.FIRST_FRAME,
            payload=mock_message.payload[:ff_size],
            dlc=self.mock_can_segmenter.dlc,
            data_length=message_payload_size,
            **physical_ai,
        )
        cf_calls = []
        for cf_i in range(cf_number - 1):
            cf_payload_i_start = ff_size + cf_i * cf_size
            cf_payload_i_stop = cf_payload_i_start + cf_size
            cf_call = call(
                packet_type=CanPacketType.CONSECUTIVE_FRAME,
                payload=mock_message.payload[cf_payload_i_start:cf_payload_i_stop],
                sequence_number=(cf_i + 1) % 0x10,
                dlc=self.mock_can_segmenter.dlc,
                filler_byte=self.mock_can_segmenter.filler_byte,
                **physical_ai,
            )
            cf_calls.append(cf_call)
        last_cf_call = call(
            packet_type=CanPacketType.CONSECUTIVE_FRAME,
            payload=mock_message.payload[-last_cf_payload:],
            dlc=last_dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            sequence_number=cf_number % 16,
            **physical_ai,
        )
        self.mock_can_packet.assert_has_calls([ff_call, *cf_calls, last_cf_call], any_order=False)

    @pytest.mark.parametrize(
        "message_payload_size, dlc, ff_size, cf_size, physical_ai",
        [
            (60, 15, 4, 6, {"p1": 1, "p2": 2, "p3": 3}),
            (150, 8, 20, 21, {"abc": "something", "xyz": "else"}),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_physical_segmentation__ff_cf__without_data_optimization(
        self, mock_len, message_payload_size, dlc, ff_size, cf_size, physical_ai
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.side_effect = ValueError
        self.mock_get_first_frame_payload_size.return_value = ff_size
        self.mock_get_consecutive_frame_max_payload_size.return_value = cf_size
        self.mock_can_segmenter.use_data_optimization = False
        self.mock_can_segmenter.dlc = dlc
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        mock_message = Mock(
            spec=UdsMessage, addressing_type=AddressingType.PHYSICAL, payload=range(message_payload_size)
        )
        cf_number = (message_payload_size - ff_size) // cf_size
        if (message_payload_size - ff_size) % cf_size:
            cf_number += 1
        assert CanSegmenter._CanSegmenter__physical_segmentation(
            self=self.mock_can_segmenter, message=mock_message
        ) == tuple([self.mock_can_packet.return_value] * (cf_number + 1))
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        self.mock_get_consecutive_frame_min_dlc.assert_not_called()
        last_cf_payload = (message_payload_size - ff_size) % cf_size
        if last_cf_payload == 0:
            last_cf_payload = cf_size
        ff_call = call(
            packet_type=CanPacketType.FIRST_FRAME,
            payload=mock_message.payload[:ff_size],
            dlc=self.mock_can_segmenter.dlc,
            data_length=message_payload_size,
            **physical_ai,
        )
        cf_calls = []
        for cf_i in range(cf_number - 1):
            cf_payload_i_start = ff_size + cf_i * cf_size
            cf_payload_i_stop = cf_payload_i_start + cf_size
            cf_call = call(
                packet_type=CanPacketType.CONSECUTIVE_FRAME,
                payload=mock_message.payload[cf_payload_i_start:cf_payload_i_stop],
                sequence_number=(cf_i + 1) % 0x10,
                dlc=self.mock_can_segmenter.dlc,
                filler_byte=self.mock_can_segmenter.filler_byte,
                **physical_ai,
            )
            cf_calls.append(cf_call)
        last_cf_call = call(
            packet_type=CanPacketType.CONSECUTIVE_FRAME,
            payload=mock_message.payload[-last_cf_payload:],
            dlc=self.mock_can_segmenter.dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            sequence_number=cf_number % 16,
            **physical_ai,
        )
        self.mock_can_packet.assert_has_calls([ff_call, *cf_calls, last_cf_call], any_order=False)

    # __functional_segmentation

    @pytest.mark.parametrize("message_payload_size", [8, 74])
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_functional_segmentation__too_long(self, mock_len, message_payload_size):
        mock_len.return_value = message_payload_size
        mock_is_too_long = Mock(return_value=True)
        self.mock_get_single_frame_min_dlc.return_value = MagicMock(__gt__=mock_is_too_long)
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL)
        with pytest.raises(CanSegmentationError):
            CanSegmenter._CanSegmenter__functional_segmentation(self=self.mock_can_segmenter, message=mock_message)
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        mock_is_too_long.assert_called_with(self.mock_can_segmenter.dlc)

    @pytest.mark.parametrize(
        "message_payload_size, dlc",
        [
            (75, 8),
            (120, 15),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_functional_segmentation__too_long_2(self, mock_len, message_payload_size, dlc):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.side_effect = ValueError()
        self.mock_can_segmenter.dlc = dlc
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL)
        with pytest.raises(CanSegmentationError):
            CanSegmenter._CanSegmenter__functional_segmentation(self=self.mock_can_segmenter, message=mock_message)
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )

    @pytest.mark.parametrize(
        "message_payload_size, min_sf_dlc, min_dlc, dlc, functional_ai",
        [
            (2, 5, None, None, {"p1": 1, "p2": 2, "p3": 3}),
            (60, 4, 8, 8, {"abc": "something", "xyz": "else"}),
            (52, 12, 10, 12, {"abc": "something", "xyz": "else"}),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_functional_segmentation__sf_with_data_optimization(
        self, mock_len, message_payload_size, min_sf_dlc, min_dlc, dlc, functional_ai
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.return_value = min_sf_dlc
        self.mock_can_segmenter.use_data_optimization = True
        self.mock_can_segmenter.addressing_information.tx_functional_params = functional_ai
        self.mock_can_segmenter.min_dlc = min_dlc
        self.mock_can_segmenter.dlc = float("inf")
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert CanSegmenter._CanSegmenter__functional_segmentation(self.mock_can_segmenter, message=mock_message) == (
            self.mock_can_packet.return_value,
        )
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            dlc=dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            **functional_ai,
        )

    @pytest.mark.parametrize(
        "message_payload_size, min_sf_dlc, dlc, functional_ai",
        [(2, 8, 8, {"p1": 1, "p2": 2, "p3": 3}), (60, 10, 15, {"abc": "something", "xyz": "else"})],
    )
    @patch(f"{SCRIPT_LOCATION}.len")
    def test_functional_segmentation__sf_without_data_optimization(
        self, mock_len, message_payload_size, min_sf_dlc, dlc, functional_ai
    ):
        mock_len.return_value = message_payload_size
        self.mock_get_single_frame_min_dlc.return_value = min_sf_dlc
        self.mock_can_segmenter.use_data_optimization = False
        self.mock_can_segmenter.addressing_information.tx_functional_params = functional_ai
        self.mock_can_segmenter.dlc = dlc
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert CanSegmenter._CanSegmenter__functional_segmentation(self.mock_can_segmenter, message=mock_message) == (
            self.mock_can_packet.return_value,
        )
        mock_len.assert_called_once_with(mock_message.payload)
        self.mock_get_single_frame_min_dlc.assert_called_once_with(
            addressing_format=self.mock_can_segmenter.addressing_format, payload_length=message_payload_size
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.SINGLE_FRAME,
            payload=mock_message.payload,
            dlc=dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            **functional_ai,
        )

    # is_desegmented_message

    @pytest.mark.parametrize("packets", ["some packets", range(4)])
    def test_is_desegmented_message__value_error(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = False
        with pytest.raises(ValueError):
            CanSegmenter.is_desegmented_message(self.mock_can_segmenter, packets=packets)
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock(), Mock()),
        ],
    )
    def test_is_desegmented_message__false__not_initial_packet(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = False
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is False
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(packet_type=CanPacketType.SINGLE_FRAME)],
            [Mock(packet_type=CanPacketType.SINGLE_FRAME), Mock()],
            (Mock(packet_type=CanPacketType.SINGLE_FRAME), Mock(), Mock()),
        ],
    )
    def test_is_desegmented_message__single_frame(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is (len(packets) == 1)
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock(), Mock()),
        ],
    )
    def test_is_desegmented_message__not_implemented_error(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        with pytest.raises(NotImplementedError):
            CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets)
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(packet_type=CanPacketType.FIRST_FRAME, payload=[0x12, 0x34], data_length=3),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=0, payload=[0x56]),
            ],
            (
                Mock(packet_type=CanPacketType.FIRST_FRAME, payload=bytearray(range(5)), data_length=20),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=bytearray(range(10))),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=3, payload=bytearray(range(5))),
            ),
        ],
    )
    def test_is_desegmented_message__first_frame__sequence_number_not_in_order(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is False
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=11, payload=range(4)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(7)),
                Mock(packet_type=Mock()),
            ],
            (
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=150, payload=[0xFF] * 10),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(50, 100)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=2, payload=range(150, 200)),
                Mock(packet_type=0xF),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=3, payload=range(50)),
            ),
        ],
    )
    def test_is_desegmented_message__first_frame__unexpected_packet(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is False
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=11, payload=range(4)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(6)),
            ],
            (
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=143, payload=[0xFF] * 10),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(50, 100)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=2, payload=range(150, 200)),
            ),
        ],
    )
    def test_is_desegmented_message__first_frame__too_little_packets(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is False
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=10, payload=range(4)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(6)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=2, payload=None),
            ],
            (
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=54, payload=[0xFF] * 10),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(50, 100)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=2, payload=range(150, 200)),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=3, payload=range(50)),
            ),
        ],
    )
    def test_is_desegmented_message__first_frame__too_many_packets(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is False
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=11, payload=range(4)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(7)),
            ],
            (
                Mock(packet_type=CanPacketType.FIRST_FRAME, data_length=150, payload=[0xFF] * 10),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=1, payload=range(50, 100)),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=2, payload=range(150, 200)),
                Mock(packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(packet_type=CanPacketType.CONSECUTIVE_FRAME, sequence_number=3, payload=range(50)),
            ),
        ],
    )
    def test_is_desegmented_message__first_frame__true(self, packets):
        self.mock_can_segmenter.is_supported_packets_sequence_type.return_value = True
        self.mock_is_initial_packet_type.return_value = True
        assert CanSegmenter.is_desegmented_message(self=self.mock_can_segmenter, packets=packets) is True
        self.mock_can_segmenter.is_supported_packets_sequence_type.assert_called_once_with(packets)
        self.mock_is_initial_packet_type.assert_called_once_with(packets[0].packet_type)

    # get_flow_control_packet

    @pytest.mark.parametrize(
        "flow_status, block_size, st_min, physical_ai",
        [
            (Mock(), Mock(), Mock(), {"p1": 1, "p2": 2, "p3": 3}),
            ("flow_status", "block_size", "st_min", {"abc": "something", "xyz": "else"}),
        ],
    )
    def test_get_flow_control_packet__data_optimization(self, flow_status, block_size, st_min, physical_ai):
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        self.mock_can_segmenter.use_data_optimization = True
        assert (
            CanSegmenter.get_flow_control_packet(
                self=self.mock_can_segmenter, flow_status=flow_status, block_size=block_size, st_min=st_min
            )
            == self.mock_can_packet.return_value
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.FLOW_CONTROL,
            dlc=None,
            filler_byte=self.mock_can_segmenter.filler_byte,
            flow_status=flow_status,
            block_size=block_size,
            st_min=st_min,
            **physical_ai,
        )

    @pytest.mark.parametrize(
        "flow_status, block_size, st_min, physical_ai",
        [
            (Mock(), Mock(), Mock(), {"p1": 1, "p2": 2, "p3": 3}),
            ("flow_status", "block_size", "st_min", {"abc": "something", "xyz": "else"}),
        ],
    )
    def test_get_flow_control_packet__no_data_optimization(self, flow_status, block_size, st_min, physical_ai):
        self.mock_can_segmenter.addressing_information.tx_physical_params = physical_ai
        self.mock_can_segmenter.use_data_optimization = False
        assert (
            CanSegmenter.get_flow_control_packet(
                self=self.mock_can_segmenter, flow_status=flow_status, block_size=block_size, st_min=st_min
            )
            == self.mock_can_packet.return_value
        )
        self.mock_can_packet.assert_called_once_with(
            packet_type=CanPacketType.FLOW_CONTROL,
            dlc=self.mock_can_segmenter.dlc,
            filler_byte=self.mock_can_segmenter.filler_byte,
            flow_status=flow_status,
            block_size=block_size,
            st_min=st_min,
            **physical_ai,
        )

    # desegmentation

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock()),
        ],
    )
    def test_desegmentation__segmentation_error(self, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = False
        with pytest.raises(CanSegmentationError):
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock()],
            (Mock(), Mock()),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__not_implemented(self, mock_isinstance, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.return_value = False
        with pytest.raises(NotImplementedError):
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)
        mock_isinstance.assert_called()

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=CanPacketRecord)],
            (Mock(spec=CanPacketRecord), Mock(spec=CanPacketRecord)),
        ],
    )
    def test_desegmentation__records(self, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        assert (
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
            == self.mock_uds_message_record.return_value
        )
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)
        self.mock_uds_message_record.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=CanPacket, packet_type=CanPacketType.SINGLE_FRAME)],
            (Mock(spec=CanPacket, packet_type=CanPacketType.SINGLE_FRAME),),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__definition__unsegmented_message(self, mock_isinstance, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.side_effect = lambda value, type_: (
            type_ == self.mock_can_packet and isinstance(value, CanPacket)
        )
        assert (
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
            == self.mock_uds_message.return_value
        )
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)
        self.mock_uds_message.assert_called_once_with(
            payload=packets[0].payload, addressing_type=packets[0].addressing_type
        )

    @pytest.mark.parametrize(
        "packets",
        [
            [
                Mock(spec=CanPacket, packet_type=CanPacketType.FIRST_FRAME, data_length=10, payload=range(4)),
                Mock(spec=CanPacket, packet_type=CanPacketType.CONSECUTIVE_FRAME, payload=range(4, 10)),
            ],
            (
                Mock(
                    spec=CanPacket,
                    packet_type=CanPacketType.FIRST_FRAME,
                    data_length=214,
                    payload=list(range(0, 100, 2)),
                ),
                Mock(spec=CanPacket, packet_type=CanPacketType.FLOW_CONTROL, payload=None),
                Mock(spec=CanPacket, packet_type=CanPacketType.CONSECUTIVE_FRAME, payload=list(range(100, 162))),
                Mock(spec=CanPacket, packet_type=CanPacketType.CONSECUTIVE_FRAME, payload=list(range(100, 162))),
                Mock(spec=CanPacket, packet_type=CanPacketType.CONSECUTIVE_FRAME, payload=list(range(0, 124, 2))),
            ),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__definitions__segmented_message(self, mock_isinstance, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.side_effect = lambda value, type_: (
            type_ == self.mock_can_packet and isinstance(value, CanPacket)
        )
        assert (
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
            == self.mock_uds_message.return_value
        )
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)
        total_payload = []
        for packet in packets:
            if packet.payload is not None:
                total_payload.extend(packet.payload)
        self.mock_uds_message.assert_called_once_with(
            payload=bytes(total_payload[: packets[0].data_length]), addressing_type=packets[0].addressing_type
        )

    @pytest.mark.parametrize(
        "packets",
        [
            [Mock(spec=CanPacket)],
            (Mock(spec=CanPacket), Mock(spec=CanPacket)),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_desegmentation__definitions__segmentation_error(self, mock_isinstance, packets):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        mock_isinstance.side_effect = lambda value, type_: (
            type_ == self.mock_can_packet and isinstance(value, CanPacket)
        )
        with pytest.raises(CanSegmentationError):
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
        self.mock_can_segmenter.is_desegmented_message.assert_called_once_with(packets)

    @pytest.mark.parametrize(
        "packets, warning_expected",
        [
            ([Mock(spec=CanPacketRecord, addressing_type=AddressingType.FUNCTIONAL)], False),
            (
                (
                    Mock(spec=CanPacketRecord, addressing_type=AddressingType.PHYSICAL),
                    Mock(spec=CanPacketRecord, addressing_type=AddressingType.PHYSICAL),
                ),
                False,
            ),
            (
                (
                    Mock(spec=CanPacketRecord, addressing_type=AddressingType.FUNCTIONAL),
                    Mock(spec=CanPacketRecord, addressing_type=AddressingType.FUNCTIONAL),
                ),
                True,
            ),
        ],
    )
    def test_desegmentation__functional_multiple_packets_warning(self, packets, warning_expected):
        self.mock_can_segmenter.is_desegmented_message.return_value = True
        assert (
            CanSegmenter.desegmentation(self=self.mock_can_segmenter, packets=packets)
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
            CanSegmenter.segmentation(self=self.mock_can_segmenter, message=message)
        mock_isinstance.assert_called_once_with(message, self.mock_uds_message)

    @pytest.mark.parametrize("message", [Mock(addressing_type=Mock()), Mock(addressing_type="weird addressing")])
    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__not_implemented_error(self, mock_isinstance, message):
        mock_isinstance.return_value = True
        with pytest.raises(NotImplementedError):
            CanSegmenter.segmentation(self=self.mock_can_segmenter, message=message)
        mock_isinstance.assert_called_once_with(message, self.mock_uds_message)

    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__functional(self, mock_isinstance):
        mock_isinstance.return_value = True
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.FUNCTIONAL)
        assert (
            CanSegmenter.segmentation(self=self.mock_can_segmenter, message=mock_message)
            == self.mock_can_segmenter._CanSegmenter__functional_segmentation.return_value
        )
        mock_isinstance.assert_called_once_with(mock_message, self.mock_uds_message)
        self.mock_can_segmenter._CanSegmenter__functional_segmentation.assert_called_once_with(mock_message)

    @patch(f"{SCRIPT_LOCATION}.isinstance")
    def test_segmentation__physical(self, mock_isinstance):
        mock_isinstance.return_value = True
        mock_message = Mock(spec=UdsMessage, addressing_type=AddressingType.PHYSICAL)
        assert (
            CanSegmenter.segmentation(self=self.mock_can_segmenter, message=mock_message)
            == self.mock_can_segmenter._CanSegmenter__physical_segmentation.return_value
        )
        mock_isinstance.assert_called_once_with(mock_message, self.mock_uds_message)
        self.mock_can_segmenter._CanSegmenter__physical_segmentation.assert_called_once_with(mock_message)


@pytest.mark.integration
class TestCanSegmenterIntegration:
    """Integration tests for `CanSegmenter` class."""

    # get_flow_control_packet

    @pytest.mark.parametrize(
        "flow_status, block_size, st_min",
        [
            (CanFlowStatus.Overflow, None, None),
            (CanFlowStatus.Wait, None, None),
            (CanFlowStatus.ContinueToSend, 0x00, 0xFF),
            (CanFlowStatus.ContinueToSend, 0xFF, 0x00),
        ],
    )
    def test_get_flow_control_packet(self, example_can_addressing_information, flow_status, block_size, st_min):
        can_segmenter = CanSegmenter(addressing_information=example_can_addressing_information)
        flow_control = can_segmenter.get_flow_control_packet(
            flow_status=flow_status, block_size=block_size, st_min=st_min
        )
        assert flow_control.addressing_format == example_can_addressing_information.ADDRESSING_FORMAT
        assert flow_control.addressing_type == AddressingType.PHYSICAL
        assert flow_control.packet_type == CanPacketType.FLOW_CONTROL
        assert flow_control.flow_status == flow_status
        if flow_status == CanFlowStatus.ContinueToSend:
            assert flow_control.block_size == block_size
            assert flow_control.st_min == st_min

    # segmentation and desegmentation

    @pytest.mark.parametrize(
        "uds_message",
        [
            UdsMessage(payload=bytearray([0x54]), addressing_type=AddressingType.PHYSICAL),
            UdsMessage(payload=(0x3E, 0x00), addressing_type=AddressingType.FUNCTIONAL),
            UdsMessage(payload=[0x62, *range(0xFF)], addressing_type=AddressingType.PHYSICAL),
        ],
    )
    def test_segmentation_desegmentation(self, example_can_segmenter, uds_message):
        segmented_packets = example_can_segmenter.segmentation(uds_message)
        assert example_can_segmenter.desegmentation(segmented_packets) == uds_message

    # desegmentation

    def test_desegmentation__functional_multiple_packets(self, example_can_segmenter):
        packets_params = {
            "addressing_format": CanAddressingFormat.NORMAL_ADDRESSING,
            "addressing_type": AddressingType.FUNCTIONAL,
            "can_id": 0x7DF,
            "dlc": 8,
        }
        packets = [
            CanPacket(packet_type=CanPacketType.FIRST_FRAME, payload=list(range(6)), data_length=9, **packets_params),
            CanPacket(
                packet_type=CanPacketType.CONSECUTIVE_FRAME, payload=[6, 7, 8], sequence_number=1, **packets_params
            ),
        ]
        assert example_can_segmenter.is_desegmented_message(packets) is True
        with pytest.warns(ValueWarning):
            uds_message = example_can_segmenter.desegmentation(packets)
        assert uds_message == UdsMessage(payload=list(range(9)), addressing_type=AddressingType.FUNCTIONAL)
