# Explicit CPLD provisioning

## Completed second-board setup, 2026-11-26

Run: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T141145Z-cpld-program-f51c920b`

| Coverage | Result |
| --- | --- |
| Approved normal20 image programmed and vendor-verified | PASS, 12/12 CPLDs |
| Independent double-pass NVM comparison against JEDEC | PASS, 55,341 fuses/device, zero differences |
| Independent double-pass SRAM comparison against JEDEC | PASS, 55,341 fuses/device, zero differences |
| Functional-mode return and final physical DNA/PGOOD | PASS; same UID, console responds |
| Offline integrity and raw-data reanalysis | PASS via repo tool and independently via packaged source snapshots |
| Fresh physical ADC transport after programming | NOT_RUN |
| Stimulated ADC, integrator and timing acceptance | NOT_RUN |

Acquisition COMPLETE, firmware verification PASS, analog acceptance NOT_EVALUATED.
Canonical leases released; no controller left running. MCU/FPGA images and
clock configuration were not programmed or changed by this operation.
Earlier constant-`0x3fff` failures stay preserved and have not been retested.
The selected static-LPM profile is still a disk artifact: this setup did not
load the matched PM12/Kasli pair or establish current IPbus readiness.

## Procedure

Provisioning is separate from acceptance measurements. Use `cpld_candidate.py`
to prepare a concrete UID-bound proposal, review its exact artifact and targets,
and obtain explicit authorization. A historical readback or a ready proposal
does not itself authorize a write. Do not rerun MCU programming for this step.

The owner approved the normal20 proposal on 2026-11-26 for all 12 CPLDs of
`PM12-K7-2A17A1B40221242B`, JEDEC SHA-256
`bbcae0c51ae947ee73ea7c2ab94821edae838a865bea243278ffaa04f8e58726`.
This supersedes the pending-approval state in CPLD_READINESS.md for this exact
proposal and target only. It does not authorize other firmware or board UIDs.

```sh
/home/codex-hil/kasli-diot-bringup/.venv/bin/python \
  diagnostics/pm12/acceptance/cpld_program.py \
  --station /path/to/station-enrolled.json \
  --proposal /path/to/reviewed-proposal \
  --root /srv/codex-hil-nvme/pm12-board-sessions \
  --approve-uid APPROVED_BOARD_UID \
  --approve-jed-sha256 APPROVED_FULL_SHA256
```

The shared wrapper rejects mismatched authorization before hardware access.
It holds the canonical station leases throughout, checks PGOOD/physical DNA,
preserves two-pass NVM readback, rechecks DNA immediately before writing, then
executes the copied, hash-verified native vendor vectors. No programming retry,
unknown-state rollback, FPGA/MCU loading or PLL/divider change is automatic.

After the vendor verify sequence it reads NVM and SRAM independently, twice
each, on every channel. The existing vendor-map algorithm in
`adc/tools/make_rows.py` is now importable and shared by the provisioning verifier
and the original CLI. Comparison covers all 55,341 JEDEC fuses per device.
Unmapped/spare/security/user fields are not presented as JEDEC fuse validation;
the complete raw 82-row observations are preserved. Any mismatch prevents PASS.

The wrapper rechecks DNA before returning all CPLDs to functional mode, sets
BYPASS/TAP reset and checks physical identity and PGOOD again afterwards. Each
run gets a new UID-specific `setup/TIMESTAMP-cpld-program-ID` directory. Errors
and partial writes remain recorded; inspect them before authorizing a new run.

Offline validation requires no board, server or proprietary tool runtime:

```sh
python3 diagnostics/pm12/acceptance/cpld_program.py --verify /path/to/run
# The run also carries the tool/dependency snapshots and vendor map:
python3 /path/to/run/sources/cpld_program.py --verify /path/to/run
```

The verifier checks the file manifest and recomputes JEDEC comparisons from
raw buffers. Keep `proposal/`, `sources/`, logs and identity records together.
`firmware_verification=PASS` qualifies the loaded configuration readback; it
does not qualify ADC accuracy, gate frequency, timing or analog behavior.
Those require separate identity-bound measurement sessions under the matched
static-LPM PM12/Kasli fixture, with actual fitting declared again after changes.

Software validation includes archived physical native-adapter readbacks matching
the known JEDEC, rejecting a different earlier image, and rejecting wrong UID or
SHA authorization before acquiring hardware. Historical observations used by
tests remain reference fixtures and are never attributed to the current board.
