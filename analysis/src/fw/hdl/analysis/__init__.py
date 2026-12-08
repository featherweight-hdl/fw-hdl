"""RTL opportunity analysis (docs/design/rtl-opportunity-analysis.md).

Reads existing RTL, synthesis reports and traces; ranks places where the
latency-insensitive procs-and-channels style would pay. Never edits the RTL.
"""

__version__ = "0.0.1"
