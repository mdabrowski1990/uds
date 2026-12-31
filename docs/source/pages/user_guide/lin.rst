.. _implementation-dolin:

Diagnostics over LIN
====================
This part of the documentation explains the implementation of the
:ref:`Diagnostics over LIN (DoLIN) <knowledge-base-dolin>` protocol.

DoLIN implementation is located in the :mod:`uds.lin` sub-package and divided into smaller modules
each handling one of the following features:

- `Addressing`_
- `Frame`_
- `Packet`_
- `Segmentation`_

.. warning:: DoLIN implementation is under development.
  Transport (sending and receiving) of :ref:`LIN Packets <knowledge-base-lin-packet>` is not supported yet.


Addressing
----------
:ref:`Addressing <knowledge-base-addressing>` implementation for LIN is located in
:mod:`uds.lin.addressing_information` module.


LinAddressingInformation
````````````````````````
:class:`~uds.lin.addressing_information.LinAddressingInformation` class is a storage for Addressing Information of
a LIN node (either Master or Slave).

*From the user perspective, objects creation and passing them correctly are the only interactions.*
*This is why we only explain how to properly initialize objects of this class.*

Each address consists of exactly two parameters:

- "lin_id" - identifier of a :ref:`LIN Frame <knowledge-base-lin-frame>` that carries packets, see `DiagnosticLinId`_
- "nad" - :ref:`Node Address <knowledge-base-lin-nad>`, see `Node Address`_ for values allowed for each addressing type

The following rules are checked upon an object creation:

- the same "lin_id" must be used for physical and functional communication in the same direction
- "lin_id" used for transmitting (Tx) must be different than "lin_id" used for receiving (Rx)
- different "nad" values must be used for physical and functional communication in the same direction

.. note:: Master node transmits packets in :ref:`Master Request (0x3C) frames <knowledge-base-lin-frame>` and receives
  them in Slave Response (0x3D) frames. It is the other way around for Slave nodes.

**Example code:**

  .. code-block::  python

    import uds

    # create storage for LIN Addressing Information of a Master node that communicates with a Slave node (NAD=0x12)
    master_ai = uds.lin.LinAddressingInformation(
        rx_physical_params={"lin_id": uds.lin.DiagnosticLinId.SLAVE_RESPONSE, "nad": 0x12},
        tx_physical_params={"lin_id": uds.lin.DiagnosticLinId.MASTER_REQUEST, "nad": 0x12},
        rx_functional_params={"lin_id": uds.lin.DiagnosticLinId.SLAVE_RESPONSE, "nad": 0x7E},
        tx_functional_params={"lin_id": uds.lin.DiagnosticLinId.MASTER_REQUEST, "nad": 0x7E})

    # get Addressing Information of the Slave node
    slave_ai = master_ai.get_other_end()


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
- from :data:`~uds.lin.packet.nad.MIN_PHYSICAL_NAD` (0x01) to :data:`~uds.lin.packet.nad.MAX_PHYSICAL_NAD` (0x7D) -
  accepted only with :ref:`physical addressing <knowledge-base-lin-physical-address>`
- :data:`~uds.lin.packet.nad.FUNCTIONAL_NAD` (0x7E) - accepted only with
  :ref:`functional addressing <knowledge-base-lin-functional-address>`
- :data:`~uds.lin.packet.nad.BROADCAST_NAD` (0x7F) - accepted with any addressing type, see
  :ref:`broadcast addressing <knowledge-base-lin-broadcast-address>`
- 0x80-0xFF - accepted with any addressing type, as these values are reserved for free usage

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

.. warning:: No LIN bus manager is supported yet, therefore the way of extracting data from a LIN frame object is unknown.
  Currently, any attempt to create :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` object
  raises :exc:`NotImplementedError`.

.. note:: Once transport over LIN is supported, a **user would not create objects of**
  :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` **class** in typical situations,
  as they would be returned by communication layers.

