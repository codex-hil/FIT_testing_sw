# Session analysis and partial report exports

For a true phase hysteresis characterization, use the bounded Ethernet runner
with `--fixture-kind phase --phase-channels CHANNEL --phase-bidirectional`.
After zero initialization it acquires101 upward and101 downward DAC settings,
plus as-found/baseline/restored captures (205 total for one repeat). Downward
raw files use the distinct `sweep-down` stage. Both branches share the first
upward zero phase; never re-zero the downward branch. The normalizer replays
all205 captures and retains branch differences without inventing a hysteresis
acceptance limit. The existing zero-return guard is unchanged.
Render retained data with `cfd_simulator/plot_phase_scan.py SOURCE --plot
--out NEW_DIRECTORY`; it preserves the source and snapshots CSV/report/render
sources. An old upward-only scan is explicitly labelled as lacking a downward
branch; its final zero-return point must not be drawn as a measured down sweep.

To track a phase fault after moving unchanged testers/cables between DUT
channels, use `compare_phase_fittings.py --before FOUR_RECEIPTS --after
FOUR_RECEIPTS --same-fixture-paths --out NEW_DIRECTORY`. The explicit continuity
flag records the operator's confirmation. It binds cases to physical UID and
discovered slot/port/lane map, checks native parent/capture hashes, and reuses
the shared phase raw validator. It snapshots the needed raw data and tools;
`--verify DIRECTORY` replays the comparison offline. Results associate a failure
with the entire tester/cable/Kasli-port path, without isolating one component or
inferring a failure probability from one before/after trial.

HDMI connector retest after a wiring/TVS change: enroll the actual board again,
then explicitly bind the reviewed artifacts with `link_profile.py --board-only
--bind-artifacts-to-board --profile-out NEW_PROFILE` when changing DUT UID. This
retains the historical artifact-qualification UID; it is not physical acceptance
of the newly selected board. Declare `station_config.py --fitted
--hdmi-connected --kasli-sfp0-lan` without CFD/analog fitting, then use the bounded
Ethernet runner's `--hdmi-only`. It retains physical identity, endpoint, LHC,
held-HDMI and restoration guards, reads diagnostic SPI addresses0/1/2 twelve
times and freezes raw clock-monitor records. It skips the full MCU/sensor,
ADC transport, DAC and CFD tests. The shared board validator and exporter accept
`hdmi-connector` receipts; only the HDMI case is selected in the89-case matrix.
Use `board_check.py --verify MEASUREMENT --out NEW_JSON` to replay frozen HDMI
clock records and compare the native validation, without any hardware access.
Its result is also retained as `source/board-validation.json` in new exports.
`--related` accepts a sealed same-UID successful enrollment. A failed admission
without DNA can be included explicitly as `--unbound-enrollment PATH`; its UID
must remain null and its context never becomes a DUT acceptance measurement.

Selected-channel phase series: use the bounded Ethernet batch runner with
`--fixture-kind phase --phase-channels 1 2 3`. Default errors still stop the
series. Explicit `--continue-phase-return-errors` may continue only after a
complete raw-replayed phase-return failure, accepted DAC-zero command and
checked per-channel inhibition/PGOOD. Other failures abort immediately. Each
channel keeps its raw104captures, source snapshots, return deltas and cleanup;
the parent remains ERROR if any return failed. Fresh four-port discovery and
physical identities remain mandatory. Normalize with the timing adapter's
`--retain-failed-parent` when needed; unselected channels are not invented.

Use the existing campaign adapters directly on a guarded board_session. They
recognize `session.json`, require an explicitly registered native measurement,
check UID/channel, complete wrapper status, physical identities before/after,
declared routes and FPGA build, then reuse the existing raw validators and
analyses. An EEPROM number alone never binds data to a board.

```sh
PY diagnostics/pm12/acceptance/campaign_adapters.py adc-dc \
  --source ADC_MEASUREMENT/native --root SESSION --batch session --out NEW_DC
PY diagnostics/pm12/acceptance/campaign_adapters.py adc-lines \
  --source ADC_MEASUREMENT/native --root SESSION --batch session --out NEW_LINES
PY diagnostics/pm12/acceptance/campaign_monitor_adapter.py \
  --source MONITOR_MEASUREMENT/native --root SESSION --batch session --out NEW_MONITORS
PY diagnostics/pm12/acceptance/campaign_smu_adapter.py \
  --source DAC_MEASUREMENT/native --root SESSION --batch session --out NEW_DACS
PY diagnostics/pm12/acceptance/campaign_timing_adapter.py tdc \
  --source TIMING_MEASUREMENT/tdc --root SESSION --batch session --out NEW_TDC
PY diagnostics/pm12/acceptance/campaign_timing_adapter.py gate-phase \
  --source TIMING_MEASUREMENT/tdc --root SESSION --batch session --out NEW_PHASE
```

