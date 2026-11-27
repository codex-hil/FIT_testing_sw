## 27 listopada 2026 — charakterystyka ch4 pokazana; pełna histereza czeka na tester

No active hardware job. Owner asked to show DAC up/down versus phase on failed
physical ch4. Existing closed measurement has ONLY101upward points plus one
final direct return to zero, NOT a downward sweep. Plot shows early6ns jump,
then stepped response and finalzero about+6.24ns. Do not invent a down branch
or conclude a hysteresis loop from that single return point.
Portable plot artifact: analysis/20261127-channel04-upward-characteristic-v2
under UID2A17A1B40221242B; original r1 plot kept. Native source session173353Z-
722c4922/measurements/timing-de56dfca/phase-ch04 unchanged. Plot numeric analysis
replayed byte-identically with original project/network/devices denied. Repo
figure/SVG/analysis/proof in evidence-board2-phase-hysteresis-20261127.

ASYNC question pending: move same tester fromch8 back toch4 retaining RJ45 and
Kasliport0. No confirmation received. Last confirmed fitting remains5–8;
DO NOT declare new4/5/6/7 fit or begin dependent hardware work until confirmed.
New shared --phase-bidirectional mode prepared in Ethernet/fixture/phase runner:
101up +101down, distinct sweep/sweep-down raw files, as-found/baseline/restored
=205captures, same initial upwardzero reference for both branches. Full raw
normalizer replay and plot support, no independent down re-zeroing and no
invented hysteresis acceptance limit. Existing1bin phase-return guard retained.
158acceptance +16phaseflow tests PASS (synthetic205raw replay and down-failure
restore included). No new physical hysteresis result. Fresh enrollment/map and
new session/config required once fixture move is confirmed. Closed v7 unchanged.

## 27 listopada 2026 — testery1–4→5–8: faza PASS, błąd nie odtworzony, pakietv7

Fresh DUT DNA2A17A1B40221242B, enrollment39154bae. Owner explicitly confirmed
unchanged tester↔RJ45cable↔Kasliport paths after moving CFD1–4 toPM12ch5–8.
Fresh discovered slot7map port0→ch8,1→7,2→6,3→5. Partia8ef0f3c9 COMPLETE,
sesja20261127T120955Z-82ba48b3, phase-8c141068. Each101DACsettings/104raw.
Phase-return [bins]: ch5=0/0,ch6=0/0,ch7=−1/0,ch8=0/0; allPASS, same±1binlimit.
Port0path previously onch4 returned+5.997/+6.0binsFAIL; now onch8 returned0/0.
Failure NOT REPRODUCED with same fixture path. Do not conclude isolated CFD
fault or damagedch4: one trial does not isolate tester/cable/Kasli/PMchannel or
intermittency. Other3paths passed both fittings. OldFAILch4 stays retained.
Shared compare_phase_fittings.py binds UID/map/artifacts, verifies native hashes,
replays104raw/case with same phase validator, produces comparisonCSV/JSON and
portable verification. Selectedcomparison analysis/20261127-phase-fixture-comparison-v2;
v1 kept; v2 only adds verifier JSON output, no numerical change.

MCU/transport/12HDMI/identity/LHC/privateclock guards PASS. No privatePHYreset
needed, no analogUSB/SMU route declared. NoMCU/CPLD/NVM/PLLdivider changes.
All original SRAM/Si/PCA/mux/DIO/baseline restored, final DNA/PGOOD PASS.
Canonicalleases RELEASED, no active hardware acquisition. Reidentify next DUT.

Verified release `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/releases/20261127-phase-fixture-move-v7`.
Dossier+measurements.json/coverage.csv/series.csv; cumulative89:17PASS,
3PASS_FUNCTIONAL,5COMPLETE,1FAIL,2ERROR,61NOT_RUN; REVIEW. All23selected caseJSON,
current board validation and fixture comparison reproduced byte-identically
using ONLY packaged inputs/tools with originalproject/network/devices denied.
157softwaretests PASS. Archive274793079B, localreadbackPASS, SHA256
`8074f3e6dbd32f51c8bcaa189a3795e1c65b1b01356bd48974b4f05bce789bff`.
Publication PENDING: NAS192.168.2.18 has no fresh resolved neighbor identity and
one read-only probe no reply; no credentials/network/router/power changes.
Verified local archive available. Repo evidence-board2-phase-fixtures-20261127
contains comparisonCSV/JSON, release receipt and offline replay proofs.
Closed earlier first/second-board data unchanged. Original restored SRAM does
not establish operational privateIPbus; next test requires explicit matchedLPM.

## 27 listopada 2026 — druga PM12, testery przełożone1–4→5–8, faza aktywna

Fresh enrollment39154bae potwierdza DNA2A17A1B40221242B. Owner confirmed SAME
four testers, each retains SAME RJ45 cable and SAME Kasli port after moving
physical PM12channels1–4→5–8. No analogUSB/SMU fitting declared. Previous map
slot7port0→ch4 failed phase return+5.997/+6bins,ports1/2/3→ch3/2/1 passed.
Current map must be freshly discovered; do not assume order5–8. Association is
with entire tester+cable+Kasli-port path, not isolated CFD fault proof.
AKTYWNA `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261127T120602Z-ethernet-batch-8ef0f3c9/result.json`.
Plan246593c2, selected5–8,101DACcodes,1ssettle,same1binreturncriterion. Explicit
bounded continuation only after complete raw-replayed return failure and checked
inhibition. Fresh UID/endpoint/clock/MCU/transport/HDMI guards; full rollback.
Canonicalleases held; no concurrent hardware or loaded-source changes.
New offline compare_phase_fittings.py reuses raw validator/native manifests,
snapshots portable comparison inputs and refuses mixed UID/changed fixtures.
Repo evidence-board2-phase-fixtures-20261127/index.json. First-board TVS retest
is closed; its local package verified, SMB publication still pending offlineNAS.

## 27 listopada 2026 — pierwsza PM12: HDMI po TVS PASS, sprzęt zwolniony

Owner temporarily connected first board after soldering TVS at HDMI. Fresh DNA
3A17A1B402212223. Enrollmentefd1d3c2 PASS after JTAG ribbon connected; prior
9f5812ea no-devices error stays explicitly UNBOUND, not a DUT measurement.
Partiad0787edc COMPLETE, sesja20261127T110022Z-cc05cfef, measurement
board-final-ba24b5a6 with test=hdmi-connector PASS. HDMI SPI addresses0/1/2:
0x4844/0x4d49/0x0001, four repetitions each,12/12PASS. HDMI enable1/state9/
divider600 same before/after.12frozen clock-monitor buffers replayPASS; valid
full windows MCLK256,GTREF640,SYS256, no system-clock-loss trigger. LHC40.0787MHz,
Ethernet data via Kasli. No privatePHYreset needed. Initial discovery timeout
and threeSFP0 probe timeouts retained; do not claim startup/loss qualification.
No analog/CFD/TDC/DAC/fullMCU/sensor tests, no MCU/CPLD/NVM/PLLdivider writes.
Both approved original SRAM images and exact Si/PCA/mux/DIO/baseline restored;
final DNA/PGOOD PASS, canonicalleases RELEASED, no active hardware job. Board
was declared ready to unplug. Always reidentify the next attached DUT.

