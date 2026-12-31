# Work Log

Chronological record of merged PRs and closed issues, maintained by the Guide
triage role. Newest first.

## Entries

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)

### 2026-12-31

- **PR #316**: layout: adopt the margin-91 sized-netlist route (deck 28 -> 0 markers, klt erc 124 -> 48 gates)
- **PR #315**: test(layout): verify the sized read mux netlist before it can be adopted
- **PR #314**: docs(layout): grade margin 91/93 sized routes (router and PDK antenna deck clean)
- **PR #313**: docs(layout): grade the larger-receiver route (deck 28 → 2 markers) and launch margins 91/93
- **PR #311**: docs(layout): grade the paired SRAM read mux route and launch the larger-receiver trial

### 2026-12-30

- **PR #310**: test(layout): verify a larger SRAM read mux against the Metal2 antenna limit
- **PR #309**: Trial adjacent-bank SRAM read muxes to shorten antenna-sensitive nets
- **PR #302**: Rebase early-stage route input paths before writing the request
- **PR #307**: Load the GF180 library once for antenna controls
- **PR #306**: refactor: collect antenna trial candidate nets directly
- **PR #301**: Remove unused netsim import and STATES constant from multcarry tools
- **PR #305**: refactor(layout): avoid rebuilding the antenna evidence allowlist
- **PR #303**: Publish the files recorded in the antenna grading manifest
- **PR #304**: test: share one STUB-ARGS pattern in the runner tests
- **PR #300**: layout: adopt the margin-92 antenna route (deck 44 → 28 markers) (#221)
- **PR #299**: docs(layout): publish margin-92 LVS and supply ERC evidence
- **PR #297**: layout: adopt the margin-88 antenna route (deck 72 → 44 markers) (#221)
- **PR #296**: layout: read the antenna deck report directly when naming nets
- **PR #294**: layout: grade margin-93 and margin-95 antenna routes; baseline unchanged (#221)
- **Issue #284** (closed): Rebase early-stage route input paths before writing the request
- **Issue #289** (closed): Load the pinned cell library once when building antenna controls
- **Issue #285** (closed): Collect candidate net sets directly in the antenna trial comparison
- **Issue #280** (closed): Remove an unused netsim import and the unread STATES constant from the multiplier-carry study tools
- **Issue #292** (closed): Avoid rebuilding the antenna evidence allowlist for every layout check
- **Issue #295** (closed): Publish the files recorded in the antenna grading manifest
- **Issue #298** (closed): Use one STUB-ARGS pattern in the runner tests and drop SeamFirmware.runs
- **Issue #244** (closed): Read the antenna deck report directly when naming nets
- **PR #291**: layout: record the margin-95 antenna route timeout (#221)
- **PR #287**: layout: adopt the margin-90 antenna route (deck 121 → 72 markers) (#221)
- **PR #286**: layout: collect the margin-90 antenna route shard (#283)
- **Issue #283** (closed): Run and collect the committed margin-90 antenna route on a batch-capable worker

### 2026-12-29

- **PR #282**: fix(layout): trace antenna violations to routed nets
- **PR #281**: layout: record the antenna margin 90/95/99 trial submissions (#221)
- **PR #279**: layout: time the adopted routed SoC with extracted RC and SRAM views at 40 and 80 ns (#277)
- **PR #278**: chore(loom): resync installed Loom to v0.20.203
- **PR #276**: layout: adopt the margin-85 antenna route (479 to 121 deck markers; T1 item 11 goes unmet)
- **PR #274**: layout: recover the antenna repair margin trial shards from the fleet (#273)
- **Issue #277** (closed): Time the adopted routed SoC at five corners with the SRAM views, at 25 and 12.5 MHz
- **Issue #273** (closed): Recover the fleet shards for the antenna repair margin trials
- **PR #271**: Check whether the prefix adder survives synthesis as portable RTL
- **PR #269**: Measure what a shorter multiplier carry gains on the prefix adder (#267)
- **PR #272**: chore(loom): resync installed Loom to v0.20.200
- **PR #270**: chore(loom): resync installed Loom to v0.20.199
- **Issue #268** (closed): Write the prefix adder as portable RTL and check that its gain survives synthesis
- **Issue #267** (closed): Measure how much a shorter multiplier carry gains on top of the prefix adder

