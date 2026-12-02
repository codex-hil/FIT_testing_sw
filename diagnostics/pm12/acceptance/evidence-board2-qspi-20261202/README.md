# PM12 QSPI boot — 2026-12-02

DUT **PM12-K7-2A17A1B40221242B**. Same approved static-LPM diagnostic routed checkpoint; changed configuration settings only: SPI_BUSWIDTH4, CONFIGRATE33, SPI_FALL_EDGE YES, CONFIG_MODE SPIx4. Generated on authenticated Dell192.168.2.20 using shared build slot; no synthesis or placement/routing changes.

JTAG Flash erase/program/vendor verify **PASS**; independent full8MiB readback **PASS** including unchanged tail. Bit and BIN hashes in images.json. Large artifacts retained at /srv/codex-hil-nvme/pm12-qspi-20261202. Previous full Flash image remains at /srv/codex-hil-nvme/pm12-config-flash-20261201/flash-verify/flash-backup1.bin.

PROGRAM_B boot observed DONE after0.887s (host/UART observation bound, not precision timing), versus17.786s for previous SPIx1 image. MCU32scratch patterns PASS. Original CA alarm-clear operation powered rails down but did not complete restart; ON alone was ineffective with the already asserted power-request flag. OF then ON restored the standard rail/startup sequence. Final PGOOD, MCU32patterns, USER1 signature and SYS FAIL off passed; see power-recovery/result.json. Failed intermediate scripts and their original results remain as evidence; use the final recovery result for acceptance.

Native ON/OF commands set the normal persistent power-request EEPROM byte; no MCU program/fuse update. External-input cold power-cycle NOT_RUN. Kasli configuration not changed. No Ethernet/IPbus acceptance claim.