Verified local package:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-3A17A1B402212223/releases/20261127-hdmi-after-tvs-v1`.
Dossier+measurements.json/coverage.csv/series.csv. This HDMI-only retest matrix:
1PASS_FUNCTIONAL,88NOT_RUN; no overwrite/merge of closed historical results.
Raw clock/SPI/identity/config/source/preparation/error records included. Shared
board_check.py --verify replay byte-identical from package with network/devices/
external project files denied.155softwaretestsPASS. Archive8150159B,
SHA256 `079165ef6fbdd1bc2320d90d690734d87a6a1cfb7b40c3c72a7ad40bbf39fb16`,
archive readbackPASS. SMBpublication PENDING:192.168.2.18 Errno113 No route;
mDNS Greg-CTI unresolved, canonical read-only inventory refresh found no current
NAS MACd0:37:45:44:7a:dc observation. Preserve publication-error receipt; no
router/credentials/power changes. Local verified package is available.
Repo evidence-board1-hdmi-tvs-20261127 contains index/manifest/replay/error.
No ESD/transient or calibrated analog SI qualification inferred from this test.

## 27 listopada 2026 — pierwsza PM12 po dolutowaniu TVS HDMI, test aktywny

Owner temporarily swapped DUT to first board and added TVS to HDMI. Fresh
identity confirms DNA3A17A1B402212223, NOT second-board242B. Enrollmentefd1d3c2.
Before owner connected JTAG, unbound enrollment9f5812ea failed no devices;
raw/error preserved outside DUT UID. MCU/power responds. Closed old data unchanged.
AKTYWNA partia `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-3A17A1B402212223/setup/20261127T105624Z-ethernet-batch-d0787edc/result.json`.
Plan5234dda4, hdmi-only, no fitted CFD/analogUSB declared. No concurrent hardware
or producer-source edits. Matched LPM artifacts explicitly rebound to fresh UID;
historical artifact qualification on242B does not qualify this modified board.
Only SPI diagnostic addresses0/1/2 (12trials) plus raw frozen clock monitor;
identity/endpoint/LHC/heldHDMI/PGOOD/rollback guards remain. No fullMCU/sensor,
ADC transport, DAC, CFD scans. No CPLD/MCU/NVM/PLLdivider programming.
Canonicalleases held by bounded parent, exact final SRAM/Si/PCA/mux/DIO restore.
155softwaretests PASS. Repo evidence-board1-hdmi-tvs-20261127/index.json.

## 26 listopada 2026 — kanały1–3 faza PASS, partia12 zamknięta, pakietv6

Brak aktywnej akwizycji; canonicalleases zwolnione. Partia12 e13267e2 COMPLETE,
sesja214206Z-0a0dd150, phase-3de33e81. Fresh physicalDNA2A17A1B40221242B,
mapaDIO7 port0..3→PM12ch4,3,2,1. Jawnie wybrane1–3, każdy101nastaw i104raw.
Powrót fazy [bin] ch1=0/0, ch2=+0.0395314788/0, ch3=0/0: wszystkie PASS,
limit1bin bez zmian. Żaden błąd return nie wystąpił; opcja continuation nie
została użyta do obejścia wyniku. Ch4 niepowtarzany, jego staryFAIL pozostaje.
MCU/transport/12HDMI/identity guards PASS. Pełny rollbackSRAM/Si/PCA/mux/DIO/
DNA/PGOOD/baseline PASS. Pierwszy privateclock NOT_READY zachowany; w tej partii
FAKTYCZNIE wykonano osobne przygotowaniePHY po fizycznymUSB/JTAG/SHA guard:
UARTCTRL100256→0, ACK/readback, potem coherent clock/PCS PASS. Bez zmian
konfiguracjiPLL/dzielników/CPLD/MCU/NVM. Nie jest to unassisted startup PASS.

Nowy pakiet `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/releases/20261126-lhc-phase01-03-v6`:
dossier oraz measurements.json/coverage.csv/series.csv. Macierz89:13PASS,
3PASS_FUNCTIONAL,5COMPLETE,1FAIL,2ERROR,65NOT_RUN; REVIEW. Wszystkie19selected
receiptJSON byte-identyczne z SAMYCH plików pakietu przy deniednetwork/device/
externalprojectfiles.154softwaretests PASS. Archiwum209833321B, localreadbackPASS,
SHA256 `ec1fbd0cb61d23bacf192376fb780c27556340099235d7bcbccfcb22845fff53`.
SMB192.168.2.18/codex-hil/ALICE/PM12-test-reports/PM12-K7-2A17A1B40221242B/
lhc-phase01-03-20261126-v6: remotehash/readback PASS. Poprzednie pakiety bez zmian.
TDC1–4:128captures raw replay; slopes około−46.18finecode/ns,residual1.23–1.92
przy limicie10, lecz eksport COMPLETE z ERROR parenta partii10; nie nowePASS.
DAC B/C/D1–4:101nastaw×3,SMU PASS. DAC-A1–3 phasePASS,4returnFAIL.
Pozostałeotwarte: integrator1baselineB ERROR,boundaryoverallERROR,ADC2–12,
integrator2–12 iCFD/TDC/faza5–12. Indeks i publication/offline receipts wrepo.
Oryginalne SRAM po rollback nie dowodzą gotowego prywatnegoIPbus; następna
akwizycja wymaga jawnego matchedLPM planu. Nie programuj MCU ponownie.

## 26 listopada 2026 — aktywne testy powrotu fazy kanałów1–3

Owner requested other channels explicitly. AKTYWNA partia12:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T213807Z-ethernet-batch-e13267e2/result.json`.
Plan42bda707; canonicalleases trzyma parent. Nie ruszaj sprzętu ani producer sources.
Jawne --fixture-kind phase --phase-channels1 2 3 --continue-phase-return-errors.
Nowe physicalDNA/USB/JTAG/clock/SFP0/PMIPbus/MCU/transport/HDMI guards przed
pobudzeniem; pełne101nastaw DAC-A,1ssettle i ten sam limit powrotu1bin.
Dalszy wybrany kanał tylko po kompletnym104raw-replayed błędzie powrotu fazy,
zaakceptowanym DAC-A0 i sprawdzonym per-channel inhibit/PGOOD. Inne błędy stop.
Błędy zostają wparentERROR; ch4 nie jest powtarzany.154softwaretests PASS.
Pełny rollback SRAM/Si/PCA/mux/DIO/DNA/PGOOD/baseline obowiązkowy.
Zamknięty pakietv5 i wcześniejsze wyniki pozostają bez zmian.

## 26 listopada 2026 — zamknięte partie10/11, zweryfikowany pakiet v5, REVIEW

Brak aktywnej akwizycji; canonicalleases zwolnione. DUT DNA2A17A1B40221242B.
Partia10 ad818d90: board-final PASS, ADC1dense257/bank COMPLETE; DC/linie PASS.
Mapa DIO7 port0..3→PM12ch4,3,2,1. TDC128captures komplet: eksport COMPLETE,
bez PASS z ERROR parenta. Faza ch4:104raw/101punktów, powrót+5.9971/+6.0binów
przy limicie1bin→FAIL. Faza1–3 nieuruchomiona, brak automatycznego retry.
Partia11 6ea54386, sesja180924Z-f4bee213: board-final PASS, integrator1 ERROR
przed coarse/fine. BankA3poprawne bufory bazowe; bankB3×Ambiguous reference
integration pair. Nie błąd Ethernet ani dowód obcięcia. Wszystkie6raw zachowane
z oryginalnymi decyzjami. Wspólny --retain-failed odtwarza dokładnie retained
align/point_mean + ADCdecoder bez importowania driverów. Żadnego zmyślonego
balansu/gain/PASS.153acceptancetests PASS. Obie partie: pełny rollback oryginalnych
SRAM/Si/PCA/mux/DIO/DNA/PGOOD/CSR PASS. Oryginalne obrazy po rollback NIE dowodzą
gotowego prywatnegoIPbus: następne testy wymagają jawnego matchedLPM planu.
MCU/CPLD/NVM ani generatoryPLL/dzielniki nie zostały w tych partiach zapisane;
prywatnyPHYreset nie był potrzebny i nie został wykonany.

Pakiet: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/releases/20261126-lhc-consolidated-v5`.
Dossier+measurements.json/coverage.csv/series.csv; pełna macierz89:
10PASS,3PASS_FUNCTIONAL,5COMPLETE,1FAIL,2ERROR,68NOT_RUN; disposition REVIEW.
Wszystkie16selected receiptJSON odtworzone byte-identycznie z SAMYCH plików
pakietu przy zabronionej sieci/device/externalprojectfiles. Pakiet zawiera raw,
wersje źródeł, błędy i powtórki11partii/plany, pełne sesje, starsze boundaryERROR,
CPLD inventory/program/verify. Offline Python3.12.3,numpy2.5.4,matplotlib3.10.7.
Archiwum172237628B, SHA256
`47e8f930d0ec5ea42ff9b4dd9ac47d15e5cecaab091fba8ef34f36015a7b207f`.
Localarchive/readback PASS; SMB192.168.2.18 codex-hil pod
ALICE/PM12-test-reports/PM12-K7-2A17A1B40221242B/lhc-consolidated-20261126-v5,
remote readback PASS. V4 zachowany. Indeks/receipts wrepo evidence-board2-ethernet-20261126.
Dalsze otwarte sprawy: faza-returnch4, integratorB1template, boundaryoverallERROR,
faza1–3,ADC2–12,integrator2–12,CFD/TDC5–12; fixturelabels/photos nadal niepełne.
Nie generowano raportu LaTeX/PDF. Nie przypisuj danych doEEPROM1803/innej płyty.

## 26 listopada 2026 — partia10 zamknięta ERROR fazy; osobny integrator w partii11

Partia10 ad818d90 zamknięta. Board-final PASS (MCU/24bufory/12okien zegara i HDMI),
ADC1 dense257/bank COMPLETE; wspólne DC i linie PASS. Świeża mapa DIO7 port0..3
→ PM12ch4,3,2,1. TDC128captures komplet; po rewalidacji raw eksport COMPLETE,
bez promowania do PASS z błędnego parenta. Pierwszy skan fazy ch4 ma104raw,
101punktów, ale powrót DAC-A0 różni się od bazowego o5.9971/6.0binów: FAIL.
Nie zmieniono limitu ani nie powtórzono tej próby. Ch1–3 faza i integrator nie
zostały uruchomione. Pełny rollback SRAM/Si/PCA/mux/DIO/DNA/PGOOD/CSR PASS.
Nowy wspólny --retain-failed-parent odtwarza raw, zachowuje ERROR parenta,
TDC COMPLETE i rzeczywisty FAIL fazy; domyślny guard nadal wymaga COMPLETE.
152testy acceptance PASS. ADC i timing normalizacje w analysis/20261126-*.

AKTYWNA partia11: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T180529Z-ethernet-batch-6ea54386/result.json`.
Plan f554a858: wyłącznie nieuruchomiony wcześniej integrator1/balance; bez retry
fazy. Świeże identity/clock/MCU/transport/heldHDMI guards i pełny rollback.
Nie dotykaj sprzętu ani producer sources podczas aktywnej partii. Pakietv4
budowany z zamkniętych danych partii1–10, oddzielnie od aktywnej11.

