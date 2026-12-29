"""Abstract definition of a container for a LIN packet."""

__all__ = ["MIN_SF_DL", "MAX_SF_DL", "MIN_FF_DL", "MAX_FF_DL",
           "AbstractLinPacketContainer", "LinPacketsContainersSequenceAlias"]

from abc import ABC, abstractmethod
from collections.abc import Sequence

from uds.addressing import AddressingType
from uds.packet.abstract_packet import AbstractPacketContainer

from ..frame import DiagnosticLinId
from .lin_packet_type import LinPacketType

MIN_SF_DL: int = 1
"""Minimum value of :ref:`Single Frame Data Length (SF_DL) <knowledge-base-lin-single-frame-data-length>`."""
MAX_SF_DL: int = 6
"""Maximum value of :ref:`Single Frame Data Length (SF_DL) <knowledge-base-lin-single-frame-data-length>`."""
MIN_FF_DL: int = 7
"""Minimum value of :ref:`First Frame Data Length (FF_DL) <knowledge-base-lin-first-frame-data-length>`."""
MAX_FF_DL: int = 0xFFF
"""Maximum value of :ref:`First Frame Data Length (FF_DL) <knowledge-base-lin-first-frame-data-length>`."""


class AbstractLinPacketContainer(AbstractPacketContainer, ABC):
    """Abstract definition of LIN Packets containers."""

    @property
    @abstractmethod
    def lin_id(self) -> DiagnosticLinId:
        """LIN Identifier (without parity bits) of a LIN frame that carries this LIN packet."""

    @property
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


LinPacketsContainersSequenceAlias = Sequence[AbstractLinPacketContainer]
"""Alias for a sequence filled with LIN packet or packet record objects."""
