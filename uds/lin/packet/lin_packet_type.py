"""LIN packet types definitions."""

__all__ = ["LinPacketType"]

from aenum import unique

from uds.packet.abstract_packet_type import AbstractPacketType

from .consecutive_frame import CONSECUTIVE_FRAME_N_PCI
from .first_frame import FIRST_FRAME_N_PCI
from .single_frame import SINGLE_FRAME_N_PCI


@unique
class LinPacketType(AbstractPacketType):
    """
    Definition of LIN packet types.

    :ref:`LIN packet types <knowledge-base-lin-n-pci>` are
    :ref:`Network Protocol Control Information (N_PCI) <knowledge-base-n-pci>` values that are specific for LIN bus.
    """

    SINGLE_FRAME: "LinPacketType" = SINGLE_FRAME_N_PCI  # type: ignore
    """LIN packet type (N_PCI) value of :ref:`Single Frame (SF) <knowledge-base-lin-single-frame>`."""
    FIRST_FRAME: "LinPacketType" = FIRST_FRAME_N_PCI  # type: ignore
    """LIN packet type (N_PCI) value of First Frame (FF) <knowledge-base-lin-first-frame>`."""
    CONSECUTIVE_FRAME: "LinPacketType" = CONSECUTIVE_FRAME_N_PCI  # type: ignore
    """LIN packet type (N_PCI) value of :ref:`Consecutive Frame (CF) <knowledge-base-lin-consecutive-frame>`."""

    @classmethod
    def is_initial_packet_type(cls, value: "LinPacketType") -> bool:
        """
        Check whether given argument is a CAN packet type that initiates a diagnostic message.

        :param value: Value to check.

        :return: True if given argument is a packet type that initiates a diagnostic message, else False.
        """
        return cls.validate_member(value) in (cls.SINGLE_FRAME, cls.FIRST_FRAME)