## 26 listopada 2026 — partia9 bez zapisu resetu; partia10 UART-preparation aktywna

Partia9 ERROR przed pobudzeniem. Początkowy prywatnyTXcounter0; SFP0 odczytABI
miał timeout zanim dotarł do przygotowaniaPHY. Faktycznie0zapisówCTRL100; pełny
rollbackSRAM/Si/PCA/mux/DNA/PGOOD/CSR PASS. Nie opisuj tego jako nieudanego resetu.
Nie ma nowegoADC/TDC/fazy/integratora. Poprzednie wyniki i wszystkie błędy zachowane.

AKTYWNA partia10: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T172958Z-ethernet-batch-ad818d90/result.json`.
Planbee987dd, jawny repeat-of9. Ta sama procedura link_recovery ma backendUART:
po fizycznymUSB/JTAG iSHA załadowanejKasli, jeśli prywatnyclock/PCS niegotowe,
maksymalniejeden requestCTRL100256→0 zguardami ABI/profil/packet/bridge i readback.
Nie zmienia generatorówPLL/dzielników/SFP0/DIO/MCU/CPLD/NVM. Wszystkie bajtyUART
request/reply/krótkieodpowiedzi zapisywane transparentnie wkasli-uart-traces.
Po przygotowaniu MUSZĄprzejść clock/PCS, do10jawnychread-onlySFP0probes, dwukierunkowe
SFP0UART/IPbus oraz późniejszePM12DNA/endpoint/transport/MCU/HDMIguards. Żadnego
pobudzenia nieidentyfikowanegoendpointu. Dane pomiarowe nadalEthernet. Warm prepared
link niekwalifikuje unassisted startup. Nie edytuj źródełpodTDC, nie dotykajsprzętu:
canonicalleases trzyma parent.152acceptancetestsPASS. Aktualnyindeks wrepo.

## 26 listopada 2026 — partia8: TXclock0; osobne przygotowanie linku w partii9

Partia8 ERROR przed sesją/pobudzeniem:3coherent CLK2okna zTXhalf0, RXhalf30M,
invalid30M iCI0. RatioSYS/LHC PASS. Pełny rollback SRAM/Si/PCA/mux/DNA/PGOOD/CSR PASS.
Nie jest to nowy pomiarADC/TDC ani dowód awariiPM12. PomiarySMU/ADC1 pozostają
zachowane; rozruch translatora nadal wymaga REVIEW. MCUreadBUSYhandling nie
zostało w tej próbie użyte, bo preclockguard zatrzymał przebieg wcześniej.

AKTYWNA partia9: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T171228Z-ethernet-batch-532bdea4/result.json`.
Planc198e33b, jawny repeat-of8 + --prepare-private-link: ODREBNE przygotowanie
stanowiska, po sprawdzeniuUID iSFP0UART/IPbus. Jeśli początkoweclock/PCS niegotowe,
maksymalnie1× istniejące link_recovery.restart (prywatny CTRL100256→0), bez zmian
konfiguracjiPLL/dzielników/SFP0/DIO/MCU/CPLD/NVM. Początkowy błąd zostaje osobno,
po przygotowaniu nowe rawwindows muszą mieć poprawne TX/RX/PCS. Dopiero potem
pełne identity/transport/heldHDMI/MCU guards i planowaneADC1dense257/TDC/faza1–4/
integrator1. Warm prepared state niekwalifikuje unassisted startup. Domyślny
runner nie resetujePHY. Zmianaparametrów wyłącznie jawna i opisana wETHERNET_BATCH.
Nie ruszaj sprzętu lub ładowanych źródeł: canonicalleases pod kontrolerem.
148acceptancetestsPASS. Obaendpointy danych .240/.241 są instrumentowane nativeUDP.

PakietSMUv3 zweryfikowany i opublikowanySMB: 71134076B,
SHA256 `22daf4e06f140f5f3fb3437ba83ea2692048e56eb232c7702871050b51664e51`. Zawiera też pełną sesjęADC3 oraz błędy5/6.
ADC DC/linie i8SMU JSON odtworzone identycznie z SAMYCH plików pakietu przy
zablokowanej sieci/device i odczytach oryginalnych plikówprojektu. V3 nieobejmuje
jeszcze partii7–9. Pełna macierz89:10PASS+2PASS_FUNCTIONAL+1COMPLETE+1ERROR+75NOT_RUN.
Aktualny indeks: evidence-board2-ethernet-20261126/index.json.

## 26 listopada 2026 — partia7 ERROR na odczycie MCU; jawna partia8 aktywna

Partia7: prywatne TX/RX60.118MHz i0invalid w3coherent windows, SFP0 dwukierunkowy
challengePASS, PM12DNA/JTAG/IPbusPASS, transport24/24PASS, HDMI sygnatury3/3PASS.
Pierwsze3discoverytimeouty i10późniejszychPASS zachowane. Full board precheck
zatrzymany przed pobudzeniem i12clocktrials przez @POWER:3×ERR I2C BUSY.
MCU parser offline poprawnie odtwarza transportPASS i tenMCUERROR. Cały stan
końcowy: SRAM/Si/PCA/mux/DIO/DNA/PGOOD/CSR przywrócone PASS. Nie programuj MCU.
Sesja7: `20261126T164043Z-479cb999`; transportfc3de2c5 i board-final60bca5a6.

AKTYWNA partia8: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T165720Z-ethernet-batch-83528b26/result.json`.
Planccd666a4; te sameSRAM/LHC/PM-first, jawny repeat-of7 zpowodem. Zmiana tylko
we wspólnym odczycie: @INA4/5/6 i@POWER mogą wykonać maksymalnie3próby wyłącznie
po całym BUSY; rawkażdej i@I2Cowner są zapisywane; backoff250/500ms. Innebłędy,
timeouty, zapisy i scratch NIE są ponawiane. Same replychecks są wspólne live/
offline, bez MCUfirmware/PLL/CPLD/NVM. Po wszystkichguards planowaneADC1dense257,
TDC/fazaCFD1–4 i integrator1normal20. Nie ruszaj sprzętu/źródeł: canonicalleases.
147acceptancetestsPASS+5MCUtargetPASS. PakietSMUv3 uzupełnia pełną sesjęADC3 i
błędy5/6, replay ADC+8SMU byte-identyczny z zablokowaną siecią i oryginalnymi
plikami projektu. PakietSMUv2 już ma kopięSMBreadbackPASS; v3 nie obejmuje
aktualnej partii8. Najnowszy indeks: evidence-board2-ethernet-20261126/index.json.

## 26 listopada 2026 — partia6 ERROR, jawny eksperyment kolejności SRAM aktywny

Partia6 zatrzymała się przed pobudzeniem:13/13timeoutów discovery, wzrost błędnych
symboli Kasli prywatnego RX; raw PM/JTAG/UDP/host zapisane. ClockSYS/LHC w tolerancji
nie rozstrzyga zegarów GTP TX/RX. Oryginalne obrazy, Si/PCA/mux i DNA/PGOOD/CSR
przywrócone PASS. TDC/faza/integrator nadal NOT_RUN; wyniki SMU są niezależne.

AKTYWNA partia7: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T163517Z-ethernet-batch-63610a0c/result.json`.
Nie uruchamiaj równolegle sprzętu ani nie edytuj ładowanych źródeł. Planb303763c.
Jawny --repeat-of partia6 + powód; --load-order pm-first to test hipotezy init,
nie automatyczny PHYreset: te same zatwierdzone SRAM, PM przed Kasli, dzielniki
bez zmian. Nowe pasywne CLK2 coherent windows pokazują rzeczywiste prywatne
TXUSRCLK2/RXUSRCLK2 względem Ethernet62.5MHz; oczekiwane60.11805MHz.
Osobny SFP0 UART/IPbus challenge przed PM12discovery. Dopiero po poprawnych
clock/identity/transport/HDMI guards: ADC1dense257, TDC i fazaCFD1–4 oraz
normal20 integrator1 przez wspólne production_integrator/balance20.
Integratorowy COMPLETE oznacza charakterystykę, nie tolerancje produkcyjne PASS.
Nadal LHC40.0787MHz, bez nowych CPLD/MCU/NVM/PLLdivider lub komend PHYreset.
136testów acceptancePASS; źródła i wszystkie wcześniejsze błędy zachowane.

