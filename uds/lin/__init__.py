"""A sub-package with LIN bus specific implementation."""

from .frame import DEFAULT_FILLER_BYTE, DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER, DiagnosticLinId
from .packet import LinPacket, LinPacketRecord, LinPacketType
