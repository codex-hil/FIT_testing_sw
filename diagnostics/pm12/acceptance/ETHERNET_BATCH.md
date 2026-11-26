# Ethernet acquisition after CPLD provisioning

## Ethernet timing fitting

`--prepare-private-link` explicitly requests a separate bring-up preparation,
before any measurement stimulus. After exact SRAM hashes, physical DUT identity,
Kasli USB/JTAG and physical UART checks, a failed initial private-clock/PCS
observation may use the shared `link_recovery.restart_uart` once. Its only two
writes are private CTRL100=256→0, with strict packet/bridge/profile guards and unchanged SFP0,
HDMI/DIO and clock-generator configuration. No MCU/CPLD/NVM or divider writes.
Initial windows remain in `private_clock_check`; the separate preparation receipt
and post-preparation windows are retained. Only healthy post-setup clocks/PCS
can admit explicit SFP0 discovery/two-way UART-network binding and the normal
strict PM12 identity/transport checks. A successful warm
prepared link never qualifies unassisted startup. Default runs do not reset PHY.

All parent timing/HDMI clients explicitly use the instrumented native IPbus
client on both192.168.2.240 and192.168.2.241. Child phase/ADC/balance processes
retain their native per-client traces via FIT_IPBUS_TRACE_DIR.
Kasli physical UART requests/responses, including short or failed responses,
are also retained byte-for-byte by the transparent `uart_trace.py` wrapper.
SFP0 discovery performs at most10 separately logged read-only probes; two
consecutive ABI matches are required before constructing its register client.

The controller also checks the existing CLK2 coherent hardware window for
actual private GTP TXUSRCLK2/RXUSRCLK2, relative to the nominal62.5MHz Ethernet
half-clock. Expected private word clocks:1.5×40.0787MHz=60.11805MHz.
Raw sequence-before/after, window flags, CI and invalid-symbol counts are kept;
a correct frequency never clears recorded PCS errors. Kasli SFP0 receives its
own physical UART/IPbus identity challenge before PM12 discovery, independently
of whether the PM12 path answers.

Default SRAM order is `--load-order kasli-first`. An explicitly labelled
`--load-order pm-first --repeat-of CLOSED_BATCH --repeat-reason TEXT` is an
initialization-order experiment with the same approved images, not a PHY-reset
fallback. Record failures and the hypothesis; no cold-start qualification is
inferred from a successful retry. A single fresh-container retry is allowed
only for the recognized cs_server initialization exit before a physical JTAG
challenge begins. It records separate attempt directories. Timeouts, identity
failures and acquired measurements never get automatic replays.

Declare `station_config.py --timing-connected --kasli-sfp0-lan` only after
the owner confirms RJ45 CFD cables to slot7, LVDS-HDMI to slot6 and SFP0 to
the LAN. Add `--fixture-kind timing` to the bounded run. Timing data use the
separate Kasli SFP0/IPbus endpoint192.168.2.241; PM12 readout remains through
the rate translator at192.168.2.240. UART/JTAG perform setup and identity.

`timing_fixture.py` binds Kasli's network endpoint to its physical UART with
two random RAW-read-cursor challenges and restoration. It saves slot6/7 DIO
masks, establishes and retains driven HDMI idle, tests diagnostic signatures,
then runs12 frozen HDMI/clock-monitor trials before any CFD burst. The actual
four-port map is discovered by16-event bursts and quiet/crosstalk controls.
No historical port order is inherited. The shared clock40 runner records
count controls and25phase positions per port; `phase_scan.py` records101
DAC-A positions per channel and corroborates return to commanded zero.

The bounded timing clock context retains the already authorized CKIN1 bypass
while closing FTDI I2C between setup and final rollback, allowing existing DIO
tools to use that interface exclusively. SFP0 TX enable is included in the
saved/read-back PCA state. No divider, NVM or PM12 PLL writes occur. HDMI stays
driven throughout acquisition; external DIO masks are restored only after the
original Kasli SRAM image has released transmitters. Final exact Si/PCA/mux
readback and physical DUT identity remain mandatory.

The sampler advertises960MHz in its ABI but this LHC fitting actually assumes
24×40.0787MHz=961.8888MHz. `phase_scan.py --reference-mhz40.0787` records both
values and changes only numerical conversion, never clock programming. This
is a configured timebase, not calibrated delay or jitter. The shared offline
`campaign_timing_adapter.py` accepts registered session TDC/paired-phase data,
replays raw samples/phase records and retains discontinuities and failed runs.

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
It refuses an unexpected baseline or UID. Kasli CSR writes through its bridge
adapter are forwarding enable/disable and finite RAW cursor identity challenges
with restoration. It does not retune
dividers or the PM12 PLL, or program MCU/CPLD/NVM. Default transport mode applies
no external analog stimulus. Optional ADC mode is described below.
The MCU SPI-scratch test includes restoration; sensors are observations.

Three explicit discovery reads are preserved; the last two must match the
expected native application identity. A first-request failure stays recorded.
A new strict endpoint-bound session then runs `transport_check.py`: both ADC
banks, all12channels,4096words/channel, each buffer read twice with a generation
check. Rejected buffers stay in the measurement directory. Firmware-readback
PASS is a prerequisite, not ADC analog acceptance.

