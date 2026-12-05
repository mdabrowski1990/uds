.. _knowledge-base-dolin:

Diagnostics over LIN
====================
Diagnostics over LIN (DoLIN) describes diagnostic communication over LIN networks.
It uses the LIN Transport Protocol (LIN-TP, ISO 17987-2) to provide transport-layer services,
including :ref:`message segmentation <knowledge-base-segmentation>`, required for UDS communication over LIN.

In other words, LIN-TP provides the transport mechanism that allows UDS to operate over LIN.
It is illustrated in the :ref:`UDS OSI Model <knowledge-base-osi-model>`.

LIN is a low-cost serial communication protocol primarily designed for communication between
Electronic Control Units (ECUs) and peripheral devices in automotive networks.
It is commonly used for applications that do not require the bandwidth or complexity of CAN.

LIN uses a Master-Slave communication model, where the Master node controls bus access
and initiates all frame transmissions according to a predefined schedule.


.. _knowledge-base-lin-versions:

LIN Versions
------------
`LIN Bus <https://en.wikipedia.org/wiki/Local_Interconnect_Network>`_ has evolved
through multiple specification versions over the years.


LIN 1.3
```````
- Supports classic checksum only
- Supports frames containing up to 8 data bytes

:download:`LIN 1.3 Specification <../../specs/LIN/LIN_1_3.pdf>`


LIN 2.0
```````
- Introduces enhanced checksum
- Introduces diagnostic communication and transport protocol
- Introduces slave node configuration services
- Introduces byte array signals
- Introduces automatic baud-rate detection

:download:`LIN 2.0 Specification <../../specs/LIN/LIN_2_0.pdf>`


LIN 2.1
```````
- Extends slave node configuration services
- Introduces three diagnostic classes (I, II and III)
- Introduces functional diagnostic addressing
- Improves event-triggered frame collision resolution

:download:`LIN 2.1 Specification <../../specs/LIN/LIN_2_1.pdf>`


LIN 2.2A
````````
- Updates physical-layer bit-sampling requirements
- Corrects wake-up signal definition

:download:`LIN 2.2A Specification <../../specs/LIN/LIN_2_2_A.pdf>`


.. _knowledge-base-lin-frame:

LIN Frame
---------
A LIN frame consists of a header and a response.


.. _knowledge-base-lin-header:

LIN Header
``````````
The header is always transmitted by the Master node.

The header contains the following fields:

- **Break** - signals the beginning of a new frame
- **Sync** - fixed synchronization byte (``0x55``), used by Slave nodes to synchronize their baud rate with the Master
- **Protected Identifier (PID)** - contains a 6-bit frame identifier and 2 parity bits


.. _knowledge-base-lin-response:

LIN Response
````````````
The response part is transmitted by either the Master or a Slave node, depending on the frame configuration.

The response contains:

- **Data** - payload containing up to 8 bytes
- **Checksum** - used to detect transmission errors

There are two checksum variants:

- **Classic checksum** - calculated over the data bytes only
- **Enhanced checksum** - calculated over the protected identifier and data bytes

Diagnostic frames always use the classic checksum, regardless of the LIN protocol version.


.. _knowledge-base-lin-packet:

LIN Packet
----------
LIN Network Protocol Data Units (N_PDUs) are carried in the data fields
of :ref:`LIN diagnostic frames <knowledge-base-lin-frame>` exchanged during DoLIN communication.


.. _knowledge-base-lin-nad:

NAD (Node Address)
``````````````````
Network NAD (Node Address) is a 1-byte field located in the first byte of each LIN diagnostic N_PDU.

The NAD identifies the Slave node(s) involved in the diagnostic communication and determines the addressing mode used:

- ``0x00``: Reserved for the Go-To-Sleep command
- ``0x01-0x7D``: :ref:`physical address <knowledge-base-lin-physical-address>`
- ``0x7E``: :ref:`functional address <knowledge-base-lin-functional-address>`
- ``0x7F``: :ref:`broadcast address <knowledge-base-lin-broadcast-address>`
- ``0x80-0xFF``: Reserved for free usage, including user-defined diagnostics


.. _knowledge-base-lin-n-pci:

LIN Packet Types
````````````````
According to ISO 17987-2, LIN-TP defines three types of N_PDUs.

The Network Protocol Control Information (N_PCI) field identifies the N_PDU type.

The following N_PCI values are supported:

- ``0x0``: :ref:`Single Frame <knowledge-base-lin-single-frame>`
- ``0x1``: :ref:`First Frame <knowledge-base-lin-first-frame>`
- ``0x2``: :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`
- ``0x3-0xF``: Reserved for future use

