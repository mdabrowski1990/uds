"""Implementation of LIN Packet."""

__all__ = ["LinPacket"]

from typing import Any
from warnings import warn

from uds.addressing import AddressingType
from uds.packet import AbstractPacket
from uds.utilities import (
    InconsistencyError,
    RawBytesAlias,
    ValueWarning,
    bytes_to_hex,
    validate_nibble,
    validate_raw_byte,
    validate_raw_bytes,
)

from ..frame import DEFAULT_FILLER_BYTE, DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER, DiagnosticLinId
from .abstract_container import MAX_FF_DL, MAX_SF_DL, MIN_FF_DL, MIN_SF_DL, AbstractLinPacketContainer
from .lin_packet_type import LinPacketType
from .nad import BROADCAST_NAD, FUNCTIONAL_NAD, GO_TO_SLEEP_NAD


class LinPacket(AbstractLinPacketContainer, AbstractPacket):
    """
    Definition of a LIN Packet.

    Objects of this class act as a storage for all relevant attributes of a
    :ref:`LIN packet <knowledge-base-lin-packet>`.
    """

    def __init__(self, *,
                 packet_type: LinPacketType,
                 addressing_type: AddressingType,
                 lin_id: DiagnosticLinId,
                 nad: int,
                 **packet_type_specific_kwargs: Any) -> None:
        """
        Create a storage for a single LIN packet.

        :param packet_type: Type of this LIN packet.
        :param addressing_type: Addressing type for which this LIN packet is relevant.
        :param lin_id: Identifier of a LIN frame that carries this LIN packet.
        :param nad: Node Address value carried by this LIN packet.
        :param packet_type_specific_kwargs: Arguments that are specific for provided LIN Packet Type.

            - :parameter payload: (required for: SF, FF and CF)
                Payload of a diagnostic message that is carried by this LIN packet.
            - :parameter data_length: (required for: FF)
                Number of payload bytes of a diagnostic message initiated by this First Frame packet.
            - :parameter sequence_number: (required for: CF)
                Sequence number value of this Consecutive Frame.
            - :parameter filler_byte: (optional for: SF and CF)
                Filler Byte value to use for unused data bytes.
        """
        self.__lin_id: DiagnosticLinId
        self.__nad: int
        self.__addressing_type: AddressingType
        self.__packet_data: bytes
        self.set_addressing_information(addressing_type=addressing_type,
                                        lin_id=lin_id,
                                        nad=nad)
        self.set_packet_data(packet_type=packet_type,
                             **packet_type_specific_kwargs)

    def __str__(self) -> str:
        """Present object in string format."""
        return (f"{self.__class__.__name__}("
                f"payload={None if self.payload is None else bytes_to_hex(self.payload)}, "
                f"addressing_type={self.addressing_type}, "
                f"packet_type={self.packet_type}, "
                f"raw_frame_data={bytes_to_hex(self.raw_frame_data)}, "
                f"lin_id={self.lin_id})")

    @property
    def lin_id(self) -> DiagnosticLinId:
        """LIN Identifier (without parity bits) of a LIN frame that carries this LIN packet."""
        return self.__lin_id

    @property
    def raw_frame_data(self) -> bytes:
        """Raw data bytes of a LIN frame that carries this LIN packet."""
        return bytes([self.__nad]) + self.__packet_data

    @property
    def addressing_type(self) -> AddressingType:
        """Addressing type for which this LIN packet is relevant."""
        return self.__addressing_type

    def set_addressing_information(self, *,
                                   addressing_type: AddressingType,
                                   lin_id: DiagnosticLinId,
                                   nad: int) -> None:
        """
        Change addressing information for this LIN packet.

        This function enables to change an entire :ref:`Network Address Information <knowledge-base-n-ai>`.

        :param addressing_type: Addressing type for which this LIN packet is relevant.
        :param lin_id: Identifier of a LIN frame that carries this LIN packet.
        :param nad: Node Address value carried by this LIN packet.

            .. warning:: Broadcast NAD might be used with any addressing type, but a warning is always reported.
                It is physical addressing in principle, but the packet is sent to all Slave nodes at once.

        :raise ValueError: Provided NAD value is reserved for the Go-To-Sleep command.
        :raise InconsistencyError: Functional NAD was provided with other addressing type than functional.
        """
        validate_raw_byte(nad)
        if nad == GO_TO_SLEEP_NAD:
            raise ValueError("Provided NAD value is reserved for the Go-To-Sleep command. "
                             f"Actual value: {nad}.")
        validated_addressing_type = AddressingType.validate_member(addressing_type)
        validated_lin_id = DiagnosticLinId.validate_member(lin_id)
        if nad == FUNCTIONAL_NAD and validated_addressing_type != AddressingType.FUNCTIONAL:
            raise InconsistencyError("Functional NAD must be used with functional addressing. "
                                     f"Actual values: nad={nad}, addressing_type={validated_addressing_type}.")
        if nad == BROADCAST_NAD:
            warn(message="Broadcast NAD is used. The packet is addressed to all Slave nodes at once, "
                         "therefore their simultaneous responses might cause bus collisions.",
                 category=ValueWarning)
        self.__lin_id = validated_lin_id
        self.__addressing_type = validated_addressing_type
        self.__nad = nad

    def set_packet_data(self, *,
                        packet_type: LinPacketType,
                        **packet_type_specific_kwargs: Any) -> None:
        """
        Change packet type and data field of this LIN packet.

        This function enables to change an entire :ref:`Network Data Field <knowledge-base-n-data>` and
        :ref:`Network Protocol Control Information <knowledge-base-n-pci>` for
        a :ref:`LIN packet <knowledge-base-lin-packet>`.

        :param packet_type: Type of this LIN packet.
        :param packet_type_specific_kwargs: Arguments that are specific for provided LIN Packet Type.

            - :parameter payload: (required for: SF, FF and CF)
                Payload of a diagnostic message that is carried by this LIN packet.
            - :parameter data_length: (required for: FF)
                Number of payload bytes of a diagnostic message initiated by this First Frame packet.
            - :parameter sequence_number: (required for: CF)
                Sequence number value of this Consecutive Frame.
            - :parameter filler_byte: (optional for: SF and CF)
                Filler Byte value to use for unused data bytes.

        :raise NotImplementedError: There is missing implementation for the provided LIN Packet Type.
        """
        LinPacketType.validate_member(packet_type)
        if packet_type == LinPacketType.SINGLE_FRAME:
            self.__packet_data = self.__create_single_frame_data(**packet_type_specific_kwargs)
        elif packet_type == LinPacketType.FIRST_FRAME:
            self.__packet_data = self.__create_first_frame_data(**packet_type_specific_kwargs)
        elif packet_type == LinPacketType.CONSECUTIVE_FRAME:
            self.__packet_data = self.__create_consecutive_frame_data(**packet_type_specific_kwargs)
        else:
            raise NotImplementedError("There is missing implementation for the provided LIN Packet Type: "
                                      f"{packet_type}.")

    @staticmethod
    def __create_single_frame_data(payload: RawBytesAlias, filler_byte: int = DEFAULT_FILLER_BYTE) -> bytes:
        """
        Create Single Frame data bytes that follow NAD.

        :param payload: Payload to carry.
        :param filler_byte: Filler Byte value to use for unused data bytes.

        :raise ValueError: Number of payload bytes is out of SF_DL range.

        :return: Data bytes with N_PCI, SF_DL, payload and data padding.
        """
        validate_raw_byte(filler_byte)
        validate_raw_bytes(payload, allow_empty=True)
        sf_dl = len(payload)
        if not MIN_SF_DL <= sf_dl <= MAX_SF_DL:
            raise ValueError("Provided `payload` cannot be carried by a Single Frame. "
                             f"Expected: {MIN_SF_DL} <= payload length <= {MAX_SF_DL}. Actual length: {sf_dl}.")
        data = bytes([(LinPacketType.SINGLE_FRAME << 4) + sf_dl, *payload])
        return data.ljust(DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 1, bytes([filler_byte]))

    @staticmethod
    def __create_first_frame_data(payload: RawBytesAlias, data_length: int) -> bytes:
        """
        Create First Frame data bytes that follow NAD.

        :param payload: Payload to carry.
        :param data_length: Number of payload bytes of the whole diagnostic message.

        :raise TypeError: Provided value of data length is not int type.
        :raise ValueError: Data length is out of FF_DL range or payload does not fill the whole First Frame.

        :return: Data bytes with N_PCI, FF_DL and payload.
        """
        if not isinstance(data_length, int):
            raise TypeError(f"Provided value of `data_length` is not int type. Actual type: {type(data_length)}.")
        if not MIN_FF_DL <= data_length <= MAX_FF_DL:
            raise ValueError("Provided value of `data_length` is out of First Frame Data Length range. "
                             f"Expected: {MIN_FF_DL} <= data_length <= {MAX_FF_DL}. Actual value: {data_length}.")
        validate_raw_bytes(payload)
        payload_bytes_number = DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 3  # NAD, N_PCI and FF_DL
        if len(payload) != payload_bytes_number:
            raise ValueError("Provided `payload` does not fill a First Frame. "
                             f"Expected length: {payload_bytes_number}. Actual length: {len(payload)}.")
        return bytes([(LinPacketType.FIRST_FRAME << 4) + (data_length >> 8), data_length & 0xFF, *payload])

    @staticmethod
    def __create_consecutive_frame_data(payload: RawBytesAlias,
                                        sequence_number: int,
                                        filler_byte: int = DEFAULT_FILLER_BYTE) -> bytes:
        """
        Create Consecutive Frame data bytes that follow NAD.

        :param payload: Payload to carry.
        :param sequence_number: Sequence Number value to carry.
        :param filler_byte: Filler Byte value to use for unused data bytes.

        :raise ValueError: Payload has too many bytes to fit into a Consecutive Frame.

        :return: Data bytes with N_PCI, Sequence Number, payload and data padding.
        """
        validate_nibble(sequence_number)
        validate_raw_byte(filler_byte)
        validate_raw_bytes(payload)
        max_payload_bytes_number = DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 2  # NAD and N_PCI with Sequence Number
        if len(payload) > max_payload_bytes_number:
            raise ValueError("Provided `payload` cannot be carried by a Consecutive Frame. "
                             f"Expected: payload length <= {max_payload_bytes_number}. Actual length: {len(payload)}.")
        data = bytes([(LinPacketType.CONSECUTIVE_FRAME << 4) + sequence_number, *payload])
        return data.ljust(DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER - 1, bytes([filler_byte]))