`PY` is `/srv/codex-hil-nvme/tool-venvs/fit-measurements/bin/python`. The legacy
campaign-root interface remains supported; `--batch session` is only a placeholder
when a guarded session root is supplied. The adapters do not access hardware.
Factory fixture labels remain null when not independently established.

`mcu_analysis.py` is the common live/offline reply checker for the15-command
MCU sequence. The four read-only sensor queries (`@INA4/5/6`, `@POWER`) may
repeat at most twice after a reply consisting entirely of `ERR I2C BUSY` lines.
Each attempt and auxiliary read-only `@I2C` owner snapshot is retained; delays
are250ms then500ms. No write/scratch command, timeout, NACK or other error is
retried. Incomplete replies and exhausted BUSY remain ERROR. The same checker
replays the recorded UART/chip-ID/restored-SPI evidence in board/transport
validators; sensor numerical acceptance remains separate.

`offline_replay.py` can run a bundled analyzer with original project files,
network and device access unavailable, and compare its result byte-for-byte:

```sh
PY offline_replay.py --package RELEASE --scratch SCRATCH \
  --script RELEASE/source/additional/CASE/analysis-sources/ANALYZER.py \
  --expected RELEASE/source/additional/CASE/campaign-result.json \
  --actual SCRATCH/NEW_RESULT/campaign-result.json --receipt SCRATCH/replay.json \
  -- ANALYZER_ARGUMENTS
```

Python/scientific dependencies still come from the recorded installed analysis
environment. The tool is a dependency-closure check for trusted shared analysis,
not a sandbox for untrusted programs. It disables bytecode writes into the package.
The optional `--fixture-kind balance` bounded acquisition reuses
`production_integrator.py` and `balance20.py`, with fresh port discovery and
explicit selected J6/DAC pair. It characterizes the selected channel at phase
code32768, with100uV fine steps, common translation and independent returns;
the commanded phase and input parking are restored by existing cleanup.
Normalize its `BALANCE_MEASUREMENT/balance` with
`campaign_balance_adapter.py --source PATH --root SESSION --out NEW_OUTPUT`.
This replays the retained executed `plot_balance20.py` and decoder on raw
buffers and requires exact equality with the native numerical summary. Its
receipt is COMPLETE, not manufacturing PASS; no tolerances are invented.
For session timing, the registered wrapper must be COMPLETE and its discovered
physical port map must agree with the native captures. Paired-lane phase scans
are replayed from every raw gzip through `phase_estimator.estimate`, with the
hardware phase records checked against raw bits, monotonic capture epochs,
all101 codes and zero-baseline return. The configured LHC timebase is retained;
phase discontinuities stay visible and are not a continuous-range certificate.

For a closed ERROR timing parent, explicitly add `--retain-failed-parent` to
the timing adapter. It requires the hashed registered wrapper, physical cleanup
identity and retained cleanup. A complete raw TDC stage is replayed and emitted
as COMPLETE, never PASS from an ERROR parent. A fully captured phase scan whose
zero-return criterion failed is replayed from all104 raw captures and emitted
as FAIL; the recorded deltas must agree with the raw samples. Missing scans stay
NOT_RUN. This option does not relax the live phase-return guard or rerun hardware.

For a closed failed balance acquisition, the balance adapter's explicit
`--retain-failed` replays captured buffers with the exact retained `align` and
`point_mean` numerical functions and retained ADC decoder, without importing
hardware drivers. Valid/invalid decisions, timing, templates and point means
must match. The receipt remains ERROR and includes baseline waveforms; it never
infers a balance root from incomplete points. Cleanup identity and source hashes
remain mandatory. The normal complete-characterization path is unchanged.

Normalized data include raw acquisition copies, guarded session-parent records,
station configuration and portable analysis-source dependencies. ADC numerical
metrics, curves and acceptance decisions come from the shared ADC raw validator,
line-state analysis and regression/FFT code. The FFT timebase is explicitly
assumed from the recorded2×LHC reference, not a calibrated frequency measurement.
Applied phase code and decoder sample window are explicit in the receipt.
Four-phase-removed RMS is a separate statistic from total RMS; neither is a
calibrated ADC-only noise qualification. Do not replace one with the other.

Build a partial report package with explicit case selection:

```sh
python3 diagnostics/pm12/acceptance/session_board_export.py \
  --session SESSION --measurement TRANSPORT_MEASUREMENT --out NEW_RELEASE \
  --case-receipt adc-dc:1=NEW_DC/campaign-result.json \
  --case-receipt adc-lines:1=NEW_LINES/campaign-result.json \
  --related CLOSED_BATCH --related PREPARED_PLAN --related CLOSED_COHERENCY_ANALYSIS \
  --related-session OTHER_SESSION_USED_BY_EXPLICIT_CASES
```