The format of all LIN N_PDUs is presented in the table below.


.. _knowledge-base-lin-packets-format:

+-------------------+---------+---------------------+---------+---------+---------+---------+---------+---------+
|     LIN N_PDU     | Byte #1 |       Byte #2       | Byte #3 | Byte #4 | Byte #5 | Byte #6 | Byte #7 | Byte #8 |
|                   |         +----------+----------+         |         |         |         |         |         |
|                   |         | Bits 7-4 | Bits 3-0 |         |         |         |         |         |         |
+===================+=========+==========+==========+=========+=========+=========+=========+=========+=========+
| Single Frame      | NAD     | 0x0      | SF_DL    |         |         |         |         |         |         |
+-------------------+---------+----------+----------+---------+---------+---------+---------+---------+---------+
| First Frame       | NAD     | 0x1      |        FF_DL       |         |         |         |         |         |
+-------------------+---------+----------+----------+---------+---------+---------+---------+---------+---------+
| Consecutive Frame | NAD     | 0x2      | SN       |         |         |         |         |         |         |
+-------------------+---------+----------+----------+---------+---------+---------+---------+---------+---------+

where:

- NAD - :ref:`Node Address <knowledge-base-lin-nad>`
- SF_DL - :ref:`Single Frame Data Length <knowledge-base-lin-single-frame-data-length>`
- FF_DL - :ref:`First Frame Data Length <knowledge-base-lin-first-frame-data-length>`
- SN - :ref:`Sequence Number <knowledge-base-lin-sequence-number>`

The remaining bytes of each N_PDU carry the message payload, with any unused bytes filled with
data padding (filler) bytes.


.. _knowledge-base-lin-single-frame:

Single Frame
''''''''''''
Single Frame (SF) is used to transmit an entire diagnostic message that fits into one LIN N_PDU.
Payload length is defined by :ref:`SF_DL <knowledge-base-lin-single-frame-data-length>`.


.. _knowledge-base-lin-single-frame-data-length:

Single Frame Data Length
........................
Single Frame Data Length (SF_DL) is a 4-bit value (in the range 1-6) carried by every Single Frame,
as presented in the :ref:`table with LIN packet formats <knowledge-base-lin-packets-format>`.

SF_DL specifies the number of diagnostic message payload bytes transmitted in a Single Frame,
excluding NAD and PCI.


.. _knowledge-base-lin-first-frame:

First Frame
'''''''''''
First Frame (FF) marks the beginning of a segmented diagnostic message that cannot fit into
a :ref:`Single Frame <knowledge-base-lin-single-frame>`.

Payload length is given by :ref:`FF_DL <knowledge-base-lin-first-frame-data-length>`.


.. _knowledge-base-lin-first-frame-data-length:

First Frame Data Length
.......................
First Frame Data Length (FF_DL) is a 12-bit value (7 ≤ FF_DL ≤ 4095) carried by every First Frame.

FF_DL specifies the total number of diagnostic message payload bytes in a message whose transmission
was initiated by a First Frame.


.. _knowledge-base-lin-consecutive-frame:

Consecutive Frame
'''''''''''''''''
Consecutive Frame (CF) carries the remaining payload of a segmented diagnostic message
after a :ref:`First Frame <knowledge-base-lin-first-frame>`.