### 2026-12-28

- **PR #266**: Measure how much a shorter ALU adder improves slow-corner timing
- **PR #264**: Add a preliminary five-corner STA run with SRAM macro paths (#263)
- **PR #265**: Run boot, GPIO and timer firmware through the SRAM macro seam and check memory contents
- **PR #260**: chore(loom): resync installed Loom to v0.20.196
- **Issue #261** (closed): Measure how much a shorter ALU adder improves slow-corner timing
- **Issue #263** (closed): Add a preliminary five-corner timing run that includes the SRAM macro paths
- **Issue #262** (closed): Run boot, GPIO and timer firmware through the SRAM macro seam and check memory contents

### 2026-12-27

- **PR #258**: chore(loom): resync installed Loom to v0.20.192

### 2026-12-26

- **PR #257**: Scan the OpenROAD antenna log line by line instead of loading it whole
- **PR #256**: Widen the retry budget of both fetch-import.sh downloads past a CDN 503
- **PR #253**: Write both netlist comparison snapshots in one Yosys run per input
- **PR #252**: Fold setup violators into their totals without an intermediate list
- **PR #249**: Put the tap-gap cell exclusion in the route request and remove --lvs-repair
- **PR #248**: Hash the routed GDS once per layout check (#247)
- **PR #246**: chore(loom): resync installed Loom to v0.20.187
- **PR #245**: Route and grade the SoC at the gf180-sram pin past the pin antenna data (#221)
- **PR #242**: refactor: delete two never-read definitions
- **PR #241**: Drop the unused baseline STA read from the timing runs table
- **PR #243**: Drop the discarded per-stage projection from the OpenSTA parser
- **PR #240**: Route with eight antenna repair passes; regrade antenna, LVS and ERC on the new stream
- **Issue #255** (closed): Scan OpenROAD antenna log sections without loading the whole log
- **Issue #254** (closed): CI flake: smoke step 'Fetch and convert the CVE2 core' fails on a raw.githubusercontent 503 (retry budget too short)
- **Issue #251** (closed): Write both netlist comparison snapshots in one Yosys run per input
- **Issue #250** (closed): Aggregate OpenSTA setup violations directly from report rows
- **Issue #222** (closed): Put the LVS-repair cell exclusion in the place-and-route request and remove the --lvs-repair mode
- **Issue #247** (closed): Hash the routed GDS once per layout check
- **Issue #238** (closed): Delete two never-read definitions: time_of() in parse_sta.py and FAULT in check_gate_negative.py
- **Issue #236** (closed): Remove the unused baseline STA read from the timing runs table
- **Issue #237** (closed): Drop discarded per-stage dictionaries from the OpenSTA parser
- **Issue #230** (closed): Share synthesis input preparation between regen.sh and synth_variant.sh, which reuses stale generated files
- **PR #235**: refactor(synth): share the synthesis input preparation between regen.sh and synth_variant.sh
- **PR #234**: Antenna grading of the committed route: both checks recorded, the deck's nets named as open defects (#221)
- **PR #233**: chore(loom): resync installed Loom to v0.20.186
- **Issue #218** (closed): Move the SRAM macro pin past the sense-latch fix and route the current netlist
- **PR #232**: Move the SRAM macro pin past the sense-latch fix and route the current netlist

### 2026-12-25

- **Issue #229** (closed): docs: README and setup-env header are stale now that gate-boot CI installs the PDK
- **PR #231**: docs: README and setup-env header are stale now that gate-boot CI installs the PDK
- **PR #226**: chore(loom): resync installed Loom to v0.20.184
- **Issue #219** (closed): Run the gate-level boot test in a scheduled CI job with the pinned PDK cell models
- **PR #227**: ci(verification): run the gate-level boot run on a schedule and on pull requests that change the netlist
- **Issue #220** (closed): Find why the SoC logic misses 25 MHz at the slow corners and recommend the next change
- **PR #228**: layout: find why the logic misses 25 MHz at the slow corner, and name the next change (#220)
- **Issue #209** (closed): Trim docs/ROADMAP.md to direction: remove the hand-kept status sections that keep going stale
- **PR #224**: docs: trim ROADMAP.md to direction, drop hand-kept status sections

