"""Abstract definition ."""

__all__ = ["AbstractLinPacketContainer", "LinPacketsContainersSequenceAlias"]

from abc import ABC, abstractmethod
from collections.abc import Sequence

from uds.addressing import AddressingType
from uds.packet.abstract_packet import AbstractPacketContainer

from .lin_packet_type import LinPacketType


class AbstractLinPacketContainer(AbstractPacketContainer, ABC):
    """Abstract definition of CAN Packets containers."""

    @property
    @abstractmethod
    def pid(self) -> int:  # TODO: enum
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
            return extract_sf_dl(raw_frame_data=self.raw_frame_data)
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return extract_ff_dl(raw_frame_data=self.raw_frame_data)
        if self.packet_type in {LinPacketType.CONSECUTIVE_FRAME}:
            return None
        raise NotImplementedError("There is missing implementation for the currently set CAN Packet Type: "
                                  f"{self.packet_type}.")

    @property
    def sequence_number(self) -> int | None:
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return extract_sequence_number(raw_frame_data=self.raw_frame_data)
        if self.packet_type in {LinPacketType.SINGLE_FRAME,
                                LinPacketType.FIRST_FRAME}:
            return None
        raise NotImplementedError("No handling for given CAN Packet Packet Type.")

    @property
    def addressing_type(self) -> AddressingType:
        """Addressing type for which this LIN packet is relevant."""
        # TODO

    @property
    def payload(self) -> bytes | None:
        if self.packet_type == LinPacketType.SINGLE_FRAME:
            return bytes(extract_single_frame_payload(raw_frame_data=self.raw_frame_data))
        if self.packet_type == LinPacketType.FIRST_FRAME:
            return bytes(extract_first_frame_payload(raw_frame_data=self.raw_frame_data))
        if self.packet_type == LinPacketType.CONSECUTIVE_FRAME:
            return bytes(extract_consecutive_frame_payload(raw_frame_data=self.raw_frame_data))
        raise NotImplementedError("No handling for given CAN Packet Packet Type.")


LinPacketsContainersSequenceAlias = Sequence[AbstractPacketContainer]
"""Alias for a sequence filled with LIN packet or packet record objects."""
