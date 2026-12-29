import pytest

from uds.lin.frame import DEFAULT_FILLER_BYTE, DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER, DiagnosticLinId
from uds.utilities import ByteEnum, ValidatedEnum


class TestDiagnosticLinId:
    """Unit tests for `DiagnosticLinId` class."""

    # inheritance

    def test_inheritance__validated_enum(self):
        assert issubclass(DiagnosticLinId, ValidatedEnum)

    def test_inheritance__byte_enum(self):
        assert issubclass(DiagnosticLinId, ByteEnum)


@pytest.mark.integration
class TestFrameIntegration:
    """Integration tests for LIN diagnostic frame definitions."""

    def test_constants(self):
        assert DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER == 8
        assert DEFAULT_FILLER_BYTE == 0xFF

    @pytest.mark.parametrize(
        "value, member",
        [
            (0x3C, DiagnosticLinId.MASTER_REQUEST),
            (0x3D, DiagnosticLinId.SLAVE_RESPONSE),
        ],
    )
    def test_validate_member__valid(self, value, member):
        assert DiagnosticLinId.validate_member(value) is member

    @pytest.mark.parametrize("value", [0x00, 0x3B, 0x3E, 0x7D])
    def test_validate_member__value_error(self, value):
        with pytest.raises(ValueError):
            DiagnosticLinId.validate_member(value)