## 26 listopada 2026 — pakiet SMU i wcześniejszy boundary zweryfikowane offline

Częściowy pakiet po CFD1–4/SMU: `/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/releases/20261126-lhc-cfd01-04-smu-v2`.
Dossier oraz report-inputs/measurements.json,coverage.csv,series.csv:89pól,
10PASS+2PASS_FUNCTIONAL+1COMPLETE+1ERROR(boundary20listopada)+75NOT_RUN.
ADC1 nadal17punktów/faza0/before-str; monitory32wejścia×3 i DAC3636próbek.
Wszystkie8 monitor/DAC JSON odtworzone identycznie offline; osobny bundled
boundary.py poprawnie odtwarza wcześniejsze raw etapy, zachowując integratedERROR.
Archiwum 64247314B, SHA256 `af9b644062b28008bb727053dccc175639e4c149009d04a1001d83953dc9070c`, readbackPASS lokalnie iSMB.
Kopia: \192.168.2.18\codex-hil\ALICE\PM12-test-reports\PM12-K7-2A17A1B40221242B\lhc-cfd01-04-smu-20261126-v2.
Dostęp do serwera potwierdzono najpierw odczytem trusted poprzedniego archiwum.
V1 pakietu zachowane; V2 jawnie dołącza wcześniejszy same-UID boundaryERROR.

Partia6 timing pozostaje AKTYWNA według następnego wpisu/indeksu. Nie traktuj
częściowego pakietu SMU jako końcowego raportu tej partii ani całej płyty.

## 26 listopada 2026 — timing: błąd narzędzia zachowany, jawna powtórka aktywna

Partia5 ERROR przed pobudzeniem: discovery3/3PASS, ale Vivado cs_server nie
zainicjował się w endpoint-binding przed JTAG challenge. Raw log w sesji
`20261126T161311Z-6470bcee/identity/endpoint-binding`; cały stan końcowy przywrócony
PASS, bez TDC/fazy. Nie interpretuj tego jako defekt DUT lub PASS. Źródło błędu
odróżnia teraz exited tool od timeoutu; jedyna automatyczna powtórka to rozpoznany
błąd cs_server przed before.txt, w osobnym attemptXX i świeżym kontenerze.
Challenge, błędna tożsamość, rzeczywisty timeout i pomiar nigdy nie są ponawiane.

AKTYWNA partia6 — jawna powtórka partii5 z uzasadnieniem i hash poprzedniej:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T162124Z-ethernet-batch-ffb0f1fe/result.json`.
Trzyma canonical leases; bez równoległego JTAG/UART/IPbus/resetów. Plan4a55fd0e.
Nadal LHC40.0787MHz, matched LPM, potwierdzone SFP0 LAN i sloty6/7; bez MCU/CPLD/
PLLdivider/NVM. Nie edytuj załadowanych źródeł podczas TDC. Indeks podaje wszystkie
poprzednie próby. Pełne eksporty będą zachowywać ERROR boundary z20listopada
(oba raw etapy połączeń i controls PASS, ale integrated restoration ERROR),
a nie oznaczać go NOT_RUN. Dotychczasowa macierz partiiSMU:10PASS+2PASS_FUNCTIONAL+
1COMPLETE; po włączeniu wcześniejszego boundary:1ERROR+75NOT_RUN.

## 26 listopada 2026 — SMU zakończone, partia timing aktywna

Partia4 COMPLETE: transport24/24PASS, monitory CFD1–4 PASS, DAC B/C/D CFD1–4
PASS (3636próbek +12odczytów referencji). SMU OFF/HIZ/local0A, muxy inhibit,
oryginalne SRAM/Si/PCA/mux i końcowe DNA/PGOOD/CSR przywrócone/zweryfikowane.
Całe8 JSON normalizacji odtworzono byte-identycznie z kopii raw i dołączonych
narzędzi offline. Pokrycie89:10PASS,2PASS_FUNCTIONAL,1COMPLETE,76NOT_RUN.
Starsze startupERROR/ch11STRFAIL pozostają zachowane. Nie używaj EEPROM1803 jako UID.

Właściciel potwierdził RJ45 CFD1–4 do DIO slot7, LVDS-HDMI do slot6 i SFP0 doLAN.
AKTYWNA partia5 (nie uruchamiaj równolegle sprzętu; trzyma canonical leases):
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T160914Z-ethernet-batch-909a58be/result.json`.
Plan `setup/20261126T160258Z-ethernet-plan-c6dbf86b`, nowa konfiguracja timing-lpm.
Endpoint Kasli192.168.2.241 musi przejść dwukierunkowy challenge UART/IPbus;
PM12 pozostaje przez translator192.168.2.240. HDMI held, mapowanie portów odkrywane.
LHC40.0787MHz, sampler24×ref961.8888MHz (ABI960MHz, jawna konwersja bez zapisuPLL).
Wspólne timing_fixture/fixture_batch/phase_scan, surowe UDP/bufory, dokładny rollback.
Źródła testowane130acceptance+14phase; nie edytuj źródeł załadowanych przez aktywny
TDC runner, bo końcowa kontrola hash je odrzuci. Indeks: evidence-board2-ethernet-20261126/index.json.

## 26 listopada 2026 — ADC1 PASS, partia CFD1–4/SMU aktywna

Trzecia partia LHC zakończona COMPLETE: discovery3/3PASS, transport24/24PASS,
koherencja24/24PASS; ADC1 A/B17punktów w fazie0/before-str,34bufory i139264raw
words zweryfikowane wspólnym dekoderem; DC i linie PASS według jawnego wspólnego
kryterium funkcjonalnego (nie kalibrowana INL/DNL). Stan końcowy przywrócony PASS.
Pakiet: `releases/20261126-lhc-adc01-preliminary-v1` pod root UID…242B wNVMe.
Dossier/measurements.json/coverage.csv/series.csv:89pól,2PASS+2PASS_FUNCTIONAL+
1COMPLETE+84NOT_RUN. Archiwum/readback PASS; kopia SMB teraz na192.168.2.18
(neighbor MACd0:37:45:44:7a:dc i odczyt trusted starego archiwum SHA potwierdzone).
Nie używaj starego192.168.2.6 bez ponownego potwierdzenia tożsamości.

Właściciel potwierdził wspólny monitor czterech CFD na SMU ForceHI/LO bez Sense.
SMU MY63320299 ma TERAZ192.168.2.5/MAC80:09:02:1e:82:d6, świeży SCPI IDN PASS.
Stare192.168.2.19 odpowiada jakoRFSP9T; guard odrzucił identyfikację przed zapisami.
Nowa konfiguracja: `configurations/20261126-cfd01-04-usb01-smu005-force-lpm.json`.

AKTYWNA partia4 pod canonical board/Kasli/ICE/SMU leases:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T152642Z-ethernet-batch-dc39c24b/result.json`.
Zakres: monitory8wejść×3 oraz DAC B/C/D101kodów×3 naCFD1–4; SMU0A/localForce,
wyjścieOFF/HIZ i wszystkie muxy inhibit na końcu. NadalLHC40.0787MHz/Kasli3×LHC/
matchedLPM; bez PLLdivider/MCU/CPLD/NVM. Bez równoległego sprzętu/resetów.
Aktualny indeks: [evidence-board2-ethernet-20261126/index.json](evidence-board2-ethernet-20261126/index.json).
Starszy startupERROR i ch11STRFAIL są zachowane; powtórka ich nie usuwa.

## 26 listopada 2026 — LHC Ethernet: partia1 zamknięta, partia3 aktywna

Właściciel jawnie zatwierdził tymczasowy bypass CKIN1 Kasli + parę SRAM LPM,
podtrzymując referencję LHC40.0787MHz i rolę Kasli jako translatora. Nie pytaj
ponownie o ten sam zatwierdzony setup. Bez zmian dzielników/PLL PM12/MCU/CPLD/NVM.
UID nadal `PM12-K7-2A17A1B40221242B`. Indeks danych i ograniczeń:
[evidence-board2-ethernet-20261126/index.json](evidence-board2-ethernet-20261126/index.json).

Partia1: transport24/24PASS, MCU/SPI PASS,1633/1633UDP bez timeout/retry; STR/word
coherency23/24PASS, ch11bank0FAIL. Stan końcowy przywrócony i zweryfikowany.
Dossier częściowy + measurements.json/coverage.csv/series.csv:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/releases/20261126-ethernet-transport-v2`.
Pełna macierz89:2PASS_FUNCTIONAL,1COMPLETE,86NOT_RUN; ch11 jawnie w open_items.
Archiwum/readback PASS; SMB192.168.2.6:445 odrzuciło połączenie, brak potwierdzonej kopii.
Partia2 ERROR:3timeouty przed pobudzeniem; zegar zgodny z LHC w kontroli licznikowej,
przywrócenie/finalaudit PASS. Próby i błędy zachowane, nie reinterpretuj ich jako PASS.

