from unittest.mock import Mock, patch

import pytest

from uds.addressing import AbstractAddressingInformation, AddressingType
from uds.lin import DiagnosticLinId
from uds.lin.addressing_information import InconsistencyError, LinAddressingInformation
from uds.lin.packet import BROADCAST_NAD, FUNCTIONAL_NAD, GO_TO_SLEEP_NAD

SCRIPT_LOCATION = "uds.lin.addressing_information"


class TestLinAddressingInformation:
    """Unit tests for `LinAddressingInformation` class."""

    def setup_method(self):
        self.mock_addressing_information = Mock(
            spec=LinAddressingInformation, ADDRESSING_TYPE_NAME=LinAddressingInformation.ADDRESSING_TYPE_NAME
        )
        # patching
        self._patcher_validate_raw_bytes = patch(f"{SCRIPT_LOCATION}.validate_raw_bytes")
        self.mock_validate_raw_bytes = self._patcher_validate_raw_bytes.start()
        self._patcher_validate_nad = patch(f"{SCRIPT_LOCATION}.AbstractLinPacketContainer.validate_nad")
        self.mock_validate_nad = self._patcher_validate_nad.start()
        self._patcher_validate_addressing_type = patch(f"{SCRIPT_LOCATION}.AddressingType.validate_member")
        self.mock_validate_addressing_type = self._patcher_validate_addressing_type.start()
        self._patcher_validate_lin_id = patch(f"{SCRIPT_LOCATION}.DiagnosticLinId.validate_member")
        self.mock_validate_lin_id = self._patcher_validate_lin_id.start()

    def teardown_method(self):
        self._patcher_validate_raw_bytes.stop()
        self._patcher_validate_nad.stop()
        self._patcher_validate_addressing_type.stop()
        self._patcher_validate_lin_id.stop()

    # inheritance

    def test_inheritance__abstract_addressing_information(self):
        assert issubclass(LinAddressingInformation, AbstractAddressingInformation)

    # __init__

    @pytest.mark.parametrize(
        "rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params",
        [
            (Mock(), Mock(), Mock(), Mock()),
            ("rx_physical", "tx_physical", "rx_functional", "tx_functional"),
        ],
    )
    @patch(f"{SCRIPT_LOCATION}.AbstractAddressingInformation.__init__")
    def test_init(
        self, mock_abstract_ai_init, rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params
    ):
        assert (
            LinAddressingInformation.__init__(
                self=self.mock_addressing_information,
                rx_physical_params=rx_physical_params,
                tx_physical_params=tx_physical_params,
                rx_functional_params=rx_functional_params,
                tx_functional_params=tx_functional_params,
            )
            is None
        )
        mock_abstract_ai_init.assert_called_once_with(
            rx_physical_params=rx_physical_params,
            tx_physical_params=tx_physical_params,
            rx_functional_params=rx_functional_params,
            tx_functional_params=tx_functional_params,
        )

    # _validate_addressing_information

    @pytest.mark.parametrize(
        "rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params",
        [
            # different LIN IDs for receiving
            (
                {"lin_id": 0x3D, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3E, "nad": 0x7E},
                {"lin_id": 0x3C, "nad": 0x7E},
            ),
            # different LIN IDs for transmitting
            (
                {"lin_id": 0x3D, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3D, "nad": 0x7E},
                {"lin_id": 0x3E, "nad": 0x7E},
            ),
            # the same LIN ID for receiving and transmitting
            (
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x7E},
                {"lin_id": 0x3C, "nad": 0x7E},
            ),
            # the same NAD for receiving
            (
                {"lin_id": 0x3D, "nad": 0x7F},
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3D, "nad": 0x7F},
                {"lin_id": 0x3C, "nad": 0x7E},
            ),
            # the same NAD for transmitting
            (
                {"lin_id": 0x3D, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x80},
                {"lin_id": 0x3D, "nad": 0x7E},
                {"lin_id": 0x3C, "nad": 0x80},
            ),
        ],
    )
    def test_validate_addressing_information__inconsistency_error(
        self, rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params
    ):
        self.mock_addressing_information.rx_physical_params = rx_physical_params
        self.mock_addressing_information.tx_physical_params = tx_physical_params
        self.mock_addressing_information.rx_functional_params = rx_functional_params
        self.mock_addressing_information.tx_functional_params = tx_functional_params
        with pytest.raises(InconsistencyError):
            LinAddressingInformation._validate_addressing_information(self.mock_addressing_information)

    @pytest.mark.parametrize(
        "rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params",
        [
            (
                {"lin_id": 0x3D, "nad": 0x01},
                {"lin_id": 0x3C, "nad": 0x01},
                {"lin_id": 0x3D, "nad": 0x7E},
                {"lin_id": 0x3C, "nad": 0x7E},
            ),
            (
                {"lin_id": 0x3C, "nad": 0x7F},
                {"lin_id": 0x3D, "nad": 0x7D},
                {"lin_id": 0x3C, "nad": 0x7E},
                {"lin_id": 0x3D, "nad": 0xFF},
            ),
        ],
    )
    def test_validate_addressing_information__valid(
        self, rx_physical_params, tx_physical_params, rx_functional_params, tx_functional_params
    ):
        self.mock_addressing_information.rx_physical_params = rx_physical_params
        self.mock_addressing_information.tx_physical_params = tx_physical_params
        self.mock_addressing_information.rx_functional_params = rx_functional_params
        self.mock_addressing_information.tx_functional_params = tx_functional_params
        assert LinAddressingInformation._validate_addressing_information(self.mock_addressing_information) is None

    # validate_addressing_params

    @pytest.mark.parametrize(
        "addressing_type, lin_id, nad",
        [
            (Mock(), Mock(), Mock()),
            (AddressingType.PHYSICAL, 0x3C, 0x12),
        ],
    )
    def test_validate_addressing_params(self, addressing_type, lin_id, nad):
        assert LinAddressingInformation.validate_addressing_params(
            addressing_type=addressing_type, lin_id=lin_id, nad=nad
        ) == {
            "addressing_type": self.mock_validate_addressing_type.return_value,
            "lin_id": self.mock_validate_lin_id.return_value,
            "nad": nad,
        }
        self.mock_validate_nad.assert_called_once_with(nad=nad, addressing_type=addressing_type)
        self.mock_validate_addressing_type.assert_called_once_with(addressing_type)
        self.mock_validate_lin_id.assert_called_once_with(lin_id)

    # is_input_packet

    @pytest.mark.parametrize("raw_frame_data", [b"", []])
    def test_is_input_packet__no_data(self, raw_frame_data):
        assert (
            LinAddressingInformation.is_input_packet(
                self.mock_addressing_information, lin_id=0x3C, raw_frame_data=raw_frame_data
            )
            is None
        )
        self.mock_validate_raw_bytes.assert_called_once_with(raw_frame_data, allow_empty=True)

    @pytest.mark.parametrize(
        "lin_id, raw_frame_data, expected_output",
        [
            (0x3C, b"\x12\x02\x3e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL),
            (0x3C, [0x7E, 0x02, 0x3E, 0x80, 0xFF, 0xFF, 0xFF, 0xFF], AddressingType.FUNCTIONAL),
            # other NAD
            (0x3C, b"\x13\x02\x3e\x00\xff\xff\xff\xff", None),
            (0x3C, b"\x7f\x02\x3e\x00\xff\xff\xff\xff", None),
            # other LIN ID
            (0x3D, b"\x12\x02\x3e\x00\xff\xff\xff\xff", None),
            (0x3D, b"\x7e\x02\x3e\x00\xff\xff\xff\xff", None),
        ],
    )
    def test_is_input_packet(self, lin_id, raw_frame_data, expected_output):
        self.mock_addressing_information.rx_physical_params = {
            "addressing_type": AddressingType.PHYSICAL,
            "lin_id": 0x3C,
            "nad": 0x12,
        }
        self.mock_addressing_information.rx_functional_params = {
            "addressing_type": AddressingType.FUNCTIONAL,
            "lin_id": 0x3C,
            "nad": 0x7E,
        }
        assert (
            LinAddressingInformation.is_input_packet(
                self.mock_addressing_information, lin_id=lin_id, raw_frame_data=raw_frame_data, other=Mock()
            )
            == expected_output
        )
        self.mock_validate_raw_bytes.assert_called_once_with(raw_frame_data, allow_empty=True)


@pytest.mark.integration
class TestLinAddressingInformationIntegration:
    """Integration tests for `LinAddressingInformation` class."""

    def setup_method(self):
        self.master_params = {
            "rx_physical_params": {"lin_id": DiagnosticLinId.SLAVE_RESPONSE, "nad": 0x12},
            "tx_physical_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": 0x12},
            "rx_functional_params": {"lin_id": DiagnosticLinId.SLAVE_RESPONSE, "nad": FUNCTIONAL_NAD},
            "tx_functional_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": FUNCTIONAL_NAD},
        }

    # __init__

    @pytest.mark.parametrize(
        "changed_params",
        [
            {},
            # raw values of LIN ID
            {
                "rx_physical_params": {"lin_id": 0x3D, "nad": 0x01},
                "rx_functional_params": {"lin_id": 0x3D, "nad": 0x7E},
            },
            # broadcast request with a response that carries NAD of a Slave
            {"tx_physical_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": BROADCAST_NAD}},
            {"tx_functional_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": BROADCAST_NAD}},
            # user defined NAD
            {
                "tx_physical_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": 0x80},
                "tx_functional_params": {"lin_id": DiagnosticLinId.MASTER_REQUEST, "nad": 0xFF},
            },
        ],
    )
    def test_init__valid(self, changed_params):
        self.master_params.update(changed_params)
        addressing_information = LinAddressingInformation(**self.master_params)
        for name, params in self.master_params.items():
            addressing_type = AddressingType.PHYSICAL if "physical" in name else AddressingType.FUNCTIONAL
            assert getattr(addressing_information, name) == {**params, "addressing_type": addressing_type}

    @pytest.mark.parametrize(
        "changed_params, error",
        [
            ({"tx_physical_params": {"lin_id": 0x3C, "nad": GO_TO_SLEEP_NAD}}, ValueError),
            ({"tx_physical_params": {"lin_id": 0x3C, "nad": 0x100}}, ValueError),
            ({"tx_physical_params": {"lin_id": 0x7D, "nad": 0x12}}, ValueError),
            ({"tx_physical_params": {"lin_id": 0x3C, "nad": FUNCTIONAL_NAD}}, InconsistencyError),
            ({"tx_functional_params": {"lin_id": 0x3C, "nad": 0x12}}, InconsistencyError),
            ({"rx_functional_params": {"lin_id": 0x3C, "nad": FUNCTIONAL_NAD}}, InconsistencyError),
            ({"tx_functional_params": {"lin_id": 0x3D, "nad": FUNCTIONAL_NAD}}, InconsistencyError),
            (
                {
                    "tx_physical_params": {"lin_id": 0x3D, "nad": 0x12},
                    "tx_functional_params": {"lin_id": 0x3D, "nad": FUNCTIONAL_NAD},
                },
                InconsistencyError,
            ),
            (
                {
                    "rx_physical_params": {"lin_id": 0x3D, "nad": 0x80},
                    "rx_functional_params": {"lin_id": 0x3D, "nad": 0x80},
                },
                InconsistencyError,
            ),
            (
                {
                    "tx_physical_params": {"lin_id": 0x3C, "nad": BROADCAST_NAD},
                    "tx_functional_params": {"lin_id": 0x3C, "nad": BROADCAST_NAD},
                },
                InconsistencyError,
            ),
        ],
    )
    def test_init__error(self, changed_params, error):
        self.master_params.update(changed_params)
        with pytest.raises(error):
            LinAddressingInformation(**self.master_params)

    # get_other_end

    def test_get_other_end(self):
        master = LinAddressingInformation(**self.master_params)
        slave = master.get_other_end()
        assert isinstance(slave, LinAddressingInformation)
        assert slave != master
        assert slave.rx_physical_params == master.tx_physical_params
        assert slave.tx_physical_params == master.rx_physical_params
        assert slave.rx_functional_params == master.tx_functional_params
        assert slave.tx_functional_params == master.rx_functional_params
        assert slave.get_other_end() == master

    # is_input_packet

    @pytest.mark.parametrize(
        "lin_id, raw_frame_data, master_output, slave_output",
        [
            (0x3C, b"\x12\x02\x3e\x00\xff\xff\xff\xff", None, AddressingType.PHYSICAL),
            (0x3C, b"\x7e\x02\x3e\x80\xff\xff\xff\xff", None, AddressingType.FUNCTIONAL),
            (0x3D, b"\x12\x02\x7e\x00\xff\xff\xff\xff", AddressingType.PHYSICAL, None),
            (0x3D, b"\x13\x02\x7e\x00\xff\xff\xff\xff", None, None),
            (0x10, b"\x12\x02\x7e\x00\xff\xff\xff\xff", None, None),
            (0x3C, b"", None, None),
        ],
    )
    def test_is_input_packet(self, lin_id, raw_frame_data, master_output, slave_output):
        master = LinAddressingInformation(**self.master_params)
        slave = master.get_other_end()
        assert master.is_input_packet(lin_id=lin_id, raw_frame_data=raw_frame_data) == master_output
        assert slave.is_input_packet(lin_id=lin_id, raw_frame_data=raw_frame_data) == slave_output
