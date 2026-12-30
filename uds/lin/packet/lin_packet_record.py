"""LIN bus specific implementation of packets records."""

__all__ = ["LinPacketRecord", "LinFrameAlias"]

from datetime import datetime
from typing import Any

from uds.addressing import AddressingType, TransmissionDirection
from uds.packet import AbstractPacketRecord
from uds.utilities import InconsistencyError, ReassignmentError, bytes_to_hex

from ..frame import DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER, DiagnosticLinId
from .abstract_container import MAX_FF_DL, MAX_SF_DL, MIN_FF_DL, MIN_SF_DL, AbstractLinPacketContainer
from .lin_packet_type import LinPacketType

LinFrameAlias = object
"""Alias of supported LIN frames objects.

.. note:: No LIN bus manager is supported yet, therefore LIN packet records cannot be created."""


class LinPacketRecord(AbstractLinPacketContainer, AbstractPacketRecord):
    """
    Definition of a LIN packet record.

    Objects of this class act as a storage for historic information about transmitted or received
    :ref:`LIN packet <knowledge-base-lin-packet>`.
    """

    def __init__(self, *,
                 frame: LinFrameAlias,
                 addressing_type: AddressingType,
                 direction: TransmissionDirection,
                 transmission_time: datetime,
                 transmission_timestamp: float,
                 transmission_native_timestamp: float | None) -> None:
        """
        Create a record of historic information about a LIN packet that was either received or transmitted.

        :param frame: Either received or transmitted LIN frame that carried this LIN Packet.
        :param addressing_type: Addressing type for which this LIN packet is relevant.
        :param direction: Information whether this packet was transmitted or received.
        :param transmission_time: Wall-clock time at which the packet was transmitted or received
        :param transmission_timestamp: Monotonic timestamp associated with the packet transmission or reception.
        :param transmission_native_timestamp: Timestamp provided by the underlying network manager.
        """
        self.addressing_type = addressing_type
        super().__init__(frame=frame,
                         direction=direction,
                         transmission_time=transmission_time,
                         transmission_timestamp=transmission_timestamp,
                         transmission_native_timestamp=transmission_native_timestamp)

    def __str__(self) -> str:
        """Present object in string format."""
        return (f"{self.__class__.__name__}("
                f"raw_frame_data={bytes_to_hex(self.raw_frame_data)}, "
                f"lin_id={self.lin_id}, "
                f"addressing_type={self.addressing_type}, "
                f"direction={self.direction}, "
                f"packet_type={self.packet_type}, "
                f"payload={None if self.payload is None else bytes_to_hex(self.payload)}, "
                f"transmission_time={self.transmission_time}, "
                f"transmission_timestamp={self.transmission_timestamp}, "
                f"transmission_native_timestamp={self.transmission_native_timestamp})")

    @property
    def lin_id(self) -> DiagnosticLinId:
        """
        LIN Identifier (without parity bits) of a LIN frame that carried this LIN packet.

        :raise NotImplementedError: There is missing implementation for the stored LIN frame object type.
        """
        raise NotImplementedError("LIN Identifier cannot be extracted from a LIN frame object, "
                                  "because no LIN bus manager is supported yet. "
                                  f"Actual frame type: {type(self.frame)}.")

    @property
    def raw_frame_data(self) -> bytes:
        """
        Raw data bytes of a LIN frame that carried this LIN packet.

        :raise NotImplementedError: There is missing implementation for the stored LIN frame object type.
        """
        raise NotImplementedError("Raw data bytes cannot be extracted from a LIN frame object, "
                                  "because no LIN bus manager is supported yet. "
                                  f"Actual frame type: {type(self.frame)}.")

    @property
    def addressing_type(self) -> AddressingType:
        """Addressing type over which this LIN packet was transmitted."""
        return self.__addressing_type

    @addressing_type.setter
    def addressing_type(self, value: AddressingType) -> None:
        """
        Set addressing type over which this LIN packet was transmitted.

        :param value: Value of addressing type.

        :raise ReassignmentError: An attempt to change the value after object creation.
        """
        if hasattr(self, "_LinPacketRecord__addressing_type"):
            raise ReassignmentError("Value of 'addressing_type' attribute cannot be changed once set.")
        self.__addressing_type = AddressingType.validate_member(value)

    @staticmethod
    def _validate_frame(value: Any) -> None:
        """
        Validate a LIN frame argument.

        .. note:: No LIN bus manager is supported yet, therefore any object is accepted.

        :param value: Value to validate.
        """

    def _validate_attributes(self) -> None:
        """
        Validate whether attributes that were set are a valid for a LIN Packet record.

        :raise ValueError: Frame is not a LIN diagnostic frame.
        :raise InconsistencyError: Frame carries SF_DL or FF_DL value that is out of range.
        """
        DiagnosticLinId.validate_member(self.lin_id)
        if len(self.raw_frame_data) != DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER:
            raise ValueError("Provided LIN Frame has incorrect number of data bytes. "
                             f"Expected: {DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER}. "
                             f"Actual value: {len(self.raw_frame_data)}.")
        self.validate_nad(nad=self.nad, addressing_type=self.addressing_type)
        packet_type = LinPacketType.validate_member(self.packet_type)
        if packet_type == LinPacketType.SINGLE_FRAME:
            self.__validate_data_length(min_value=MIN_SF_DL, max_value=MAX_SF_DL)
        elif packet_type == LinPacketType.FIRST_FRAME:
            self.__validate_data_length(min_value=MIN_FF_DL, max_value=MAX_FF_DL)

    def __validate_data_length(self, min_value: int, max_value: int) -> None:
        """
        Validate data length value (either SF_DL or FF_DL) carried by the frame.

        :param min_value: Minimum allowed value.
        :param max_value: Maximum allowed value.

        :raise InconsistencyError: Data length value is out of range.
        """
        data_length: int = self.data_length  # type: ignore
        if not min_value <= data_length <= max_value:
            raise InconsistencyError("Data length carried by the LIN Frame is out of range. "
                                     f"Expected: {min_value} <= data length <= {max_value}. "
                                     f"Actual value: {data_length}.")
