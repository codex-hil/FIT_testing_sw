# CPLD readiness and readback inventory

## Second board, 2026-11-26

Canonical UID: `PM12-K7-2A17A1B40221242B`, freshly read DNA
`2A17A1B40221242B`. EEPROM serial 1803 is not unique. Console responds,
power-good checks passed, and the console reports primary clock/PLL locked.
These observations do not qualify the clock frequency or IPbus transport.
The owner confirmed CFD on channels 1–4 and both analog USB connections on
channel 1. CPLD programming history is unknown.

Raw read-only inventory:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T133820Z-cpld-inventory-c3b50a2b`

Normalized export and offline parser snapshots:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/analysis/cpld-inventory-20261126T133820Z`

| Coverage | Acquisition | Interpretation / missing measurement |
| --- | --- | --- |
| Current DUT identity and console | COMPLETE | DNA matched before and after; PGOOD good |
| CPLD NVM, 12/12 | COMPLETE | Two identical passes before and after SRAM read; all logic rows read as ones |
| CPLD SRAM, 12/12 | COMPLETE | Two identical passes; all logic rows read as ones |
| CPLD functional-mode return | COMPLETE | Explicit disable, BYPASS and TAP reset; subsequent DNA/console check |
| Installed CPLD firmware | NOT_VERIFIED | Uniform readback does not prove blankness, security state or a defect |
| ADC physical data | Earlier ERROR | Neighbor's LPM transport diagnostic found constant `0x3fff`; no ADC acceptance |
| Stimulated analog, integrator and timing tests | NOT_RUN | Requires verified functional firmware and a fresh matched LPM fixture session |

No CPLD NVM/SRAM programming, MCU/EEPROM/fuse programming, FPGA loading,
clock changes or external stimulus occurred in this inventory. COMPLETE means
acquisition completed; acceptance remains NOT_EVALUATED. Closed earlier-board
data and the previously released second-board boundary dossier stay unchanged.

## Shared acquisition and offline analysis

Use the canonical lease set from a freshly enrolled station configuration.
The inventory checks physical DNA and PGOOD before accessing the chain,
copies native read adapters, saves full logs/configuration/source snapshots,
then explicitly returns all CPLDs to functional mode and rechecks identity.
It rejects missing/duplicate rows, inconsistent USERCODEs and unequal passes.

```sh
/home/codex-hil/kasli-diot-bringup/.venv/bin/python diagnostics/pm12/acceptance/cpld_inventory.py \
  --station /path/to/station-enrolled.json \
  --root /srv/codex-hil-nvme/pm12-board-sessions

python3 diagnostics/pm12/acceptance/cpld_inventory.py --verify /path/to/raw-inventory
python3 diagnostics/pm12/acceptance/cpld_inventory.py --verify /path/to/raw-inventory \
  --export /path/to/new-analysis-directory
```

Export creates `inventory.json`, `inventory.csv` and offline tool snapshots.
The exported `offline-tools/cpld_inventory.py --verify /path/to/raw-inventory`
also runs without hardware or the original checkout. Keep the raw directory
alongside that export; its hashed logs are the basis of reanalysis. Every
acquisition/export uses a new directory and refuses an existing output.

## Concrete firmware proposal; not programmed

Reviewed package:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/proposals/cpld-normal20-20261126-v2`

JEDEC SHA-256:
`bbcae0c51ae947ee73ea7c2ab94821edae838a865bea243278ffaa04f8e58726`

This XC2C128-7-VQ100 test image multiplexes ADC A/B, forwards/tags EV, emits
STR from CLK80 and supplies normal nominal 20 MHz INTA/INTB gates. It is not
the slowed 2 MHz or held-reset image. The proposed target is all 12 CPLDs of
this exact UID. The package includes JEDEC, VHDL, pin constraints, fitter
report, vendor vectors and historical qualification snapshot. Historical
qualification belongs to the reference fixture, not this board.

The shared `cpld_candidate.py` validates JEDEC checksum/device/hash and the
historical qualification, authenticates the current Dell source host by pinned
SSH key plus hostname/MAC, and checks its JEDEC matches before copying source.
It never accesses the DUT. Reuse it for subsequent UID-bound proposals:

```sh
python3 diagnostics/pm12/acceptance/cpld_candidate.py \
  --station /path/to/station-enrolled.json \
  --reference /srv/codex-hil-nvme/fit-original-gates-20261106 \
  --out /path/including/BOARD_UID/new-proposal
python3 diagnostics/pm12/acceptance/cpld_candidate.py --verify /path/to/proposal
```

The first prepared package is retained at `cpld-normal20-20261126`; v2 adds
the historical qualification snapshot, JEDEC parser and offline verification.
Both contain the same JEDEC. No programming approval has been given. Under
the owner's explicit prohibition on automatic CPLD changes, obtain approval
for this exact artifact and target set before implementing the guarded write.
Do not launch the archived vendor vectors directly against a live chain.

Before the next ADC acquisition, establish a new identity-bound session with
the qualified matched static-LPM PM12/Kasli image pair and the actual clock
path. The neighbor restored original images at the end of its 26 November
diagnostic, so its transport PASS does not establish current IPbus readiness.
See the current TESTING_HANDOFF.md and PRODUCTION_WORKFLOW.md for those hashes
and fixture save/restore procedure.