AKTYWNA partia3 z pasywną telemetrią rozruchu i osobnym blokiem discovery:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T150138Z-ethernet-batch-42b1e26f/result.json`.
Trzyma canonical leases; NIE uruchamiaj równolegle JTAG/UART/IPbus/ADC ani resetów.
Po zdrowym transporcie planuje wstępny17-punktowy ADC1 przy potwierdzonych CFD1–4,
USB1 (DAC0/1 ADC,2/3 integrator). Każdy błąd ma zatrzymać pobudzenie i zachować raw.
Szczegóły i wejścia wspólne: [ETHERNET_BATCH.md](ETHERNET_BATCH.md).

## 26 listopada 2026 — następna partia Ethernet: preflight zapisany, oczekiwanie na zgodę dotyczącą Kasli

Świeży read-only preflight po zapisie CPLD potwierdza DNA drugiej płyty,
PGOOD/konsolę i USB Kasli00001; odczyty CSR odpowiadają stanowi oryginalnych
obrazów. Jedno natywne żądanie identyfikacji IPbus przez Ethernet zakończyło
się timeoutem (1wysłany datagram,0odpowiedzi,bez retries); ramka i błąd zachowane.
Dane: `PM12-K7-2A17A1B40221242B/setup/20261126T143030Z-ethernet-preflight-4a7b2526`
w `/srv/codex-hil-nvme/pm12-board-sessions`. Integralność offline PASS.

Wspólne `ethernet_batch.py` i `ipbus_trace.py` przygotowują UID-bound plan,
ponownie sprawdzają aktualne źródła/obrazy, zachowują pełne ramki UDP i bufory,
oraz korzystają z istniejącego `transport_check.py`. Gotowy plan:
`PM12-K7-2A17A1B40221242B/setup/20261126T143320Z-ethernet-plan-10935734`.
Nie wykonano jeszcze ładowania SRAM ani bypassu. Właściciel otrzymał pytanie
asynchroniczne o tymczasowy Si5324 CKIN1 bypass w Kasli + SFP1/SFP2 + parę LPM
na czas testu, z przywróceniem. Odpowiedź jeszcze nie nadeszła. Nie zakładaj zgody
z upływu czasu. Zakaz automatycznej zmiany zegarów pozostaje w mocy; PLL PM12,
dzielniki, MCU/CPLD/NVM nie są objęte tą operacją. Fizyczny ADC po zapisie CPLD
nadal NOT_RUN. Procedura i pokrycie: [ETHERNET_BATCH.md](ETHERNET_BATCH.md).

## 26 listopada 2026 — CPLD drugiej płyty zaprogramowane i zweryfikowane

UID `PM12-K7-2A17A1B40221242B`; właściciel jawnie zatwierdził zapis normal20
ADC/mux do wszystkich 12 CPLD. JEDEC SHA256
`bbcae0c51ae947ee73ea7c2ab94821edae838a865bea243278ffaa04f8e58726`.
Wspólny `cpld_program.py`: COMPLETE, firmware verification PASS; vendor verify
oraz niezależne dwukrotne odczyty NVM i SRAM zgodne z JEDEC we wszystkich12,
po55341bitów/układ, zero różnic. DNA przed/po zgodne, PGOOD i konsola poprawne,
tryb funkcjonalny przywrócony. Bez zmian MCU/FPGA/PLL. Leases zwolnione.
Surowe dane, konfiguracje, źródła i odtwarzalna weryfikacja offline:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/setup/20261126T141145Z-cpld-program-f51c920b`
Procedura i macierz pokrycia: [CPLD_PROGRAMMING.md](CPLD_PROGRAMMING.md).

Obsada potwierdzona przez właściciela: CFD1–4, oba analogoweUSB na kanale1.
Fizyczny ADC po zapisie NIE był jeszcze testowany; wcześniejsze0x3fff pozostaje
zachowanym ERROR, a analog/timing/integrator NOT_RUN. Dopiero świeża sesja pod
zgodną parą LPM PM12/Kasli może zweryfikować transport. Ta operacja nie ładowała
pary LPM ani nie zmieniała ustawień zegarów. Zastępuje wcześniejsze stwierdzenie,
że wsad CPLD jest niezweryfikowany lub oczekuje zgody; starsze wpisy są historią.

# Przekazanie wątku pomiarowego PM12 — 19 listopada 2026

## Cel i podział odpowiedzialności

Nowy wątek prowadzi pomiary fizyczne kolejnych płyt i zapisuje kompletną,
identyfikowalną dokumentację maszynową. Osobny wątek raportowy pracuje offline:
korzysta z tych samych dekoderów, analiz i eksportera, generuje rysunki oraz LaTeX/PDF.
Raportowanie nie może wymagać ponownego podłączenia mierzonej płyty.

Repo: `/home/codex-hil/fit-testing-publish`, remote `publish`:
https://github.com/codex-hil/FIT_testing_sw , branch `pm12-integrator-scan-20261113`.
Najpierw przeczytaj `PRODUCTION_WORKFLOW.md`, potem ten dokument.
`REPORTING_HANDOFF.md` opisuje zamknięty pakiet pierwszej płyty, nie konfigurację
nowego DUT. Stosuj bieżące AGENTS.md i rezerwacje sprzętu.

## Aktualizacja26listopada2026 — wymagany profil LPM

Właściciel potwierdził przyczynę problemu transportu: wymagany jest profil
**LPM odbiornika GTX PM12**. Uwzględnij to przy przygotowaniu kolejnych płyt
oraz przywracaniu FPGA po boundary scan. Nie traktuj samego PLL LOCKED,
częstotliwości odniesienia ani pojedynczej odpowiedzi IPbus jako potwierdzenia
właściwego profilu odbiornika.

Historyczny obraz ff2f746c / SHA256
`28fb5747bafe575455bff8bf91484c8ebb5303ea18d3e0a0925fdb0c4283d0b2`
ma w zachowanym wygenerowanym RTL `RXLPMEN=0`:
`/srv/codex-hil-nvme/pm12-rx-clock-counter-20261115/source-v2/pm12_ipbus_adc.v`.
Nie przywracaj go jako zatwierdzonego obrazu LPM. Starsze polecenia i szablony
wskazujące ten hash opisują historyczne próby, nie nową bazę po poprawce.
Przed kolejnym zapisem należy otrzymać z wątku rozwiązującego problem konkretny
artefakt LPM, jego SHA256, wersję źródeł i dowód ustawień RX, następnie utworzyć
nową konfigurację/sesję. Nie zmieniaj zamkniętych wyników poprzednich prób.

Informacja o usunięciu przyczyny pochodzi od właściciela. W tym wątku26listopada
nie wykonywano dostępu do sprzętu, zapisu PLL ani przeprogramowania FPGA i nie
wykonano jeszcze niezależnego testu transportu po poprawce. Programowanie PLL
pozostaje uzgodnione z poprzednim wątkiem; nie utożsamiaj profilu RX LPM z samą
zmianą częstotliwości PLL.

## Aktualizacja20listopada2026 — start od drugiej płyty

### Konsola20listopada2026,15:31UTC — świeży odczyt

Na prośbę użytkownika sprawdzono konsolę wspólnym `station_probe.py`, dodając
jawne @PING do stałego zestawu. @PING→PONG, @FPGATEST→PASS32RESTORED, zasilanie
OK, PLL LOCKED, temperatura36.3C. DNA przed/po=2A17A1B40221242B. RS nadal
raportuje FPGA not ready; zachowano ten tekst. Surowy zapis:
`setup/20261120T153103Z-station-probe-ae1c8abd/` pod katalogiem tego UID.

Następnie `begin` przeszedł pełne powiązanie JTAG–Ethernet–UART i utworzył READY:
`20261120T153212Z-6c731db7`. Była to poprawna pojedyncza kontrola tożsamości,
nie kwalifikacja stabilności. Uruchomiony potem board_check ponownie zakończył
się timeoutem w preflight, przed pomiarami MCU/ADC/HDMI. Zachowano ERROR jako
`measurements/board-final-471a0b8a`. Integralność sesji PASS; UART/SPI odpowiada,
IPbus pozostaje niestabilny. Nie wykonano pobudzeń analogowych ani programowania.
Indeks: `evidence-board2-boundary-20261120/console-check-153103.json`.
Zamknięty pakiet boundary-v1 pozostaje bez zmian; ten zapis jest późniejszą partią.


### Kontynuacja20listopada2026 — identyfikacja i boundary drugiej płyty

Aktualny DUT ma DNA **2A17A1B40221242B**, UID **PM12-K7-2A17A1B40221242B**.
Operator poprawił podłączenie do właściwego z dwóch złączy JTAG. Kabel
210249A73E43 następnie odczytał12×XC2C128+XC7K160T. EEPROM1803 pozostaje
celowo powielony; nie stosować go jako UID. Operator zadeklarował CFD1–4 i oba
analogowe USB na kanale1. Mapy timingowej nie odkrywano, SMU niepotwierdzony.

