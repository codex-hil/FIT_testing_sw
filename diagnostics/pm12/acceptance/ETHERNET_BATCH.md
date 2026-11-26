# Ethernet acquisition after CPLD provisioning

Use `ethernet_batch.py` to prepare an immutable UID-bound fixture plan, perform
read-only preflight, and run the first post-programming transport batch. It
reuses the existing native IPbus client, session identity/endpoint guards,
transport checker, volatile loader and Kasli clock-path save/restore helper.
No report-only conversion or independent ADC calculation is introduced.

Data path: host Ethernet/IPbus → Kasli SFP2 (LAN) → Kasli SFP1 (custom-rate link)
→ PM12, with the reviewed static-LPM images and external40.0787MHz reference.
The nominal private link rate is1.202361Gb/s. JTAG loads volatile images and
checks physical DNA; UART checks the consoles and operates Kasli forwarding.
These setup/identity operations do not replace Ethernet ADC readout.

```sh
python3 diagnostics/pm12/acceptance/ethernet_batch.py prepare \
  --station ENROLLED_CONFIG --profile diagnostics/pm12/acceptance/profiles/pm12-lhc-lpm.json \
  --root /srv/codex-hil-nvme/pm12-board-sessions

/home/codex-hil/kasli-diot-bringup/.venv/bin/python \
  diagnostics/pm12/acceptance/ethernet_batch.py preflight \
  --plan PLAN_DIRECTORY --root /srv/codex-hil-nvme/pm12-board-sessions
```

Plan preparation checks qualification and exact hashes for both LPM images and
both original restore images, and copies artifacts, qualifications, configuration
and controller/helper sources. Preflight checks DNA/PGOOD/console, actual Kasli
USB identity and bridge registers, then sends one native read-only IPbus identity
request. A timeout is saved as an observation, not hidden by discovery or resets.
No hardware reconfiguration occurs during preflight.

The qualified fixture requires temporary Kasli Si5324 CKIN1 bypass plus SFP1/SFP2
TX enable, using the maintained `host.lhc_reference.lhc_bypass` helper. This
changes clock-path registers, so the owner's prohibition on automatic clock
changes requires explicit authorization before using the following entry:

```sh
/home/codex-hil/kasli-diot-bringup/.venv/bin/python \
  diagnostics/pm12/acceptance/ethernet_batch.py run \
  --plan PLAN_DIRECTORY --root /srv/codex-hil-nvme/pm12-board-sessions \
  --allow-kasli-clock-bypass
```

The run owns all canonical station leases across load, acquisition and cleanup.
It refuses an unexpected baseline or UID. The only Kasli CSR writes allowed
through its bridge adapter are forwarding enable/disable. It does not retune
dividers or the PM12 PLL, program MCU/CPLD/NVM, or apply external analog stimulus.
The MCU SPI-scratch test includes restoration; sensors are observations.

Three explicit discovery reads are preserved; the last two must match the
expected native application identity. A first-request failure stays recorded.
A new strict endpoint-bound session then runs `transport_check.py`: both ADC
banks, all12channels,4096words/channel, each buffer read twice with a generation
check. Rejected buffers stay in the measurement directory. Firmware-readback
PASS is a prerequisite, not ADC analog acceptance.

`ipbus_trace.py` records byte-exact sent/received UDP datagrams, native receive
errors and client read-retry events to `ipbus-udp.jsonl`; the batch summary counts
them without changing client retry policy. Raw ADC JSON/binary buffers and the
existing analyses remain in the fresh session. A hash manifest covers each
closed batch. Retain the plan artifacts/sources with the batch and session.

Offline raw-trace/manifest verification:

```sh
python3 diagnostics/pm12/acceptance/ethernet_batch.py verify --batch BATCH_DIRECTORY
```

The prepared plan also pins hashes of the live shared runtime sources; the
runner refuses changed helpers before hardware access. Its volatile artifacts
and original restore artifacts are copied into the plan for later packaging.

On success or measurement failure, cleanup attempts both original SRAM image
restores, then the helper restores saved Si5324/PCA/mux state. Successful cleanup
is followed by physical identity/PGOOD and baseline CSR audit. Signal cancellation
is deferred through the finite hardware step so restoration can finish. Any
restoration error is explicit and prevents a completed-batch claim.

## Second-board preflight, 2026-11-26

UID `PM12-K7-2A17A1B40221242B`. Read-only run:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T143030Z-ethernet-preflight-4a7b2526`

Current complete prepared plan (not executed):
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T143320Z-ethernet-plan-10935734`
Earlier preparation directories remain preserved. This plan adds source pinning
and offline trace verification to the same reviewed bitstream pair; it does not
change the proposed clock operation. The owner was asked for authorization via
the asynchronous question; no answer has yet been received.

| Coverage | Result |
| --- | --- |
| Current physical DNA, console, PGOOD | PASS |
| Kasli USB identity and original-state CSR observations | PASS |
| Current Ethernet/IPbus identity request | Timeout; raw request/error retained |
| Post-CPLD-programming physical ADC transport | NOT_RUN; needs temporary matched fixture |
| Stimulated ADC/integrator/timing | NOT_RUN |

The timeout does not identify a faulty board. The observed bridge baseline is
consistent with the neighbor's original-image restoration; a disk LPM profile
alone never establishes live IPbus readiness. Pending clock-path authorization
is separate from the already completed, approved CPLD programming.
