"""Special values of Node Address (NAD) used by LIN packets."""

__all__ = ["GO_TO_SLEEP_NAD", "MIN_PHYSICAL_NAD", "MAX_PHYSICAL_NAD", "FUNCTIONAL_NAD", "BROADCAST_NAD"]

GO_TO_SLEEP_NAD: int = 0x00
""":ref:`NAD <knowledge-base-lin-nad>` value reserved for the Go-To-Sleep command."""
MIN_PHYSICAL_NAD: int = 0x01
"""Minimum :ref:`NAD <knowledge-base-lin-nad>` value assigned to an individual Slave node
(:ref:`physical addressing <knowledge-base-lin-physical-address>`)."""
MAX_PHYSICAL_NAD: int = 0x7D
"""Maximum :ref:`NAD <knowledge-base-lin-nad>` value assigned to an individual Slave node
(:ref:`physical addressing <knowledge-base-lin-physical-address>`)."""
FUNCTIONAL_NAD: int = 0x7E
""":ref:`NAD <knowledge-base-lin-nad>` value used for
:ref:`functional addressing <knowledge-base-lin-functional-address>`."""
BROADCAST_NAD: int = 0x7F
""":ref:`NAD <knowledge-base-lin-nad>` value used for
:ref:`broadcast addressing <knowledge-base-lin-broadcast-address>`."""

# NAD values in range 0x80–0xFF, can be used for both physical and functional addressing
