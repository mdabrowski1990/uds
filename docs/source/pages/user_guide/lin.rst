.. _implementation-dolin:

Diagnostics over LIN
====================
This part of the documentation explains the implementation of the
:ref:`Diagnostics over LIN (DoLIN) <knowledge-base-dolin>` protocol.

DoLIN implementation is located in the :mod:`uds.lin` sub-package and divided into smaller modules
each handling one of the following features:

- `Frame`_
- `Packet`_

.. warning:: DoLIN implementation is under development.
  Segmentation and transport (sending and receiving) of :ref:`LIN Packets <knowledge-base-lin-packet>`
  are not supported yet.


Frame
-----
LIN diagnostic communication uses only two :ref:`LIN Frames <knowledge-base-lin-frame>` with fixed identifiers and
data field length.
The definitions related to these frames can be found in :mod:`uds.lin.frame` module.

Constants:

- :data:`~uds.lin.frame.DIAGNOSTIC_FRAME_DATA_BYTES_NUMBER` - number of data bytes carried by each diagnostic frame (8)
- :data:`~uds.lin.frame.DEFAULT_FILLER_BYTE` - default value (0xFF) that is used to fill unused data bytes


DiagnosticLinId
```````````````
:class:`~uds.lin.frame.DiagnosticLinId` is an enum with identifiers of all LIN diagnostic frames defined:

- :attr:`~uds.lin.frame.DiagnosticLinId.MASTER_REQUEST` (0x3C) - frame transmitted by the Master node
- :attr:`~uds.lin.frame.DiagnosticLinId.SLAVE_RESPONSE` (0x3D) - frame with a response transmitted by a Slave node

Methods:

- :meth:`~uds.utilities.enums.ValidatedEnum.is_member`
- :meth:`~uds.utilities.enums.ValidatedEnum.validate_member`

.. note:: The values are LIN Identifiers (without parity bits).
  Use :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.lin_pid` attribute of a packet
  to get the value of Protected Identifier (PID).

**Example code:**

  .. code-block::  python

    import uds

    # check if provided value is an identifier of a LIN diagnostic frame
    uds.lin.DiagnosticLinId.is_member(0x3C)  # True
    uds.lin.DiagnosticLinId.is_member(0x10)  # False

    # convert a valid value to enum member
    uds.lin.DiagnosticLinId.validate_member(0x3D)  # uds.lin.DiagnosticLinId.SLAVE_RESPONSE

    # check invalid value
    uds.lin.DiagnosticLinId.validate_member(0x10)  # raises ValueError


.. _implementation-lin-packet:

Packet
------
Packet implementation for LIN is located in :mod:`uds.lin.packet` sub-package. It is divided into the following parts:

- `LinPacketType`_
- `Node Address`_
- `AbstractLinPacketContainer`_
- `LinPacket`_
- `LinPacketRecord`_


LinPacketType
`````````````
:class:`~uds.lin.packet.lin_packet_type.LinPacketType` is an enum with all
:ref:`Network Protocol Control Information (N_PCI) values for Diagnostics over LIN <knowledge-base-lin-n-pci>` defined.

Methods:

- :meth:`~uds.lin.packet.lin_packet_type.LinPacketType.is_initial_packet_type`
- :meth:`~uds.utilities.enums.ExtendableEnum.add_member`
- :meth:`~uds.utilities.enums.ValidatedEnum.is_member`
- :meth:`~uds.utilities.enums.ValidatedEnum.validate_member`


Node Address
````````````
Special values of :ref:`Node Address (NAD) <knowledge-base-lin-nad>` are defined in :mod:`uds.lin.packet.nad` module.
The following rules are checked whenever a LIN packet or a LIN packet record is created:

- :data:`~uds.lin.packet.nad.GO_TO_SLEEP_NAD` (0x00) - never accepted, as it is reserved for the Go-To-Sleep command
- :data:`~uds.lin.packet.nad.FUNCTIONAL_NAD` (0x7E) - accepted only with
  :ref:`functional addressing <knowledge-base-lin-functional-address>`
- :data:`~uds.lin.packet.nad.BROADCAST_NAD` (0x7F) - accepted with any addressing type, see
  :ref:`broadcast addressing <knowledge-base-lin-broadcast-address>`

.. warning:: Creating a :class:`~uds.lin.packet.lin_packet.LinPacket` object with the broadcast NAD causes
  :class:`~uds.utilities.custom_warnings.ValueWarning` to be reported, because simultaneous responses from multiple
  Slave nodes might cause bus collisions.


AbstractLinPacketContainer
``````````````````````````
:class:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer` class defines attributes of container for
all parameters used by :ref:`LIN Packets <knowledge-base-lin-packet>`. It also contains implementation for multiple
parameters extractions. It is a move to avoid repeating similar code in both
:class:`~uds.lin.packet.lin_packet.LinPacket` and :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` classes.

.. warning:: **A user shall not use**
  :class:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer`
  **directly** as this is `an abstract class <https://en.wikipedia.org/wiki/Abstract_type>`_.