Add `cfd-monitor:N` and `cfd-dacs:N` receipts per channel after their analyses.
Additional receipts must match the exact case/test/channel/UID and cannot replace
board checks. All89 cases remain present; other cases stay NOT_RUN. Complete
sensor observations are COMPLETE, not numerical acceptance. Error batches,
initial request failures and failed coherency analyses included via `--related`
remain explicit open items, including when a later independent repeat passes.
The shared dossier exporter produces `measurements.json`, `coverage.csv` and
`series.csv`. No report-only calculations or converters are needed.

For a consolidated same-board release, add `--boundary CLOSED_BOUNDARY` to
select its JTAG case explicitly. This replays the shared raw vector/control
decoder, retains native and restoration errors, and includes counts, raw logs
and offline tools. An old ERROR is not replaced by NOT_RUN or promoted because
its individual connectivity stages passed. Use `--related` for the earlier
same-UID attempts as well; never select a boundary record from another board.

Use `--related-session` for every other guarded session from which explicit
case receipts were selected. It bundles the actual session.json, station,
identity logs and all registered acquisitions, preserving their hashes rather
than inventing a reduced replay session. Copied related sessions already sit
under their canonical UID directory in `source/related-sessions/UID/SESSION`.
The primary session's original name is recorded in source/provenance.json;
copy source/session to `REPLAY/UID/PRIMARY_SESSION_NAME` before replay.
Use `--failed-session` for a failed admission, including raw tool/identity logs.
Historical failed sessions without an original root manifest are labelled as
such; the release hashes the retained copy and never promotes them to PASS.

For offline replay, extract a selected case with `dossier.py extract`. Recreate
the extracted `session/` at `REPLAY/BOARD_UID/ORIGINAL_SESSION_NAME` (the session
loader checks the UID directory), then run its normalized case's bundled
`analysis-sources/campaign_adapters.py` with that copied session and native data.
The analysis sources include their dependencies; no original checkout, hardware,
network, Vivado or conversation context is needed. Numerical Python dependencies
are the same report environment noted above. Direct raw revalidation also uses
the bundled `validate_adc_lines.py` and `adc_decode.py`.

Second-board ADC1 validation on2026-11-26:34captures/139264raw words,17points/bank,
phase0, before-str. DC and adjacent-line checks A/B PASS under their stated
functional criteria; not a dense257-point or calibrated INL/DNL qualification.
DC/line receipt JSON reproduced byte-identically from a copied session and
bundled tools before packaging. Later normalized v2 adds explicit phase/window
metadata without changing the data or numerical results; previous versions kept.

## SMU fitting and final-state checks

Use `station_config.py --shared-monitors-force-local --smu-host CURRENT_IP
--smu-serial EXPECTED_SERIAL` only after the owner confirms common monitor wiring
to ForceHI/LO without remote Sense. It creates a new config and adds the canonical
`b2910bl-SERIAL` lease. Default configurations do not declare that connection.
Driver identity is verified before any configuration/write to the instrument.

The observed B2910BL MY63320299 is at192.168.2.5, MAC80:09:02:1e:82:d6 (fresh SCPI
and neighbor confirmation). Old192.168.2.19 is RFSP9T and was rejected before
writes. Treat addresses as hints and recheck identity. No DHCP/host settings were
changed. `fixture_batch.py` now runs shared `smu_finish_state.py` after DAC sweeps,
with explicit serial/endpoint arguments, preserving its OFF/HIZ/0A/local-sense,
all-monitor-inhibit and TCA-mask readback before closing the measurement manifest.

## Publication after endpoint changes

`publish_release.py --host CURRENT_HOST` overrides only this attempt; private
credential files stay unchanged. Use `--verify-existing RELATIVE_ARCHIVE
--verify-existing-sha256 TRUSTED_SHA256` to read back known existing content
before allowing upload to a newly observed endpoint. Failures get separate
JSON receipts and never become verified remote copies.

Current verified report server:192.168.2.18, neighbor MACd0:37:45:44:7a:dc plus
byte-exact existing boundary archive SHA31836438635ef1e61bd41a4088de49001ef76925475a4fcf6725f2231ef82a76.
The new ADC1 package was uploaded and read back PASS at
`\\192.168.2.18\codex-hil\ALICE\PM12-test-reports\PM12-K7-2A17A1B40221242B\lhc-adc01-preliminary-20261126-v1`.
Its SHA256 is `c06b53aa94d3eba0c3d8734dce4aab334c866d44eaea200f9b3d3e9ca1c1ee81`.
Old192.168.2.6 refused the earlier connection; that attempt remains an error.