### 2026-12-24

- **PR #216**: Move the klt pin to 0.10.10, regenerate the netlist and mark the route stale
- **PR #213**: Bump Repo Skills 0.29.20 -> 0.29.29
- **PR #214**: chore(loom): resync installed Loom to v0.20.176
- **Issue #215** (closed): Move the klt pin to a current release and retry full-chip DRC on the committed layout

### 2026-12-23

- **PR #212**: feat: grade power delivery from a supply ERC of the route
- **Issue #26** (closed): T1 item 11 (power delivery): klt erc supply spec for the shared 3.3 V rail and PDN evidence
- **PR #210**: feat(layout): commit the repaired route and its passing LVS report
- **Issue #25** (closed): T1 item 4 (LVS clean): klt lvs of the routed SoC vs the gate-level netlist

### 2026-12-22

- **PR #205**: test(verification): run the boot firmware on the gf180 netlist
- **PR #207**: chore(loom): resync installed Loom to v0.20.165
- **Issue #203** (closed): Run the boot firmware on the synthesized gf180 netlist (zero-delay gate-level simulation)
- **PR #202**: chore(loom): resync installed Loom to v0.20.164

### 2026-12-17

- **PR #199**: Bump Repo Skills 0.26.1 -> 0.29.20

### 2026-12-16

- **PR #198**: chore(loom): resync installed Loom to v0.20.144
- **PR #194**: chore(loom): resync installed Loom to v0.20.136

### 2026-12-14

- **PR #196**: refactor: read the open_pdks revision from a shared pin file
- **Issue #195** (closed): Move the open_pdks revision into a shared pin file

### 2026-12-13

- **PR #193**: chore(loom): resync installed Loom to v0.20.125

### 2026-12-11

- **PR #192**: fix(layout): exclude overlapping repair buffers in the LVS reroute
- **PR #191**: fix: package route submissions from one committed snapshot
- **PR #188**: feat(layout): record LVS of the routed SoC against its as-built Verilog (mismatch)
- **PR #187**: feat(layout): routed SoC GDS from the klt flow on the batch fleet; T1 item 2 met
- **PR #184**: feat(verification): add the riscv-arch-test (ACT4) suite and attest T1 item 9
- **Issue #190** (closed): Package route submissions from one committed snapshot
- **Issue #23** (closed): T1 item 2 (layout): klt place-and-route of the SoC with 8 gf180-sram macros and a power grid
- **Issue #22** (closed): T1 item 9 (testbenches shipped): architectural and firmware suites from the origin, inventory and --attest 9

### 2026-12-10

- **PR #186**: refactor(ci): share simulator and CVE2 setup via YAML anchors
- **PR #183**: refactor(layout): fetch SRAM views through scripts/fetch-import.sh
- **PR #181**: feat(verification): run the origin's cocotb suites on the gf180 RTL
- **PR #179**: feat(rtl): re-pin origin RTL to e0a4e18 with UART, GPIO and timer
- **PR #177**: feat(layout): klt place-and-route flow with 8 macros and a PDN; routing unfinished
- **Issue #185** (closed): Share the verification jobs’ simulator and CVE2 setup
- **Issue #182** (closed): Reuse the shared verified fetcher for layout SRAM views
- **Issue #178** (closed): Re-pin origin RTL to e0a4e18, regenerate netlist, and re-attest T1 items 1 and 10
- **Issue #171** (closed): synth/regen.sh: remove the unused array-LEF fetch left after #34
- **PR #175**: docs(roadmap): move the status anchor and refresh Now and the dispatchable list
- **PR #173**: docs(roadmap): record the reproducibility gate passing on klt 0.10.0
- **PR #172**: feat(signoff): attest T1 item 1 design sources and netlist
- **PR #169**: fix(synth): make the netlist gate reproduce on the pinned klt release
- **PR #168**: feat(synth): icgtp_2 stand-in for cve2_clock_gate at synthesis
- **Issue #174** (closed): docs(roadmap): the status anchor and dispatchable list in ROADMAP.md are stale
- **Issue #170** (closed): docs(roadmap): ROADMAP.md still says the synth gate is red and klt is pinned at 0.8.0
- **Issue #20** (closed): T1 item 1 (design sources): decide rows 8/8a, stamp the origin integration RTL, and synthesize the SoC to a gf180mcu gate-level netlist
- **Issue #35** (closed): T1 item 1 (d/4): design-source inventory and klt signoff --attest 1
- **Issue #34** (closed): T1 item 1 (c/4): gf180 soc_sram wrapper and klt synthesize to a gate-level netlist
- **Issue #43** (closed): Decide how the core's clock-gate latch reaches the gf180 library