Dwa pomiary znanej diagnostyki c9fbd027 dały168/168 połączeń w obu ścieżkach,
ale błąd freeze. Stary HDL taktował komendy USER2 sygnałem TCK z USER1.
Symulacja z nieruchomym TCK USER1 odtworzyła błąd starego HDL i potwierdziła
poprawkę z osobnym TCK/RESET/CAPTURE USER2 oraz blokadą starego UPDATE.
Nowy obraz zbudowano na Dellu, zachowując starsze źródła i artefakty. SHA256:
`091501ff3cb1b33a2a38f1d970f0edbdc3e6915101920973add51737f33bc62d`.
Trzecia akwizycja przeszła oba338-wektorowe tory168/168, wszystkie3cykle
run/freeze/resume/reset i reset TAP. To **PASS natywnego testu**.

Cały identity-bound wrapper pozostaje **ERROR**: przywrócono SRAM ff2f746c
z poprawną sygnaturą JTAG, ale kontrola końcowa IPbus miała timeout. Jeden
jawny reset PHY PM na Kasli nie zmienił profilu zegarów/DIO/HDMI. Późniejszy
probe odebrał komplet rejestrów ff2f746c, lecz kolejne `begin` znowu miało timeout.
Sporadyczne odpowiedzi192.168.2.240 **nie zostały powiązane z DNA nowego DUT**;
nie uznawać ich za PASS Ethernetu. Sprawdź, że tylko jeden DUT jest w torze
statycznego IP, faktyczny SFP i odniesienie. Nie zmieniaj automatycznie PLL.
Testy ADC/integratorów/timingu zatrzymano przed pobudzeniem, bo sesja nie ma READY.
MCU/CPLD/Flash nie programowano ponownie, konfiguracji zegarów nie zmieniano.

Wspólny `boundary.py` jest poprawiony: zaczyna od fizycznego DNA bez wymogu
IPbus, używa niezmienionych wektorów `test_board.py`, zachowuje surowe logi,
sprawdza tożsamość przed przywracaniem i korzysta z aktualnego loadera SRAM.
`test_board.controls` odtwarza kryteria freeze/resume/reset z surowych raportów.
`station_config.py`, `build_diagnostic.py`, `station_probe.py`,
`jtag_transport_probe.py`, `link_recovery.py`, `boundary_release.py`,
`package_release.py` i `publish_release.py` są wspólnymi narzędziami w repo.
Szablon wskazuje nową sprawdzoną diagnostykę i aktualny obraz przywracania.
Procedura pozostaje w PRODUCTION_WORKFLOW.md.

Indeks: `evidence-board2-boundary-20261120/index.json`. Dane i pakiet:
`/srv/codex-hil-nvme/pm12-board-sessions/PM12-K7-2A17A1B40221242B/`.
Release `releases/20261120-boundary-v1/` zawiera dossier i eksport89pól:
**1ERROR,88NOT_RUN**, REVIEW. Native PASS jest zachowany jako podwynik;
nie przenosić go na wynik całej procedury. Manifest/archiwum mają SHA256,
odczyt offline sprawdzony. SMB:
`\\192.168.2.6\codex-hil\ALICE\PM12-test-reports\PM12-K7-2A17A1B40221242B\board2-boundary-20261120-v1`.
Kopia SMB zweryfikowana odczytem; poprzedniej płyty/pakietu nie nadpisano.

W danych próby zegara zachowano błędne pole pochodne zakładające125MHz sys.
Wspólna analiza `station_probe.analyze_record` jawnie je unieważnia i liczy
niekalibrowane obserwacje tylko z surowych liczników/czasu hosta. Poprawna
normalizacja jest w `boundary-evidence/related-analyses/`; nie importuj starego pola.

### Stan wejściowy sprzed powyższych pomiarów (zachowany historycznie)

Użytkownik przenosi dalszy bring-up do nowego wątku. W tym wątku nie wykonano
boundary scan nowej płyty; wykonano wyłącznie preflight odczytu DNA/łańcucha.
Ostatni wynik: kabel Digilent210249A73E43 jest widoczny, ale zgłasza **No devices
detected**. Sprawdź rzeczywiste podłączenie JTAG nowej płyty i właściwy kabel pod
rezerwacją; nie próbuj programować innych widocznych Digilentów na chybił trafił.
Łańcuch oczekiwany przez test:12×XC2C128(ID16d8a093)+Kintex7(ID0364c093).
DNA nowej płyty nadal PENDING; nie wolno przypisać jej starego UID.

MCU nowej płyty miał pusty FLASH/boot i fabryczne fusebity. Zainstalowano
ostatnią aplikację diagnostyczną z `FIT_PM_FW_uPC/development/build/development.bin`,
pełny obraz źródłowy SHA256
`f49643c80c6189afebdaa3f7301f4ecebacb55645e60456f66831106d38b9464`.
Zapisano tylko application128KiB, niezależny odczyt zgodny. Boot pozostaje pusty.
Na wyraźne polecenie użytkownika skopiowano EEPROM pierwszej płyty:
**S/N1803 jest teraz celowo powielony i nie identyfikuje DUT**.
MCU production-signature SHA256 nowego egzemplarza:
`f1b955294628e001d491e6117e1ae48886342fed01f4536b8dd731f2b083c11c`.
Fuse0/1/2/4/5=FF/00/FE/F3/E8, niezależnie odczytane; JTAG MCU wyłączony.
Stary AVRDUDE błędnie potwierdzał standardowy zapis fuse4, zostawiającFE;
sprawdzony alias i logi są w `../mcu/evidence-board2-20261120/`.
Nie powtarzaj programowania w ciemno; jest już zakończone.

Użytkownik zalutował zworki magistrali czujników. I2C LINES07, OWNER00,
wszystkie trzy INA3221 odpowiadają CONFIG7127, muxy po odczycie00/00.
Trzy kolejne próby dały te same napięcia: LDO1.000/1.200/1.808V,
P3V8=3.904V,P3V3=3.328V,P1V8=1.784V,P1V0=1.008V,P5V5=5.496V.
Temperatura31.25C, PGOOD stabilny, konsola i PLL działają. Nie jest to jeszcze
kwalifikacja napięć pod obciążeniem FPGA. Obsada symulatorów/USB na tej nowej
płycie nie została zadeklarowana; nie przenoś deklaracji z pierwszej płyty.

Dowody w repo:
- `../mcu/evidence-board2-20261120/`: programowanie i odczyty kontrolne;
- `../mcu/evidence-board2-sensors-20261120/`: surowe odczyty, CSV, źródło akwizycji;
- `evidence-board2-jtag-preflight-20261120/`: nieudany odczyt JTAG, bez EXTEST
  i bez jakiegokolwiek programowania FPGA/CPLD.

Pełne lokalne materiały: `/srv/codex-hil-nvme/pm12-board2-mcu-20261120/`.
`pm12-campaigns/active.json` wskazuje nową płytę jako niepowiązaną (UID null).
Dane pierwszej płyty pozostają zamknięte. Wszystkie zadania sprzętowe tego wątku
zakończone, rezerwacje zwolnione; nie pozostawiono procesu pomiarowego.

### Izolacja kierunku: Kasli TX→PM RX

Najnowszy test read-only wskazuje kierunek Kasli TX→PM RX:20żądań bez retransmisji,
7poprawnych odpowiedzi, licznik błędów MAC RX w PM+102. Błędy występują też w ciszy.
PM nadał8ramek i wszystkie8widać jako poprawnie przekazane do LAN przez Kasli;
brak nowych dropów FIFO. To nie jest rozstrzygnięcie, czy winny jest nadajnik,
kabel, odbiornik lub logika RX; MAC error nie jest licznikiem BER/wyłącznieCRC.
PCS link flag spadł mimo wysokich gotowości PLL/MMCM w snapshotach.
Dowody: `evidence-board2-rx-tx-20261120/analysis.json`. Wspólny skrypt
`link_direction.py --station CFG --root ROOT --requests 20` ma także kontrole
ruchu tła. Nie włącza PRBS, nie resetuje PHY ani nie zmienia wyjść/konfiguracji.

### Najnowszy wynik: znany wsad FPGA i niestabilny IPbus

Potwierdzono fizyczne DNA drugiej płyty: **2A17A1B40221242B**.
Na żądanie właściciela ponownie wgrano znany ff2f746c do SRAM, hash zgodny,
LOAD_PASS oraz identyfikacja IPbus poprawne. Komunikacja pozostała niestabilna.
Kasli management50/50/no timeouts; prywatny PHY zresetowano raz bez zmiany zegarów
lub wyjść HDMI. Po tym natywny1s timeout dał14pełnych iteracji odczytu/2nieudane,
35zdarzeń timeout; nie jest to współczynnik utraty pakietów. Dokładny guard
JTAG/Ethernet nie przeszedł (72vs76STROBE), nie został poluzowany. Testów ADC
nie wykonano. ff2 pozostaje w SRAM, PLL PRIMARY/LOCKED, ADT C3, PGOOD poprawne.
Dowody: `evidence-board2-ipbus-reload-20261120/summary.json`; oryginalne rekordy
w katalogu UID/setup. Starsze wpisy „DNA pending” nie są aktualnym wynikiem JTAG.
Najpierw wyjaśnij niestabilność transportu, nie przepisuj tych prób jako PASS.