Each Consecutive Frame carries up to 6 payload bytes.
The transmission order is indicated by :ref:`Sequence Number <knowledge-base-lin-sequence-number>`.


.. _knowledge-base-lin-sequence-number:

Sequence Number
...............
Sequence Number (SN) is a 4-bit value used to specify the order of Consecutive Frames.

The rules for assigning Sequence Numbers are:

- The SN value of the first :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` following
  a :ref:`First Frame <knowledge-base-lin-first-frame>` shall be set to 1.
- SN shall be incremented by 1 for each subsequent :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`.
- When SN reaches 15, the next :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` shall use SN = 0.

The First Frame does not contain a Sequence Number.


Addressing Types
````````````````
Due to its Master-Slave architecture, LIN uses a specific :ref:`addressing <knowledge-base-addressing>` mechanism
for diagnostic communication.

Diagnostic communication uses two dedicated LIN frame identifiers:

- ``0x3C`` - Master Request (the Master node transmits both the :ref:`LIN header <knowledge-base-lin-header>` and
  :ref:`LIN response <knowledge-base-lin-response>`).
- ``0x3D`` - Slave Response (the Master node transmits the :ref:`LIN header <knowledge-base-lin-header>`,
  while the addressed Slave node transmits the :ref:`LIN response <knowledge-base-lin-response>`).

The addressing type is determined by the :ref:`NAD <knowledge-base-lin-nad>` value.

In a typical diagnostic setup, the Master node acts as a client on behalf of the diagnostic tester,
while Slave nodes act as diagnostic servers.


.. _knowledge-base-lin-physical-address:

Physical
''''''''
:ref:`Physical addressing <knowledge-base-physical-addressing>` targets a single Slave node using
its individual :ref:`NAD <knowledge-base-lin-nad>`.


.. _knowledge-base-lin-functional-address:

Functional
''''''''''
:ref:`Functional addressing <knowledge-base-functional-addressing>` targets multiple Slave nodes using the
functional :ref:`NAD <knowledge-base-lin-nad>` (0x7E).

:ref:`Message segmentation <knowledge-base-lin-segmented-message-transmission>` is not supported with
Functional Addressing. Functional diagnostic requests shall be transmitted using
:ref:`Single Frames <knowledge-base-lin-single-frame>` only.


.. _knowledge-base-lin-broadcast-address:

Broadcast
'''''''''
Broadcast addressing uses the broadcast :ref:`NAD <knowledge-base-lin-nad>` (0x7F) to address multiple Slave nodes.

It is normally not used for diagnostic communication because simultaneous responses from multiple Slave nodes may
cause bus collisions.

If a diagnostic request using the broadcast NAD is received, each addressed Slave node processes it as
if it had been addressed using its own NAD (:ref:`physical addressing <knowledge-base-lin-physical-address>`).


.. _knowledge-base-lin-segmentation:

Segmentation on LIN
-------------------
This chapter describes segmentation rules specific to LIN networks and Diagnostic Communication over LIN (DoLIN),
as defined in ISO 17987-2.


.. _knowledge-base-lin-unsegmented-message-transmission:

Unsegmented message transmission
````````````````````````````````
An unsegmented message transmission occurs when a complete :ref:`Diagnostic Message <knowledge-base-diagnostic-message>`
fits entirely within a single :ref:`LIN Packet <knowledge-base-lin-packet>`.

In this case, the sender shall use a :ref:`Single Frame <knowledge-base-lin-single-frame>` to transmit the message.
The maximum diagnostic message payload length is 6 bytes.

.. figure:: ../../images/LIN_Unsegmented_Message.png
  :alt: Unsegmented message transmission on LIN
  :figclass: align-center
  :width: 100%

  Transmission of an unsegmented Diagnostic Message on a LIN bus.

  The sender transmits a Single Frame (LIN Packet) containing the entire Diagnostic Message.


.. _knowledge-base-lin-segmented-message-transmission:

Segmented message transmission
``````````````````````````````
If the payload of a :ref:`Diagnostic Message <knowledge-base-diagnostic-message>` exceeds the capacity (6 bytes) of
a :ref:`Single Frame <knowledge-base-lin-single-frame>`, the message shall be segmented and transmitted using multiple
:ref:`LIN Packets <knowledge-base-lin-packet>`.

The first packet shall be a :ref:`First Frame <knowledge-base-lin-first-frame>`, followed by one or more
:ref:`Consecutive Frames <knowledge-base-lin-consecutive-frame>`.

The First Frame indicates the total diagnostic message payload length.
Consecutive Frames carry the remaining payload.

.. figure:: ../../images/LIN_Segmented_Message.png
  :alt: Segmented message transmission on LIN
  :figclass: align-center
  :width: 100%

  Transmission of a segmented Diagnostic Message on a LIN bus.


.. _knowledge-base-lin-performance-and-error-handling:

Performance and Error Handling
------------------------------
ISO 17987-2 defines the following network-layer timing parameters for Diagnostics over LIN (DoLIN):

- N_As_
- N_Cs_
- N_Cr_

.. figure:: ../../images/LIN_Timings.png
  :alt: Diagnostic communication timing parameters on LIN
  :figclass: align-center
  :width: 100%

  Network-layer timing parameters (N_As, N_Cs and N_Cr) during UDS communication over LIN.

.. note:: The example uses
  :ref:`segmented diagnostic message transmission <knowledge-base-lin-segmented-message-transmission>`
  to illustrate all LIN timing parameters.
  For :ref:`unsegmented diagnostic message transmission <knowledge-base-lin-unsegmented-message-transmission>`,
  only N_As_ is applicable.


.. _knowledge-base-lin-n-as:

N_As
````
N_As is the timing parameter for transmitting a :ref:`LIN Packet <knowledge-base-lin-packet>`.
It is measured on the sender side, from the moment the transport layer requests a diagnostic frame
to be transmitted until the frame transmission is confirmed.

Timeout value:
  1000 ms

Error handling:
  If the N_As timeout is exceeded, the transmission of the
  :ref:`diagnostic message <knowledge-base-diagnostic-message>` shall be aborted.

Affected :ref:`LIN Packets <knowledge-base-lin-packet>`:

- :ref:`Single Frame <knowledge-base-lin-single-frame>`
- :ref:`First Frame <knowledge-base-lin-first-frame>`
- :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`


