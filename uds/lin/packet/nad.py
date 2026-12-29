"""Special values of Node Address (NAD) used by LIN packets."""

__all__ = ["GO_TO_SLEEP_NAD", "FUNCTIONAL_NAD", "BROADCAST_NAD"]

GO_TO_SLEEP_NAD: int = 0x00
""":ref:`NAD <knowledge-base-lin-nad>` value reserved for the Go-To-Sleep command."""
FUNCTIONAL_NAD: int = 0x7E
""":ref:`NAD <knowledge-base-lin-nad>` value used for
:ref:`functional addressing <knowledge-base-lin-functional-address>`."""
BROADCAST_NAD: int = 0x7F
""":ref:`NAD <knowledge-base-lin-nad>` value used for
:ref:`broadcast addressing <knowledge-base-lin-broadcast-address>`."""
