# PM12 configuration Flash qualification — 2026-12-02

DUT **PM12-K7-2A17A1B40221242B**. Native ATxmega PF update, full independent8MiB JTAG readback, and PROGRAM_B Flash boot passed. See [procedure](PROCEDURE.md), [program result](full-program/result.json) and [verification/boot result](boot-confirm/result.json). Original Flash was blank and two identical full backups were preserved. Exact scripts and observations are archived here; large binary backups remain at the paths and hashes in raw-artifacts.json.

A whole-board cold power-cycle and Ethernet/IPbus qualification are not included. Scripts in this evidence snapshot have explicit local paths and DUT guards; they are not an unattended production entry point.