`--startup-probe` preserves an unsuccessful first discovery block, reads passive
PM USER1 telemetry and Kasli frame/drop/init counters, then issues ten separately
labelled discovery requests with new transaction IDs. No PHY reset, RX-mode write
or write retry occurs. The final two replies must still match before a session
can begin; later recovery never becomes a passed first-startup claim. Host route,
ARP-neighbor and actual NIC speed/duplex observations are kept with the attempt.

Before discovery, `lhc_clock_check.py` compares a finite SYS/fixed-Ethernet counter
ratio against40.0787MHz×3=120.2361MHz (500ppm tolerance). This uses nominal125MHz
Ethernet PLL as reference, never assumes SYS=125MHz and is not calibrated metrology.

For a freshly declared fitting, optional `--adc-channel N --adc-points 17
--adc-phase 0 --adc-window before-str` runs a preliminary ADC sweep through the
existing `board_session.measure`/`adc_line_test.py` entry. The selected channel
must have both bank coherency checks pass and its USB/DAC routes declared before
stimulus. Common voltage limits, identity guards and parking cleanup remain.
Raw child-process IPbus traffic is captured via `FIT_IPBUS_TRACE_DIR` in the
native client; the acquisition wrapper sets this to its own `ipbus-traces/`.
The hook changes no request, response, timeout or retry policy.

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

Historical prepared plan (subsequently executed):
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T143320Z-ethernet-plan-10935734`
Earlier preparation directories remain preserved. This plan adds source pinning
and offline trace verification to the same reviewed bitstream pair; it does not
change the proposed clock operation. The owner was asked for authorization via
the asynchronous question and explicitly approved it, reiterating LHC clock
operation with Kasli as rate translator. The entries below describe that earlier
read-only preflight; completed batches supersede its live-readiness observation.

| Coverage | Result |
| --- | --- |
| Current physical DNA, console, PGOOD | PASS |
| Kasli USB identity and original-state CSR observations | PASS |
| Current Ethernet/IPbus identity request | Timeout; raw request/error retained |
| Post-CPLD-programming physical ADC transport | NOT_RUN; needs temporary matched fixture |
| Stimulated ADC/integrator/timing | NOT_RUN |

The timeout does not identify a faulty board. The observed bridge baseline is
consistent with the neighbor's original-image restoration; a disk LPM profile
alone never establishes live IPbus readiness. The later explicit clock-path
authorization is separate from the already completed, approved CPLD programming.

## Completed first batch and retained failed restart

First batch: `setup/20261126T143944Z-ethernet-batch-eaaba71c`, session
`20261126T144334Z-9ad211f8`, selected receipt
`measurements/transport-e2e895b5/measurement.json`, under the same UID root
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B`.
Transport24/24PASS, MCU/SPI PASS;1633sent/1633received UDP datagrams, zero receive
errors/read retries. Original images/saved clock path and final DNA/PGOOD/CSRs
restored/verified. No external stimulus in this batch.

`analyze_transport.py` recomputes STR/word coherency with the existing decoder,
preserves failures and exports JSON/CSV plus raw source and offline tools.
Selected analysis: `analysis/20261126T144334Z-coherency-before-str-v2`.
23/24buffers PASS; ch11bank0FAIL, wrong STR edge count. It is not an analog
acceptance or a proven component defect. Phase was not recorded by that source.
The first analysis directory is retained: its packaged verifier had a JSON
integer-key roundtrip bug, corrected in v2 with a regression test. Raw data and
physical diagnostic decisions were unchanged.

Verified partial release: `releases/20261126-ethernet-transport-v2`, including
dossier and `report-inputs/{measurements.json,coverage.csv,series.csv}`. Full89-case
matrix retained:2PASS_FUNCTIONAL (MCU/finite Ethernet),1COMPLETE(sensor observations),
86NOT_RUN; ch11 STR failure is an explicit open item. No analog curves yet.
Archive SHA256 `4e0865d091a6b54be5bafceea98b9909617cb3301dfde4ddc458c88825a24ab6`,
7,970,144bytes, archive readback PASS. SMB upload to192.168.2.6:445 was refused;
local verified package remains available. Do not claim a remote copy was verified.

Second batch: `setup/20261126T145248Z-ethernet-batch-d7a863b2`, ERROR before analog
stimulus, all3discovery requests timed out. LHC ratio check PASS, observed SYS
120.244842MHz relative to nominal Ethernet PLL, +72.7ppm from expected120.2361MHz.
Both original images and saved clock path restored; final audit/DNA/PGOOD PASS.
The attempted ADC scan did not run and no second session was created.

Third attempt adds passive startup telemetry and separate follow-up discovery:
`setup/20261126T150138Z-ethernet-batch-42b1e26f`, plan
`setup/20261126T150131Z-ethernet-plan-e222eb17`. Consult result.json and canonical
leases for actual live state; no concurrent hardware access is allowed.