.. warning:: All :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` **attributes are read-only**
  (they are set only once upon an object creation) as they store historic data and history cannot be changed.


Segmentation
------------
:ref:`Segmentation on LIN bus <knowledge-base-lin-segmentation>` is fully implemented by `LinSegmenter`_.


LinSegmenter
````````````
:class:`~uds.lin.segmenter.LinSegmenter` handles segmentation process specific for LIN bus.

Following functionalities are provided by :class:`~uds.lin.segmenter.LinSegmenter`:

- Configuration of the segmenter:

  As a user, you are able to configure :class:`~uds.lin.segmenter.LinSegmenter` parameters which determines
  the addressing (see `LinAddressingInformation`_) and the value of filler bytes in
  :ref:`LIN packets <knowledge-base-lin-packet>`.

  **Example code:**

    .. code-block::  python

      import uds

      # let's assume that LIN Addressing Information object is already created
      lin_node_addressing_information: uds.lin.LinAddressingInformation

      # configure example LIN Segmenter for this LIN Node
      lin_segmenter = uds.lin.LinSegmenter(addressing_information=lin_node_addressing_information,
                                           filler_byte=0xFF)

      # change LIN Segmenter configuration
      lin_segmenter.filler_byte = 0xAA

- Diagnostic message segmentation:

  As a user, you are able to :ref:`segment diagnostic messages <knowledge-base-message-segmentation>`
  into :ref:`LIN packets <knowledge-base-lin-packet>`.

  **Example code:**

    .. code-block::  python

      import uds

      # let's assume that we have `lin_segmenter` already configured
      lin_segmenter: uds.lin.LinSegmenter

      # define diagnostic message to segment
      uds_message_1 = uds.message.UdsMessage(payload=[0x3E, 0x00],
                                             addressing_type=uds.addressing.AddressingType.FUNCTIONAL)
      uds_message_2 = uds.message.UdsMessage(payload=[0x62, 0x10, 0x00] + [0x20]*100,
                                             addressing_type=uds.addressing.AddressingType.PHYSICAL)

      # use segmenter to segment defined UDS Messages
      lin_packets_1 = lin_segmenter.segmentation(uds_message_1)  # output: Single Frame
      lin_packets_2 = lin_segmenter.segmentation(uds_message_2)  # output: First Frame with Consecutive Frame(s)

  .. note:: Functionally addressed diagnostic messages must fit into
    a :ref:`Single Frame <knowledge-base-lin-single-frame>` (up to 6 payload bytes).
    Physically addressed diagnostic messages might contain up to 4095 payload bytes.
    :class:`~uds.lin.segmenter.LinSegmentationError` is raised if a message is too long.

  .. note:: Messages sent with the :ref:`broadcast NAD <knowledge-base-lin-broadcast-address>` are segmented according
    to their addressing type.

- LIN packets desegmentation:

  As a user, you are able to :ref:`desegment LIN packets <knowledge-base-packets-desegmentation>`
  into :ref:`diagnostic messages <implementation-diagnostic-message>`.

  **Example code:**

    .. code-block::  python

      import uds

      # let's assume that we have `lin_segmenter` already configured
      lin_segmenter: uds.lin.LinSegmenter

      # define LIN packets to desegment
      lin_packets_1 = [
          uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.SINGLE_FRAME,
                            addressing_type=uds.addressing.AddressingType.FUNCTIONAL,
                            lin_id=uds.lin.DiagnosticLinId.MASTER_REQUEST,
                            nad=0x7E,
                            payload=[0x3E, 0x80])
      ]
      lin_packets_2 = [
          uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.FIRST_FRAME,
                            addressing_type=uds.addressing.AddressingType.PHYSICAL,
                            lin_id=uds.lin.DiagnosticLinId.SLAVE_RESPONSE,
                            nad=0x12,
                            data_length=13,
                            payload=[0x62, 0x10, 0x00] + 2*[0x20]),
          uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.CONSECUTIVE_FRAME,
                            addressing_type=uds.addressing.AddressingType.PHYSICAL,
                            lin_id=uds.lin.DiagnosticLinId.SLAVE_RESPONSE,
                            nad=0x12,
                            sequence_number=1,
                            payload=6*[0x20]),
          uds.lin.LinPacket(packet_type=uds.lin.LinPacketType.CONSECUTIVE_FRAME,
                            addressing_type=uds.addressing.AddressingType.PHYSICAL,
                            lin_id=uds.lin.DiagnosticLinId.SLAVE_RESPONSE,
                            nad=0x12,
                            sequence_number=2,
                            payload=2*[0x20],
                            filler_byte=0x99)
      ]

      # use LIN Segmenter to desegment defined LIN packets
      uds_message_1 = lin_segmenter.desegmentation(lin_packets_1)
      uds_message_2 = lin_segmenter.desegmentation(lin_packets_2)

      # show content of desegmented messages
      print(uds_message_1)
      print(uds_message_2)

  .. warning:: Two kinds of errors are reported for incorrect packets:

    - :exc:`ValueError` - provided value is not a valid LIN packets sequence (e.g. it is empty, contains objects that
      are not LIN packets or mixes :class:`~uds.lin.packet.lin_packet.LinPacket` with
      :class:`~uds.lin.packet.lin_packet_record.LinPacketRecord` objects)
    - :class:`~uds.lin.segmenter.LinSegmentationError` - provided LIN packets do not form exactly one complete
      diagnostic message (e.g. packets are missing, additional, in incorrect order or they differ in LIN Identifier
      or NAD)

    :class:`~uds.lin.segmenter.LinSegmentationError` inherits after :exc:`ValueError`, therefore it has to be caught
    first if these cases are handled differently.

  .. warning:: Functionally addressed messages carried by multiple LIN packets are incorrect, but they are still
    desegmented. :class:`~uds.utilities.custom_warnings.ValueWarning` is reported in such case.

  .. note:: Addressing type of a desegmented message is determined by the first packet. Addressing types of the
    following packets are not checked.

  .. note:: Desegmentation can be performed for any LIN packets (not only those targeting this LIN Node).