### 2026-12-08

- **PR #167**: chore(loom): resync installed Loom to v0.20.112

### 2026-12-07

- **PR #165**: chore(loom): resync installed Loom to v0.20.108
- **PR #159**: fix: attest item 10 via a toolchain-free scripts/check.sh harness group
- **PR #162**: refactor(synth): derive regen.sh's run directory from the request's run_id
- **PR #164**: chore(loom): resync installed Loom to v0.20.103
- **PR #163**: refactor(synth): take regen.sh's SRAM pin from reuse.lock.json
- **PR #156**: chore(loom): resync installed Loom to v0.20.101
- **Issue #158** (closed): Item-10 inventory re-lists the gate's commands by hand and has drifted: point it at a toolchain-free scripts/check.sh group
- **Issue #161** (closed): Follow the klt run directory when regenerating the SoC netlist
- **Issue #160** (closed): Read the SRAM synthesis revision from reuse.lock.json

### 2026-12-05

- **PR #151**: chore(loom): resync installed Loom to v0.20.92

### 2026-12-04

- **PR #149**: chore(loom): resync installed Loom to v0.20.87
- **PR #144**: chore(loom): resync installed Loom to v0.20.84

### 2026-12-03

- **PR #143**: refactor: compare klt's netlist in place in regen.sh --check
- **Issue #141** (closed): Compare the generated netlist directly in synth/regen.sh --check
- **PR #139**: chore(loom): resync installed Loom to v0.20.78
- **PR #137**: refactor: inline the constant lint summary suffix and collapse the two-stage verilator args
- **Issue #136** (closed): Inline unconditional notes and two-stage args in lint_rtl.sh: leftover scaffolding from removed skip guards

### 2026-12-02

- **PR #129**: chore: drop dangling worktree:return script from package.json
- **Issue #127** (closed): Remove dangling worktree:return script from package.json: target script was retired

### 2026-11-30

- **PR #119**: chore(loom): resync installed Loom to v0.20.59

### 2026-11-19

- **PR #115**: test(synth): cover klt error JSON written only to stderr
- **PR #113**: test(synth): cover regen.sh klt failure branches with a stub-klt harness
- **Issue #114** (closed): test(synth): regen.sh's klt error-JSON-on-stderr placement is uncovered
- **Issue #111** (closed): No automated test exercises synth/regen.sh's klt failure branches
- **PR #110**: feat(synth): name the reproducibility-gate break when klt rejects the interim macro declaration
- **Issue #54** (closed): synth/regen.sh --check cannot run on any installable klt: the interim macro declaration is rejected at request validation

### 2026-11-18

- **PR #108**: ci: add merge_group trigger to signoff and verification workflows
- **Issue #107** (closed): Merge queue: add the merge_group trigger to the required-check workflow(s)
- **PR #105**: ci: single-source the verification gate in scripts/check.sh
- **Issue #103** (closed): Single-source the verification gate: verification.yml calls scripts/check.sh

### 2026-11-17

- **PR #100**: chore(loom): resync installed Loom to v0.19.1306

### 2026-11-16

- **PR #96**: chore(loom): resync installed Loom to v0.19.1302

### 2026-11-15

