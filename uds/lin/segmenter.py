"""Segmentation specific for LIN bus."""

__all__ = ["LinSegmentationError", "LinSegmenter"]

from warnings import warn

from uds.addressing import AbstractAddressingInformation, AddressingType
from uds.message import UdsMessage, UdsMessageRecord
from uds.packet import AbstractPacket, AbstractPacketRecord
from uds.segmentation import AbstractSegmenter, SegmentationError
from uds.utilities import ValueWarning, validate_raw_byte

from .addressing_information import LinAddressingInformation
from .frame import DEFAULT_FILLER_BYTE
from .packet import (
    CF_PAYLOAD_SIZE,
    FF_PAYLOAD_SIZE,
    MAX_FF_DL,
    MAX_SF_DL,
    LinPacket,
    LinPacketRecord,
    LinPacketsContainersSequenceAlias,
    LinPacketType,
)


class LinSegmentationError(SegmentationError):
    """Error during LIN bus specific segmentation or desegmentation."""


class LinSegmenter(AbstractSegmenter):
    """Segmenter class that provides utilities for segmentation and desegmentation specific for LIN bus."""

    def __init__(self, *,
                 addressing_information: LinAddressingInformation,
                 filler_byte: int = DEFAULT_FILLER_BYTE) -> None:
        """
        Configure LIN Segmenter.

        :param addressing_information: Addressing Information configuration of a node that is taking part in
            DoLIN communication.
        :param filler_byte: Filler byte value to use for unused data bytes in created LIN Packets during segmentation.
        """
        super().__init__(addressing_information=addressing_information)
        self.addressing_information: LinAddressingInformation
        self.filler_byte = filler_byte

    @property
    def supported_addressing_information_class(self) -> type[AbstractAddressingInformation]:
        """Addressing Information class supported by this segmenter."""
        return LinAddressingInformation

    @property
    def supported_packet_class(self) -> type[AbstractPacket]:
        """Packet class supported by LIN segmenter."""
        return LinPacket

    @property
    def supported_packet_record_class(self) -> type[AbstractPacketRecord]:
        """Packet Record class supported by LIN segmenter."""
        return LinPacketRecord

    @property
    def filler_byte(self) -> int:
        """Filler byte value to use for unused data bytes during segmentation."""
        return self.__filler_byte

    @filler_byte.setter
    def filler_byte(self, value: int) -> None:
        """
        Set value of filler byte to use for unused data bytes.

        :param value: Value to set.
        """
        validate_raw_byte(value)
        self.__filler_byte: int = value

    def __physical_segmentation(self, message: UdsMessage) -> tuple[LinPacket, ...]:
        """
        Segment physically addressed diagnostic message.

        :param message: UDS message to divide into packets.

        :raise LinSegmentationError: Provided diagnostic message cannot be segmented.

        :return: LIN packets that are an outcome of UDS message segmentation.
        """
        message_payload_size = len(message.payload)
        if message_payload_size > MAX_FF_DL:
            raise LinSegmentationError("Provided diagnostic message cannot be segmented to LIN Packets as it is too "
                                       "big to transmit it over LIN bus. "
                                       f"Maximal diagnostic message length: {MAX_FF_DL}. "
                                       f"Actual length: {message_payload_size}.")
        if message_payload_size <= MAX_SF_DL:
            single_frame = LinPacket(packet_type=LinPacketType.SINGLE_FRAME,
                                     payload=message.payload,
                                     filler_byte=self.filler_byte,
                                     **self.addressing_information.tx_physical_params)
            return (single_frame,)
        first_frame = LinPacket(packet_type=LinPacketType.FIRST_FRAME,
                                payload=message.payload[:FF_PAYLOAD_SIZE],
                                data_length=message_payload_size,
                                **self.addressing_information.tx_physical_params)
        consecutive_frames = []
        for cf_index, payload_i_start in enumerate(range(FF_PAYLOAD_SIZE, message_payload_size, CF_PAYLOAD_SIZE)):
            consecutive_frame = LinPacket(packet_type=LinPacketType.CONSECUTIVE_FRAME,
                                          payload=message.payload[payload_i_start:payload_i_start + CF_PAYLOAD_SIZE],
                                          sequence_number=(cf_index + 1) & 0xF,
                                          filler_byte=self.filler_byte,
                                          **self.addressing_information.tx_physical_params)
            consecutive_frames.append(consecutive_frame)
        return first_frame, *consecutive_frames

    def __functional_segmentation(self, message: UdsMessage) -> tuple[LinPacket, ...]:
        """
        Segment functionally addressed diagnostic message.

        :param message: UDS message to divide into packets.

        :raise LinSegmentationError: Provided diagnostic message cannot be segmented.

        :return: LIN packets that are an outcome of UDS message segmentation.
        """
        message_payload_size = len(message.payload)
        if message_payload_size > MAX_SF_DL:
            raise LinSegmentationError("Provided diagnostic message cannot be segmented using functional addressing "
                                       "as it will not fit into a Single Frame. "
                                       f"Maximal diagnostic message length: {MAX_SF_DL}. "
                                       f"Actual length: {message_payload_size}.")
        single_frame = LinPacket(packet_type=LinPacketType.SINGLE_FRAME,
                                 payload=message.payload,
                                 filler_byte=self.filler_byte,
                                 **self.addressing_information.tx_functional_params)
        return (single_frame,)

    def is_desegmented_message(self,
                               packets: LinPacketsContainersSequenceAlias) -> bool:  # type: ignore
        """
        Check whether provided packets are full sequence of packets that form exactly one diagnostic message.

        .. note:: Addressing type is not compared between packets, because it cannot always be unambiguously determined
            for received packets. The first packet determines addressing type of the whole message.

        :param packets: Packets sequence to check.

        :raise ValueError: Provided value is not LIN packets sequence.
        :raise NotImplementedError: There is missing implementation for the provided initial packet type.

        :return: True if the packets form exactly one diagnostic message.
            False if there are missing, additional or inconsistent (e.g. two packets that initiate a message,
            packets with different LIN ID or NAD) packets.
        """
        if not self.is_supported_packets_sequence_type(packets):
            raise ValueError("Provided packets are not consistent LIN Packets sequence.")
        if not LinPacketType.is_initial_packet_type(packets[0].packet_type):
            return False
        if len({(packet.lin_id, packet.nad) for packet in packets}) != 1:
            return False
        if packets[0].packet_type == LinPacketType.SINGLE_FRAME:
            return len(packets) == 1
        if packets[0].packet_type == LinPacketType.FIRST_FRAME:
            total_payload_size: int = packets[0].data_length  # type: ignore
            payload_bytes_found = len(packets[0].payload)  # type: ignore
            sequence_number = 1
            for following_packet in packets[1:]:
                if (payload_bytes_found >= total_payload_size
                        or following_packet.packet_type != LinPacketType.CONSECUTIVE_FRAME
                        or following_packet.sequence_number != sequence_number):
                    return False
                payload_bytes_found += len(following_packet.payload)  # type: ignore
                sequence_number = (sequence_number + 1) & 0xF
            return payload_bytes_found >= total_payload_size
        raise NotImplementedError("There is missing implementation for the LIN Packet of provided type: "
                                  f"{packets[0].packet_type}.")

    def desegmentation(self,
                       packets: LinPacketsContainersSequenceAlias) -> UdsMessage | UdsMessageRecord:  # type: ignore
        """
        Perform desegmentation of LIN packets.

        .. warning:: Functionally addressed messages must be carried by a Single Frame.
            If they are carried by multiple packets, they are still desegmented, but a warning is reported.

        :param packets: LIN packets to desegment into UDS message.

        :raise ValueError: Provided value is not LIN packets sequence.
        :raise LinSegmentationError: Provided packets are not a complete packets sequence that form
            a diagnostic message.
        :raise NotImplementedError: There is missing implementation for the provided LIN Packets type.

        :return: A diagnostic message that is an outcome of LIN packets desegmentation.
        """
        if not self.is_desegmented_message(packets):
            raise LinSegmentationError("Provided packets are not a complete packets sequence.")
        if packets[0].addressing_type == AddressingType.FUNCTIONAL and len(packets) > 1:
            warn(message="Functionally addressed message was carried by multiple LIN packets. "
                         "Only Single Frame is allowed for functional addressing.",
                 category=ValueWarning)
        if isinstance(packets[0], LinPacketRecord):
            return UdsMessageRecord(packets)  # type: ignore
        if isinstance(packets[0], LinPacket):
            payload_bytes = bytearray()
            for packet in packets:
                payload_bytes += packet.payload  # type: ignore
            return UdsMessage(payload=payload_bytes[:packets[0].data_length],
                              addressing_type=packets[0].addressing_type)
        raise NotImplementedError("Missing implementation for the provided LIN Packet type.")

    def segmentation(self, message: UdsMessage) -> tuple[LinPacket, ...]:
        """
        Perform segmentation of a diagnostic message.

        .. note:: Messages sent with the broadcast NAD are segmented according to their addressing type
            (functionally addressed messages must fit into a Single Frame).

        :param message: UDS message to divide into packets.

        :raise TypeError: Provided value is not instance of UdsMessage class.
        :raise NotImplementedError: There is missing implementation for the Addressing Type used by
            the provided message.

        :return: LIN packets that are an outcome of UDS message segmentation.
        """
        if not isinstance(message, UdsMessage):
            raise TypeError(f"Provided value is not instance of UdsMessage class. Actual type: {type(message)}.")
        if message.addressing_type == AddressingType.PHYSICAL:
            return self.__physical_segmentation(message)
        if message.addressing_type == AddressingType.FUNCTIONAL:
            return self.__functional_segmentation(message)
        raise NotImplementedError("Unhandled addressing type.")