.. _knowledge-base-lin-n-cs:

N_Cs
````
N_Cs is the timing parameter related to :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` transmission
by a sender.

It is measured from the moment the previous diagnostic frame in the same message
(either a :ref:`First Frame <knowledge-base-lin-first-frame>` or
a :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`) has been confirmed as transmitted until
the transport layer requests transmission of the next :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`.

Performance requirement:
  A sending entity shall request transmission of the next
  :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` before N_Cs reaches its maximum allowed value.

  .. code-block::

    [N_Cs] + [N_As] < 0.9 * [N_Cr timeout]
    [N_Cs max] = 900ms - [N_As]

Affected :ref:`LIN Packets <knowledge-base-lin-packet>`:

- :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`


.. _knowledge-base-lin-n-cr:

N_Cr
````
N_Cr is the timing parameter related to
:ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>` reception by a receiver.

It is measured from the moment the previous diagnostic frame in the message
(either a :ref:`First Frame <knowledge-base-lin-first-frame>` or
a :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`) is indicated as received
until the next diagnostic frame in the message is indicated as received.

Timeout value:
  1000ms

Error handling:
  If the N_Cr timeout is exceeded, the reception of the :ref:`diagnostic message <knowledge-base-diagnostic-message>`
  shall be aborted.

Affected :ref:`LIN Packets <knowledge-base-lin-packet>`:

- :ref:`Consecutive Frame <knowledge-base-lin-consecutive-frame>`
