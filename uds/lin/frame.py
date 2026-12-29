"""Definitions of LIN diagnostic frame fields."""

__all__ = ["DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER", "DiagnosticLinId"]

from aenum import unique

from uds.utilities import ByteEnum, ValidatedEnum

DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER: int = 8
"""Number of data bytes carried by every LIN diagnostic frame."""


@unique
class DiagnosticLinId(ValidatedEnum, ByteEnum):
    """
    Identifier (ID) values of LIN diagnostic frames.

    .. note:: These are 6-bit frame identifiers without parity bits. Protected Identifier (PID),
        which also contains 2 parity bits, is transmitted in :ref:`LIN Header <knowledge-base-lin-header>`.
    """

    MASTER_REQUEST: "DiagnosticLinId" = 0x3C  # type: ignore
    """Identifier of Master Request frame."""
    SLAVE_RESPONSE: "DiagnosticLinId" = 0x3D  # type: ignore
    """Identifier of Slave Response frame."""