### Uzupełnienie: pełna mapa PLL po ponownym starcie

20listopada wykonano3pełne odczyty R0..R8 przy użyciu tymczasowego rozszerzenia.
Mapa R0..R7 zgadza się z firmware po przejściu AUTO (R5=40040FF5), VCO obliczone
2003.935MHz, U0/U2=40.0787MHz,U1/U3=200.3935MHz dla wejścia40.0787MHz.
To częstotliwości wyliczone, nie zmierzone niezależnie. Obraz pomocniczy odrzucono
z powodu zerowych odczytów ADT7311; przywrócono dokładnie poprzednią aplikację.
Kontrola oryginału:40odczytów R8 PRIMARY/LOCKED, ADT C3 przed/po, INA poprawne.
@PLL ALL nie pozostało w działającym wsadzie; patch jest eksperymentalny.
PDI reset ponowił oryginalną inicjalizację PLL; nie zachowano stanu sprzed resetu.
Dowody i ograniczenia: `../mcu/evidence-board2-pll-registers-20261120/README.md`.
Przyczyna zgłoszonej niestabilności pozostaje otwarta; kodów filtra zgodnych z
firmware nie traktować jako pomiaru jitteru lub sprawdzenia elementów analogowych.

### Następny test: istniejący skrypt boundary scan

Wspólny skrypt to `diagnostics/pm12/test_board.py`, wersjonowany w tym repo,
a nie jednorazowy plik z katalogu artifacts. Sprawdza168połączeń data/STR,
338wektorów walking-one/walking-zero, niezależny odczyt komórek boundary FPGA,
porównanie z `pinmap.json` i sterowanie reset/freeze/resume diagnostyki.
Zapisuje surowe logi, `report.json`, `connections.csv`, hashe schematu/bitstreamu.
CPLD EXTEST jest chwilowy; nie ma zapisu firmware CPLD ani konfiguracji FLASH.
To nie jest test wszystkich netów płyty ani całego toru analogowego.

Po odzyskaniu łańcucha najpierw odczytaj DNA i przypisz nowy UID. Sprawdź zgodność
obsady i schematu z mapą oraz hash obrazu testowego. Znany obraz diagnostyczny:
`/home/codex-hil/fit-bringup/gateware/pm12_link_diag/build/pm12_link_diag.bit`,
SHA256 `c9fbd02768ce12750dc68b8bb24c34403027a65f9e002661e29bb3d2e2df7a1a`.
Programowanie FPGA SRAM jest częścią tego testu; stary obraz SRAM zostanie utracony.
Natywny `test_board.py` przywraca TAP/CPLD do trybu funkcjonalnego, ale **pozostawia
w FPGA diagnostykę**, nie przywraca IPbus. Ustal jawnie obraz końcowy, sprawdź jego
hash i przywróć go kontrolowanym loaderem; sprawdź stan końcowy także po błędzie.

Nie uruchamiaj bez poprawek `acceptance/boundary.py`: jego przywracanie wymaga
starego c7c42d28 i wywołuje wyłączony `station.integrated`; szablon ma też historyczną
ścieżkę restore. Nowy wątek ma opakować istniejący `test_board.py` w sprawdzanie
DNA/rezerwacje/konfigurację oraz bezpieczne, jawne zakończenie zgodne z aktualnym
wsadem, zachowując jeden skrypt testowy dla następnych płyt i reporterów.
Wyniku nie wpisuj jako PASS, dopóki pełne wektory i kontrola zakończenia nie przejdą.

## Stan odziedziczony — sprawdź przed użyciem

Ostatnio potwierdzona płyta: **PM12-K7-3A17A1B402212223**, EEPROM MCU1803.
Ostatnia deklaracja: symulatory3–6, oba USB na6. Slot7 porty RJ45
0/1/2/3→PM6/5/4/3; odpowiadające pary rejestratora8/9,10/11,12/13,14/15.
Nie traktuj tego jako aktualnego podłączenia bez sprawdzenia. Właściciel może już
przepiąć płytę lub symulatory. Numery kanałów PM w dokumentacji są1..12.

Ostatni wsad FPGA `ff2f746c` zawiera IPbus, bufory ADC/TDC i diagnostykę łącza.
Obraz SRAM i SHA256 są podane w `PRODUCTION_WORKFLOW.md` oraz w zamkniętym pakiecie.
CPLD/MCU wymagają zgodnego wsadu testowego — nowa płyta nie musi go mieć.
Testy nie programują ich automatycznie. Rejestracja DNA działa przed uruchomieniem
IPbus, ale samo rozpoczęcie sesji wymaga sprawnego stanowiska i oczekiwanego obrazu.

PM12 komunikuje się przez Kasli jako translator niestandardowej szybkości łącza:
ostatnio SFP1 Kasli↔PM12, SFP0 Ethernet; nie przełączaj zegarów na podstawie
założenia, że jest to zwykłe bezpośrednie1000BASE-X PM↔switch.
Wspólne odniesienie LHC:40.0787MHz do PM, jego trzykrotność do Kasli.
Nie zmieniaj CDCE/PLL/Silabs ani globalnie nie zwalniaj wyjść Kasli.
Slot6 HDMI/SPI ma pozostać sterowany; obsługa timingowa dotyczy slot7.

## Katalogi i tożsamość

Duże dane zapisuj na zamontowanym NVMe:

```
/srv/codex-hil-nvme/pm12-board-registry.json
/srv/codex-hil-nvme/pm12-board-sessions/BOARD_UID/UTC-unikalna-sesja/
  station.json               # niezmienny snapshot faktycznego podłączenia
  session.json               # identyfikacja i lista pomiarów
  identity/                  # surowe potwierdzenia tożsamości
  measurements/UNIKALNY_POMIAR/
    measurement.json         # przebieg wykonania, nie automatyczne PASS
    files.sha256.json
    native/                  # surowe bufory i wyniki adaptera, jeśli dotyczy
```

Nazwy wewnątrz pomiaru zależą od adaptera; np. batch timing ma `tdc/`,
`discovery/` i `phase-chNN/`. Nie zmieniaj struktury po zamknięciu pomiaru.
Każde przepięcie USB lub zmiana obsady wymaga nowej konfiguracji i nowej sesji,
również na tej samej płycie. Nie edytuj `station.json` istniejącej sesji.

UID pochodzi z DNA FPGA. S/N MCU, adres IP, numer kabla i `active.json` są tylko
pomocnicze. Sesja sprawdza DNA/MCU/PGOOD/obraz oraz wiąże JTAG z Ethernetem
wyzwaniem licznikowym i UART z tym samym FPGA przez test scratch+restore.
Nie omijaj niezgodności i nie dopisuj nowego UID do starego wyniku.

## Początek pracy

Polecenia wykonuj z katalogu repo; placeholdery zastąp rzeczywistymi ścieżkami
z odpowiedzi narzędzi. Nie wklejaj wszystkich komend jako niepilnowanego batcha.

```sh
cd /home/codex-hil/fit-testing-publish
PY=/home/codex-hil/kasli-diot-bringup/.venv/bin/python
A=diagnostics/pm12/acceptance
ROOT=/srv/codex-hil-nvme/pm12-board-sessions
$PY $A/board_session.py enroll \
  --station $A/profiles/optiplex-session.example.json --root "$ROOT" \
  --registry /srv/codex-hil-nvme/pm12-board-registry.json
```

Szablon jest nieprzypisany do płyty. Enrollment czyści odziedziczone deklaracje
połączeń. Uzupełnij zwrócony plik konfiguracji: rzeczywiste `fitted_channels`,
`stimulated_channel`, mapowanie par DAC oraz flagi wejścia ADC/integratora.
Zapisz deklarację operatora i zdjęcia, jeśli dostępne; nie wymyślaj numerów testerów.
Dla SMU wymagane są jawne host/serial, `shared_monitors_connected=true`,
`smu_sense="local-force-0A"`. Force HI/LO oznacza pomiar lokalny2-wire;
Sense HI/LO wymaga osobno zweryfikowanej konfiguracji. Nie zgaduj podłączenia.

Gdy potrzebne jest przygotowanie FPGA/CPLD/MCU, wydziel etap setupu i zachowaj
wersje, hashe, identyfikację oraz odczyt po programowaniu. Dostępny loader SRAM
jest opisany w workflow; nie oznacza to gotowego automatycznego provisioningu
nowej płyty. Ciężkie buildy tylko na Dellu, JTAG/UART lokalnie pod rezerwacjami.

```sh
$PY $A/board_session.py begin --station ENROLLED_CONFIG --root "$ROOT"
```

Zwróconą ścieżkę zapisz jako SESSION. Musi mieć status READY.

