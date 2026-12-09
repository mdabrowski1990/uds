"""Abstract definition ."""

__all__ = ["AbstractLinPacketContainer", "LinPacketsContainersSequenceAlias"]

from abc import ABC, abstractmethod
from collections.abc import Sequence

from uds.addressing import AddressingType
from uds.packet.abstract_packet import AbstractPacketContainer
from uds.utilities import ByteEnum, ValidatedEnum

from .lin_packet_type import LinPacketType

MIN_SF_DL: int = 1
MAX_SF_DL: int = 6

MIN_FF_DL: int = 7
MAX_FF_DL: int = 0xFFF


class DiagnosticLinPid(ValidatedEnum, ByteEnum):
    MASTER_REQUEST: "DiagnosticLinPid" = 0x3C
    SLAVE_RESPONSE: "DiagnosticLinPid" = 0x3D


class AbstractLinPacketContainer(AbstractPacketContainer, ABC):
    """Abstract definition of CAN Packets containers."""

    @property
    @abstractmethod
    def pid(self) -> DiagnosticLinPid:
        """Value of LIN Protected Identifier."""

    @property
    @abstractmethod
    def raw_frame_data(self) -> bytes:
        """Raw data bytes of a CAN frame that carries this CAN packet."""

    @property
    def nad(self) -> int:
        return self.raw_frame_data[0]

    @property
    def packet_type(self) -> LinPacketType:
        """Type (N_PCI value) of this LIN packet."""
        return LinPacketType(self.raw_frame_data[1] >> 4)

    @property
    def data_length(self) -> int | None:
        if self.packet_type == LinPacketType.SINGLE_FRAME:
            return self.raw_frame_data[1] & 0xF
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return ((self.raw_frame_data[1] & 0xF) << 8) + self.raw_frame_data[2]
        if self.packet_type in {LinPacketType.CONSECUTIVE_FRAME}:
            return None
        raise NotImplementedError(f"Unknown LIN Packet Type: {self.packet_type}.")

    @property
    def sequence_number(self) -> int | None:
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return self.raw_frame_data[1] & 0xF
        return None

    @property
    def addressing_type(self) -> AddressingType:
        """Addressing type for which this LIN packet is relevant."""
        # TODO

    @property
    def payload(self) -> bytes | None:
        if self.packet_type == LinPacketType.SINGLE_FRAME:
            return bytes(self.raw_frame_data[2:])
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return bytes(self.raw_frame_data[3:])
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return bytes(self.raw_frame_data[2:])
        raise NotImplementedError(f"Unknown LIN Packet Type: {self.packet_type}.")


LinPacketsContainersSequenceAlias = Sequence[AbstractPacketContainer]
"""Alias for a sequence filled with LIN packet or packet record objects."""
