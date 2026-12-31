"""Abstract definition of a container for a LIN packet."""

__all__ = ["MIN_SF_DL", "MAX_SF_DL", "MIN_FF_DL", "MAX_FF_DL", "FF_PAYLOAD_SIZE", "CF_PAYLOAD_SIZE",
           "AbstractLinPacketContainer", "LinPacketsContainersSequenceAlias"]

from abc import ABC, abstractmethod
from collections.abc import Sequence

from uds.addressing import AddressingType
from uds.packet.abstract_packet import AbstractPacketContainer
from uds.utilities import InconsistencyError, validate_raw_byte

from ..frame import DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER, DiagnosticLinId
from .lin_packet_type import LinPacketType
from .nad import FUNCTIONAL_NAD, GO_TO_SLEEP_NAD, MAX_PHYSICAL_NAD, MIN_PHYSICAL_NAD

MIN_SF_DL: int = 1
"""Minimum value of :ref:`Single Frame Data Length (SF_DL) <knowledge-base-lin-single-frame-data-length>`."""
MAX_SF_DL: int = 6
"""Maximum value of :ref:`Single Frame Data Length (SF_DL) <knowledge-base-lin-single-frame-data-length>`."""
MIN_FF_DL: int = 7
"""Minimum value of :ref:`First Frame Data Length (FF_DL) <knowledge-base-lin-first-frame-data-length>`."""
MAX_FF_DL: int = 0xFFF
"""Maximum value of :ref:`First Frame Data Length (FF_DL) <knowledge-base-lin-first-frame-data-length>`."""
FF_PAYLOAD_SIZE: int = DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 3
"""Number of payload bytes carried by a First Frame (the other bytes carry NAD, N_PCI and FF_DL)."""
CF_PAYLOAD_SIZE: int = DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 2
"""Maximum number of payload bytes carried by a Consecutive Frame (the other bytes carry NAD, N_PCI and SN)."""


class AbstractLinPacketContainer(AbstractPacketContainer, ABC):
    """Abstract definition of LIN Packets containers."""

    @property
    @abstractmethod
    def lin_id(self) -> DiagnosticLinId:
        """LIN Identifier (without parity bits) of a LIN frame that carries this LIN packet."""

    @property  # noqa: vulture
    def lin_pid(self) -> int:
        """
        LIN Protected Identifier (PID) of a LIN frame that carries this LIN packet.

        :raise ValueError: LIN Identifier is not an identifier of a LIN diagnostic frame.
        """
        if self.lin_id == DiagnosticLinId.MASTER_REQUEST:
            return 0x3C
        if self.lin_id == DiagnosticLinId.SLAVE_RESPONSE:
            return 0x7D
        raise ValueError("LIN Identifier is not an identifier of a LIN diagnostic frame. "
                         f"Actual value: {self.lin_id}.")

    @property
    @abstractmethod
    def raw_frame_data(self) -> bytes:
        """Raw data bytes of a LIN frame that carries this LIN packet."""

    @property
    def nad(self) -> int:
        """:ref:`Node Address (NAD) <knowledge-base-lin-nad>` carried by this LIN packet."""
        return self.raw_frame_data[0]

    @property
    def packet_type(self) -> LinPacketType:
        """
        Type (N_PCI value) of this LIN packet.

        :raise ValueError: Value of N_PCI is not a defined LIN Packet Type.
        """
        return LinPacketType(self.raw_frame_data[1] >> 4)

    @property
    def data_length(self) -> int | None:
        """
        Payload bytes number of a diagnostic message that is carried by this LIN packet.

        Data length is only provided by packets of following types:

        - :ref:`Single Frame <knowledge-base-lin-single-frame>` -
          :ref:`Single Frame Data Length <knowledge-base-lin-single-frame-data-length>`
        - :ref:`First Frame <knowledge-base-lin-first-frame>` -
          :ref:`First Frame Data Length <knowledge-base-lin-first-frame-data-length>`

        None in other cases.

        :raise NotImplementedError: There is missing implementation for current LIN Packet Type.
        """
        if self.packet_type == LinPacketType.SINGLE_FRAME:
            return self.raw_frame_data[1] & 0xF
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return ((self.raw_frame_data[1] & 0xF) << 8) + self.raw_frame_data[2]
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return None
        raise NotImplementedError(f"No handling for given LIN Packet Type: {self.packet_type}.")

    @property
    def sequence_number(self) -> int | None:
        """
        Sequence Number carried by this LIN packet.

        :ref:`Sequence Number <knowledge-base-lin-sequence-number>` is only provided by
        :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` packets.

        None in other cases.
        """
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return self.raw_frame_data[1] & 0xF
        return None

    @property
    @abstractmethod
    def addressing_type(self) -> AddressingType:
        """Addressing type for which this LIN packet is relevant."""

    @property
    def payload(self) -> bytes | None:
        """
        Diagnostic message payload carried by this LIN packet.

        .. warning:: For :ref:`Consecutive Frames <knowledge-base-lin-consecutive-frame>` this value might contain
            additional filler bytes (they are not part of diagnostic message payload).
            The presence of filler bytes in :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`
            cannot be determined basing solely on the information contained in this packet object.

        :raise NotImplementedError: There is missing implementation for current LIN Packet Type.
        """
        if self.packet_type == LinPacketType.SINGLE_FRAME:
            return bytes(self.raw_frame_data[2:][:self.data_length])
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return bytes(self.raw_frame_data[3:])
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return bytes(self.raw_frame_data[2:])
        raise NotImplementedError(f"No handling for given LIN Packet Type: {self.packet_type}.")

    @staticmethod
    def validate_nad(nad: int, addressing_type: AddressingType) -> None:
        """
        Validate whether NAD value might be used by a LIN packet with given addressing type.

        :param nad: Node Address value to validate.
        :param addressing_type: Addressing type used with this NAD.

        :raise ValueError: Provided NAD value is reserved for the Go-To-Sleep command.
        :raise InconsistencyError: Provided NAD value must not be used with provided addressing type.
        """
        validate_raw_byte(nad)
        AddressingType.validate_member(addressing_type)
        if nad == GO_TO_SLEEP_NAD:
            raise ValueError("Provided NAD value is reserved for the Go-To-Sleep command. "
                             f"Actual value: {nad}.")
        if nad == FUNCTIONAL_NAD and addressing_type != AddressingType.FUNCTIONAL:
            raise InconsistencyError("Functional NAD must be used with functional addressing. "
                                     f"Actual values: nad={nad}, addressing_type={addressing_type}.")
        if MIN_PHYSICAL_NAD <= nad <= MAX_PHYSICAL_NAD and addressing_type != AddressingType.PHYSICAL:
            raise InconsistencyError("NAD of an individual Slave node must be used with physical addressing. "
                                     f"Actual values: nad={nad}, addressing_type={addressing_type}.")


LinPacketsContainersSequenceAlias = Sequence[AbstractLinPacketContainer]
"""Alias for a sequence filled with LIN packet or packet record objects."""