- **PR #94**: fix: add lint-rtl-tests entry to item-10 inventory and correct its mirror claim
- **PR #91**: test: verify check_stamped.py detects stamped-file drift
- **PR #84**: test: assert lint_rtl.sh fails on an empty RTL tree
- **Issue #93** (closed): item-10 inventory does not mirror verification.yml: test_lint_rtl.py has no check entry
- **Issue #88** (closed): No committed test for check_stamped.py's drift detection
- **Issue #79** (closed): No committed regression test for lint_rtl.sh's empty-tree failure
- **PR #90**: docs: supersede the stale LINT_REQUIRE_CORE spec claim; name PIN_SV2V in setup-env.sh header
- **PR #86**: docs: refresh ROADMAP anchor, empty Now, and stale tracker enumerations
- **PR #76**: ci: lint soc_top.sv on every run — fetch the CVE2 core in CI and drop the LINT_REQUIRE_CORE skip
- **Issue #87** (closed): Two statements go stale when #76 lands: the spec record's LINT_REQUIRE_CORE line and setup-env.sh's "CI parses PIN_COCOTB" header
- **Issue #77** (closed): Refresh docs/ROADMAP.md: four merges landed after its deac81b anchor, one inverting Now item 2
- **Issue #65** (closed): RTL lint never checks rtl/common/soc_top.sv: nothing sets LINT_REQUIRE_CORE and its skip is the only arm CI takes
- **PR #85**: docs: warn readers that WORK_PLAN priority sections ignore hold labels
- **PR #82**: docs: record the dropped origin RISC-V GCC pin and narrow the pins source-of-truth claim
- **PR #75**: docs: append Superseded note to rtl-stamping-decision Divergence section
- **Issue #80** (closed): WORK_PLAN's priority sections present loom:blocked / loom:operator issues as the work to take first
- **Issue #70** (closed): scripts/setup-env.sh declares no PIN_RISCV_GCC, but stamped firmware/boot/build.sh delegates its toolchain pin to it
- **Issue #55** (closed): Append a superseded-by note to spec/rtl-stamping-decision.md's Divergence section
- **PR #81**: docs: correct regen.sh line citations in klt-0.9.1 probe record
- **PR #73**: fix: fail RTL lint on an empty RTL tree instead of reporting ok
- **PR #69**: docs: state stamped RTL and interim netlist in the README status
- **PR #57**: docs: roadmap as of 2026-11-13
- **Issue #68** (closed): Correct three citations in synth/probes/klt-0.9.1.md: two wrong regen.sh line ranges, an addition #54 already records, and an unscoped "sv2v never invoked"
- **Issue #61** (closed): Make the RTL lint fail on an empty RTL tree instead of reporting ok: the no-op guard predates the RTL
- **Issue #58** (closed): Bring the README status in line with the tree and the signoff record

### 2026-11-14

- **PR #74**: Remove dead analog sim/ and flow/ ignore rules from .gitignore
- **PR #72**: synth: generate boot ROM constants into the untracked build tree
- **PR #67**: docs(synth): record klt 0.9.1 rejecting the interim macro declaration
- **PR #66**: docs: index the two stamping records and list verification's contents
- **PR #64**: feat: check sv2v's version in setup-env.sh --check
- **PR #56**: refactor(synth): inline the single-call run() helper in regen.sh
- **PR #52**: chore: lint soc_fabric/soc_top unconditionally, drop LINT_REQUIRE_SRAM
- **Issue #71** (closed): Drop the analog sim/ and flow/ ignore rules from .gitignore: neither tree has ever existed in this digital repo
- **Issue #63** (closed): Stop tracking the generated synth/boot_rom_const.v: regen.sh rewrites it before every run, including --check
- **Issue #62** (closed): Check PIN_SV2V in setup-env.sh --check, or stop claiming all pins match
- **Issue #60** (closed): Probe: record what klt 0.9.1 does with the interim synthesis request
- **Issue #59** (closed): Complete the spec index and retire the "empty" verification README text
- **Issue #53** (closed): Inline the single-call run() helper in synth/regen.sh: leftover scaffolding from the removed second probe
- **Issue #51** (closed): Remove the pre-part-c LINT_REQUIRE_SRAM skip from lint_rtl.sh: the guard is now unreachable

### 2026-11-12

- **PR #49**: Bump Repo Skills 0.25.10 -> 0.26.1

### 2026-11-07

- **PR #48**: Bump Repo Skills 0.25.1 -> 0.25.10

### 2026-11-01

- **PR #47**: Bump Repo Skills 0.24.7 -> 0.25.1

