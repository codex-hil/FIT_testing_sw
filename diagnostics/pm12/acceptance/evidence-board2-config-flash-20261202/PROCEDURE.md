# PM12 configuration Flash update qualification

DUT: PM12-K7-2A17A1B40221242B. JTAG210249A73E43; MCU UART selected by stable Prolific by-id path. Explicit owner authorization: test MCU-mediated configuration Flash update and FPGA boot. MCU application, EEPROM, fuses and production signature are outside the write scope.

## Procedure

1. Hold all three canonical PM12/Kasli/AtmelICE leases. Check physical FPGA DNA and stable MCU PGOOD before writes.
2. Release MCU configuration SPI bus. Use Vivado SRAM SPI helper and readback_hw_cfgmem to read all8MiB twice. Compare dumps and preserve originals outside Git. No program_hw_cfgmem command is used.
3. Native MCU PF updater: first256bytes, then64KiB in final sector0x7f0000; check Flash-read CRC and erase/restore originally blank sector. Guard original full backup is entirely FF. These are destructive diagnostics for an explicitly qualified blank Flash, not a production test for arbitrary contents.
4. Convert approved LPM bitstream with vendor write_cfgmem SPIx1 to headerless configuration BIN. Source SHA256 afb18955d2b6fa6274d4572b7cd274190dc56d83e6606428b80fc4fe8b339942. BIN6692572bytes, SHA2563969f64661a19b0f81755bc9b945fcd84daf2d8561be3ba580fee5d904aac8f8.
5. Send BIN at Flash address0 through existing MCU PF console command, hardware RTS/CTS. Wait for requested256byte chunks. Address and inclusive end are24bit little-endian. Check MCU CRC against host legacy algorithm. Credentials are privately extracted from the hash-guarded local firmware; never log them.
6. Independently read all8MiB via JTAG SRAM helper. Require exact image prefix and unchanged original tail. This temporarily replaces FPGA SRAM only.
7. Assert PROGRAM_B through @CFG HOLD, observe DONE low. Release via @CFG BOOT and require DONE/INIT/PROGRAM healthy with at least60s observation allowance. Measured successful boot:17.786s; the initial approximately9s polling window was insufficient and its failed attempt is retained. Read integrated USER1 signature with JTAG scan only; no FPGA image load after boot. Require MCU SPI scratch test PASS. Legacy RS still prints FPGA not ready for this diagnostic gateware; it is not the acceptance oracle.
8. Archive evidence with FPGA DNA, timestamps, hashes, before/after status and explicit limitations. Preserve failed attempts too.

## Scope

PROGRAM_B boot is a configuration reload, not a whole-board cold power-cycle. Ethernet/IPbus qualification requires the matching Kasli clock/bridge configuration and is outside this test. Original full8MiB backup remains local. A boot helper in SRAM is never counted as the application boot result.

## Scripts

pf_writer.py is the native updater transport library; caller must own leases, identity and backup guards. full_program.py is the exact guarded DUT-specific invocation. verify_and_boot.py performed full independent Flash readback but its short boot polling window expired; boot_confirm.py reuses the verified full readback and performs the final successful Flash boot with the corrected allowance. backup_cfgmem.tcl only loads an SRAM helper and reads Flash. Scripts require the existing station configuration and Python/tool environments; paths in this evidence snapshot are intentional.