LinPacket
`````````
:class:`~uds.lin.packet.lin_packet.LinPacket` class defines a structure for
:ref:`LIN Packets <knowledge-base-lin-packet>` information. It is located in :mod:`uds.lin.packet.lin_packet`.

Attributes:

- :attr:`~uds.lin.packet.lin_packet.LinPacket.lin_id`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.lin_pid`
- :attr:`~uds.lin.packet.lin_packet.LinPacket.raw_frame_data`
- :attr:`~uds.lin.packet.lin_packet.LinPacket.addressing_type`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.nad`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.packet_type`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.data_length`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.sequence_number`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.payload`

Methods:

- :meth:`~uds.lin.packet.lin_packet.LinPacket.set_addressing_information`
- :meth:`~uds.lin.packet.lin_packet.LinPacket.set_packet_data`
- :meth:`~uds.lin.packet.lin_packet.LinPacket.__init__`
- :meth:`~uds.lin.packet.lin_packet.LinPacket.__str__`

Parameters that have to be provided upon an object creation depend on the packet type:

+-------------------+------------------------+---------------------+----------------------+-----------------+
| Packet Type       | ``payload``            | ``data_length``     | ``sequence_number``  | ``filler_byte`` |
+===================+========================+=====================+======================+=================+
| Single Frame      | required (1-6 bytes)   | not allowed         | not allowed          | optional        |
+-------------------+------------------------+---------------------+----------------------+-----------------+
| First Frame       | required (5 bytes)     | required (7-4095)   | not allowed          | not allowed     |
+-------------------+------------------------+---------------------+----------------------+-----------------+
| Consecutive Frame | required (1-6 bytes)   | not allowed         | required (0-15)      | optional        |
+-------------------+------------------------+---------------------+----------------------+-----------------+

**Example code:**

  .. code-block::  python

    import uds

    # create examples LIN Packet objects
    sf = uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.SINGLE_FRAME,
                           addressing_type=uds.addressing.AddressingType.FUNCTIONAL,
                           lin_id=uds.lin.DiagnosticLinId.MASTER_REQUEST,
                           nad=0x7E,
                           payload=[0x3E, 0x80])
    ff = uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.FIRST_FRAME,
                           addressing_type=uds.addressing.AddressingType.PHYSICAL,
                           lin_id=uds.lin.DiagnosticLinId.SLAVE_RESPONSE,
                           nad=0x12,
                           payload=[0x62, 0x12, 0x34, 0x56, 0x78],
                           data_length=8)
    cf = uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.CONSECUTIVE_FRAME,
                           addressing_type=uds.addressing.AddressingType.PHYSICAL,
                           lin_id=uds.lin.DiagnosticLinId.SLAVE_RESPONSE,
                           nad=0x12,
                           payload=b"\x9A\xBC\xDE",
                           sequence_number=1,
                           filler_byte=0xAA)
    # show content of created packets
    print(sf)
    print(ff)
    print(cf)

.. note:: Methods :meth:`~uds.lin.packet.lin_packet.LinPacket.set_addressing_information` and
  :meth:`~uds.lin.packet.lin_packet.LinPacket.set_packet_data` are providing tools to changing multiple connected
  attributes at the same time, but it is recommended to always create new :class:`~uds.lin.packet.lin_packet.LinPacket`
  objects instead.

.. warning:: Payload of :ref:`Consecutive Frames <knowledge-base-lin-consecutive-frame>` might contain additional filler
  bytes, because their presence cannot be determined basing solely on the information contained in a single packet.


LinPacketRecord
```````````````
:class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` class defines a structure for
:ref:`LIN Packet <knowledge-base-lin-packet>` records (storage for information about
:ref:`LIN Packets <knowledge-base-lin-packet>` that were either transmitted or received).
It is located in :mod:`uds.lin.packet.lin_packet_record`.

Attributes:

- :attr:`~uds.lin.packet.lin_packet_record.LinPacketRecord.lin_id`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.lin_pid`
- :attr:`~uds.lin.packet.lin_packet_record.LinPacketRecord.raw_frame_data`
- :attr:`~uds.lin.packet.lin_packet_record.LinPacketRecord.addressing_type`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.nad`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.packet_type`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.data_length`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.sequence_number`
- :attr:`~uds.lin.packet.abstract_container.AbstractLinPacketContainer.payload`
- :attr:`~uds.packet.abstract_packet.AbstractPacketRecord.frame`
- :attr:`~uds.packet.abstract_packet.AbstractPacketRecord.direction`
- :attr:`~uds.packet.abstract_packet.AbstractPacketRecord.transmission_time`
- :attr:`~uds.packet.abstract_packet.AbstractPacketRecord.transmission_timestamp`
- :attr:`~uds.packet.abstract_packet.AbstractPacketRecord.transmission_native_timestamp`

Methods:

- :meth:`~uds.lin.packet.lin_packet_record.LinPacketRecord.__init__`
- :meth:`~uds.lin.packet.lin_packet_record.LinPacketRecord.__str__`

**Example code:**

  .. code-block::  python

    from datetime import datetime
    from time import perf_counter
    from types import SimpleNamespace

    import uds

    # any object with `lin_id` and `data` attributes might be used as a frame
    frame = SimpleNamespace(lin_id=0x3D, data=b"\x12\x02\x7E\x00\xFF\xFF\xFF\xFF")

    # create example LIN Packet Record object
    record = uds.lin.LinPacketRecord(frame=frame,
                                     addressing_type=uds.addressing.AddressingType.PHYSICAL,
                                     direction=uds.addressing.TransmissionDirection.RECEIVED,
                                     transmission_time=datetime.now(),
                                     transmission_timestamp=perf_counter(),
                                     transmission_native_timestamp=None)
    # show content of created packet record
    print(record)

.. note:: No LIN bus manager is supported yet, therefore the type of a frame is not checked.
  It is only assumed that a frame object has `lin_id` and `data` attributes.

.. note:: Once transport over LIN is supported, a **user would not create objects of**
  :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` **class** in typical situations,
  as they would be returned by communication layers.

.. warning:: All :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` **attributes are read-only**
  (they are set only once upon an object creation) as they store historic data and history cannot be changed.