## Kolejność i wejścia do procedur

| Etap | Wspólne narzędzie | Warunek / istotne ograniczenie |
|---|---|---|
| Identyfikacja i zgodność endpointów | `board_session.py enroll`, `begin` | Każda nowa płyta; DNA jest UID |
| JTAG / boundary scan | istniejące `boundary.py`, `suite.py`, źródła testów połączeń | Osobna procedura ingerująca w piny; nie uruchamiaj przez kopiowanie starej kampanii; sprawdź zgodność netlisty, obsady, wsadów i stan przywrócenia |
| MCU, I2C, transport ADC, HDMI, zegary | `board_check.py --session SESSION --repeats 12` | Sprawne IPbus, konsola i zgodny obraz; powtórz na końcu |
| Monitory napięć symulatorów | `fixture_batch.py --session SESSION --kind monitors` | Cztery zadeklarowane symulatory, wspólne wyjście do SMU; tylko jeden mux aktywny |
| Wewnętrzne DAC B/C/D | `fixture_batch.py --session SESSION --kind dacs` | SMU0A/Force i sprawdzony ID; DAC-A bada osobno faza |
| TDC i faza | `fixture_batch.py --session SESSION --kind timing --phase-intervals 100 --settle 1` | Discovery rzeczywistej mapy RJ45, quiet/count/crosstalk, potem skany fazy |
| Sama faza | `fixture_batch.py --session SESSION --kind phase --phase-intervals 100 --settle 1` | Ponowne discovery; zachować niezawodny1s settling |
| ADC A/B, charakterystyka i linie | `board_session.py measure --session SESSION --kind adc --channel N --phase-code CODE --sample-window WINDOW --points 257` | USB DAC0/1→ADC, DAC2/3 zaparkowane; rzeczywista trasa w konfiguracji |
| Integrator A/B | `board_session.py measure --session SESSION --kind integrator --channel N --phase-code CODE --sample-window WINDOW --pairs P:N P:N ...` | USB DAC2/3→integrator; jawne pary napięć, baza1.024/2.048V |
| Weryfikacja zapisów | `board_session.py verify --session SESSION` | Offline, integralność nie jest akceptacją montażu |

Uruchamiaj skrypty acceptance przez `$PY $A/NAZWA.py ...`.
Na pojedynczym podłączeniu USB najpierw ADC, potem integrator; monitory i timing
można wykonać dla całej czwórki bez przepinania analogowego USB. Po deklaracji
przepięcia zakładaj nową sesję i wykonuj kolejny kanał. Obsada typowo1–4,5–8,9–12,
ale przyjmuj rzeczywiste kanały podane przez operatora, nie domyślną kolejność.

### ADC i integratory — zachować znaczenie pomiaru

Nie przekraczać3.3V na wejściach, mimo możliwości DAC do5V. Nie uruchamiaj obu
tras analogowych naraz, jeśli nie wynika to z konkretnej zweryfikowanej procedury.
Faza i okno próbkowania są parametrami metody, nie kosmetyką wykresu.
`before-str`/0 to punkt startowy; na pierwszej płycie ADC2 wymagał `str-rise`/32768.
Przed pełnym skanem sprawdź stabilne dane w odpowiednim oknie. Niestabilność bitów,
STR, tagów, generacji czy nasycenie zachowaj jako błąd, nie uśredniaj jej do PASS.

Dla integratora stałe pobudzenie podczas resetu daje niezerowe poziomy; nie
utożsamiaj wszystkich próbek z jednym idealnym zerem. A/B mają różne biasy.
Wyznacz bracket, następnie zagęść krok pojedynczej gałęzi do100µV wokół równowagi;
zamroź model i wykonaj niezależne powroty oraz kontrole±5mV. Nie szukaj równowagi
krokiem wielokrotnie większym niż jej zakres. Parametry i faktyczne napięcia zapisz.
`analyze_reset_reference.py` w `cfd_simulator/` korzysta z coarse/fine/validation,
sprawdza wspólny UID i fazę; wymagania jego modelu trzeba spełnić danymi, a nie
zmieniać progi po obejrzeniu wyniku. To diagnostyczna metoda funkcjonalna, nie
kalibrowany pomiar prądu zerowego ani automatycznie metoda dla każdego przypadku.

Normalna praca integratorów20MHz, ADC80MHz. Testy nie przeprogramowują CPLD;
wsad2MHz i wymuszony reset są osobnymi eksperymentami diagnostycznymi.

## Jeden kontrakt danych dla pomiarów i raportu

Istnieją już wspólne narzędzia akwizycji, walidacji i `dossier.py`.
**Nie istnieje jeszcze kompletny jeden runner od przygotowania nowej płyty,
przez wszystkie analizy, po automatyczny dobór89receipts.** Nie przedstawiaj go
jako gotowego. W pierwszym pakiecie część receipts była normalizowana podczas
konsolidacji. Ich jawny przykład jest w
`evidence-production-data-20261119/selection.json`; dotyczy wyłącznie starego UID.

Jeżeli potrzebna jest dalsza normalizacja, dodaj ją do repo jako wspólne,
offline narzędzie z testami na rzeczywistych formatach adapterów. Nie twórz
jednorazowego konwertera poza repo ani osobnej interpretacji liczb w LaTeX-u.
Raport musi importować te same analizy i nie może liczyć innego wyniku akceptacji.

Docelowe receipt wybranego przypadku zachowuje:

- `board_uid`, `channel` (null dla board), `status`, nazwę i wersję metody;
- czas, konfigurację/clock epoch, bank, fazę DAC i okno dekodera;
- wyniki z jednostkami i kryteria, surowe pliki, ich hashe, wersje źródeł;
- `source_files` jako względne ścieżki do istniejących danych, ewentualne
  `original_summary`; żadnych samotnych wyników JSON bez surowych źródeł;
- `curves` z `name`, `bank`, `x_unit`, `y_unit`, jednakowej długości `x`/`y`,
  jeśli mają wejść do wspólnego `series.csv`.

`COMPLETE` oznacza wykonanie akwizycji. PASS wymaga analizy i jawnych kryteriów;
PASS_FUNCTIONAL oznacza oddzielnie opisaną metodę funkcjonalną. ERROR/INCOMPLETE
pozostają w sesji. Powtórka tworzy nowy zapis z powodem; selekcja wskazuje konkretny
wynik, bez nadpisywania poprzedniego. Nie przyjmuj „najnowszego pliku” jako selekcji.

Dla pełnego zakresu pierwszej płyty macierz ma89pól: board jtag/mcu/i2c/hdmi/ethernet
oraz7×12: cfd-monitor/cfd-dacs/gate-phase/tdc/adc-dc/adc-lines/integrator.
To wzorzec pokrycia, nie automatyczne przeniesienie PASS na następną płytę.
Testy prądów/sensorów zawierają się w checks board, a nie w pomiarach CFD DAC.
Nie deklaruj testu wszystkich relay/netów, ochrony PG, absolutnego jitteru,
kalibracji lub BER, jeśli faktyczna procedura tego nie mierzy.

## Zamknięcie partii i przekazanie reporterowi

Po każdej czwórce opublikuj krótką macierz wykonane/brak/błąd, sesje i faktyczne
podłączenie. Eksport częściowy ma jawnie niepełny zakres i listę braków; nie
zmniejszaj po cichu wymaganej macierzy pełnej płyty, żeby dostać kompletność.

Po całej płycie przygotuj `EXPLICIT_SELECTION.json`: UID, zakres, required_cases,
selections, metadata omissions i scope exclusions. Każda selection wskazuje
`case`, `test`, `channel`, `status`, `method`, `basis`, `measured_utc`, katalog
`source` i względny `receipt`. Wybór musi być odtwarzalny, również dla powtórek.

```sh
python3 $A/board_session.py verify --session SESSION
python3 $A/dossier.py build --selection EXPLICIT_SELECTION.json --out NEW_DOSSIER
python3 $A/dossier.py verify --root NEW_DOSSIER
python3 $A/dossier.py export --root NEW_DOSSIER --out NEW_REPORT_INPUTS
```

Raporter dostaje dossier z blobs/release.json i eksport:
`measurements.json`, `coverage.csv`, `series.csv`; również konfiguracje, identyfikację,
stan końcowy, wersję repo, opis setupu, zdjęcia/numery albo jawne braki metadanych.
Archiwum musi mieć SHA256 i manifest, kopia SMB być sprawdzona odczytem po zapisie.
Nazwa zawiera nowy UID i wersję release; nie nadpisuj pakietu pierwszej płyty.
Do Git trafiają skrypty, procedury i kompaktowy indeks; duże bufory na NVMe/SMB.

Kryterium zakończenia wątku: żaden wybrany wynik nie wymaga pamięci rozmowy,
żaden pomiar nie miesza UID, wszystkie źródła istnieją i są zahashowane,
braki/błędy są jawne, raport daje się zbudować offline z przekazanego pakietu.
