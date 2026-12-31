"""Implementation of Addressing Information handler for LIN bus."""

__all__ = ["LinAddressingInformation", "LINAddressingParams"]

from typing import Any, TypedDict

from uds.addressing import AbstractAddressingInformation, AddressingType
from uds.utilities import InconsistencyError, RawBytesAlias, validate_raw_bytes

from .frame import DiagnosticLinId
from .packet import AbstractLinPacketContainer


class LINAddressingParams(TypedDict, total=True):
    """:ref:`Addressing Information <knowledge-base-n-ai>` parameters collection for a single LIN Packet."""

    addressing_type: AddressingType
    lin_id: DiagnosticLinId
    nad: int


class LinAddressingInformation(AbstractAddressingInformation):
    """
    Addressing Information of LIN Entity (either server or client).

    .. note:: Master node transmits packets using Master Request frames and receives them in Slave Response frames.
        It is the other way around for Slave nodes.
    """

    class LinInputAIParams(TypedDict, total=True):
        """:ref:`Addressing Information <knowledge-base-n-ai>` configuration parameters."""

        lin_id: DiagnosticLinId
        nad: int

    def __init__(self,
                 rx_physical_params: LinInputAIParams,
                 tx_physical_params: LinInputAIParams,
                 rx_functional_params: LinInputAIParams,
                 tx_functional_params: LinInputAIParams) -> None:
        """
        Configure Addresses of UDS Entity (either a server or a client) for UDS over LIN communication.

        :param rx_physical_params: Addressing parameters for incoming physically addressed communication.
        :param tx_physical_params: Addressing parameters for outgoing physically addressed communication.
        :param rx_functional_params: Addressing parameters for incoming functionally addressed communication.
        :param tx_functional_params: Addressing parameters for outgoing functionally addressed communication.
        """
        super().__init__(rx_physical_params=rx_physical_params,
                         tx_physical_params=tx_physical_params,
                         rx_functional_params=rx_functional_params,
                         tx_functional_params=tx_functional_params)

    def _validate_addressing_information(self) -> None:
        """
        Validate Addressing Information parameters.

        :raise InconsistencyError: Provided values are not consistent with each other.
        """
        if self.rx_physical_params["lin_id"] != self.rx_functional_params["lin_id"]:
            raise InconsistencyError("The same LIN ID must be used for receiving physically and functionally addressed "
                                     "LIN packets.")
        if self.tx_physical_params["lin_id"] != self.tx_functional_params["lin_id"]:
            raise InconsistencyError("The same LIN ID must be used for transmitting physically and functionally "
                                     "addressed LIN packets.")
        if self.rx_physical_params["lin_id"] == self.tx_physical_params["lin_id"]:
            raise InconsistencyError("LIN ID used for transmission cannot be used for receiving too.")
        if self.rx_physical_params["nad"] == self.rx_functional_params["nad"]:
            raise InconsistencyError("Different NAD values must be used for receiving physically and functionally "
                                     "addressed LIN packets.")
        if self.tx_physical_params["nad"] == self.tx_functional_params["nad"]:
            raise InconsistencyError("Different NAD values must be used for transmitting physically and functionally "
                                     "addressed LIN packets.")

    @classmethod
    def validate_addressing_params(cls,  # type: ignore  # pylint: disable=arguments-differ
                                   addressing_type: AddressingType,
                                   lin_id: DiagnosticLinId,
                                   nad: int) -> LINAddressingParams:
        """
        Validate Addressing Information parameters of a LIN packet.

        :param addressing_type: Addressing type to validate.
        :param lin_id: LIN Identifier value to validate.
        :param nad: Node Address value to validate.

        :return: Normalized dictionary with the provided information.
        """
        AbstractLinPacketContainer.validate_nad(nad=nad, addressing_type=addressing_type)
        return LINAddressingParams(addressing_type=AddressingType.validate_member(addressing_type),
                                   lin_id=DiagnosticLinId.validate_member(lin_id),
                                   nad=nad)

    def is_input_packet(self,  # type: ignore  # pylint: disable=arguments-differ
                        lin_id: int,
                        raw_frame_data: RawBytesAlias,
                        **_: Any) -> AddressingType | None:
        """
        Check if a frame with provided attributes is an input packet for this UDS Entity.

        :param lin_id: LIN Identifier (without parity bits) of a LIN frame to check.
        :param raw_frame_data: Raw data bytes carried by a LIN frame to check.

        :return: Addressing Type used for transmission of this packet, None otherwise.
        """
        validate_raw_bytes(raw_frame_data, allow_empty=True)
        if not raw_frame_data:
            return None
        nad = raw_frame_data[0]
        for params in (self.rx_physical_params, self.rx_functional_params):
            if lin_id == params["lin_id"] and nad == params["nad"]:
                return params[self.ADDRESSING_TYPE_NAME]  # type: ignore
        return None
