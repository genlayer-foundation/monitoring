# GenLayer Monitoring — Grafana

**Core rule:** always save all changes done in Grafana back to the corresponding
JSON file in this repo (unwrapped dashboard model, pretty-printed). Use the
Grafana MCP server to manage Grafana resources; fall back to the Grafana API for
anything the MCP doesn't support.

## Networks — one profile each (since 2026-11-25)

Every per-network fact the boards hard-code lives in **`scripts/networks.py`**: one
profile per network (`label`, `portal_key`, `rpc`, `chain_explorer`, `explorer`,
`staking`, `fees_processor`, `genesis_block`, `appeal_window_s`, display `name`, uid
`slug`). `None` = not known yet; never guess one. The two generators read nothing else:

- `python3 scripts/build_network.py [network]` generates a network's copy of the network
  board from **`scripts/network.template.json`** — the complete, hand-maintained board
  with every panel's real query — by rewriting the literals it carries (frozen in
  `TEMPLATE` in the script) to the profile. **Edit panels in the template, never in
  `network.json` / `network_<slug>.json`**: all of those are generated. (A template is
  needed because no single network has every source: see the table.)
- `python3 scripts/build_validator_profile.py [network]` generates the per-validator board.

`networks.CURRENT` (**`bradbury-phase3` since 2026-11-25**, Ivan's call) owns the **unsuffixed** uids
`gl-testnet-network` (public) and `gl-validator-profile`. Every other network gets
`gl-testnet-network-<slug>` / `gl-validator-profile-<slug>` in files
`network_<slug>.json` / `validator_profile_<slug>.json`, team-only (no `public` tag).

| Network | Profile | Boards | State |
|---|---|---|---|
| Bradbury Phase 3 | `bradbury-phase3` (CURRENT) | `gl-testnet-network` (**public**), `gl-validator-profile` | every source present: chain, explorer `scan.bradbury.genlayer.com`, roster key `bradbury3`, telemetry label. `gl-testnet-network-phase3` / `gl-validator-profile-phase3` (files `*_phase3.json`) are the pre-move team copies: now duplicates, no longer regenerated, left in place |
| ~~Bradbury Phase 2~~ | removed 2026-11-26 | none (never live as a separate board; its repo-only files and its profile were deleted 2026-11-26, recoverable from git history) | halted, retired from the boards 2026-11-25; Ivan 2026-11-26: off the dashboards entirely. The template still carries Phase 2 literals as frozen placeholders (`TEMPLATE` in `build_network.py`): that is not a network board |
| Clarke | `clarke` | `gl-testnet-network-clarke` (**public**, token `8ce16ef9…`), `gl-validator-profile-clarke` (team-only), files `*_clarke.json` | live since 2026-11-26, alongside Phase 3: chain, roster key `clarke` (joined wallets only), label `clarke` (Foundation node reports); explorer `scan.clarke.genlayer.com` since 2026-12-11 |

**Terminology on the boards (2026-11-26, Ivan)**: nothing a viewer reads says
"graduated". The portal's Validator role is a **validator**; someone still on the waitlist
is a **pending validator**. Internal notes below that say "graduated" mean the same
Validator role.

**Bradbury Phase 3** is a fresh consensus deployment on the SAME chain (4221, same RPC
and chain explorer) — networks are told apart by contract address only. Staking
`0xcE16862EAf10B97A0619BeBb662991fb4a52e346`, FeesProcessor
`0x0c74AC5e70E07C5E10EC8c8fC6D852F36F944Ea4`, AddressManager deployed at block
**694191** (2026-11-24 17:03 UTC, found by `eth_getCode` bisection). Source:
`genlayerlabs/genlayer-networks` `bradbury-phase-3/`. What it lacks, verified 2026-11-25:

- (**Portal roster**: key `bradbury3` exists since 2026-11-25 ~15:45 UTC; until then
  the key answered 400 `Unknown network`. The row's `network` field is the Grafana label
  `bradbury-phase3`.)
- **Validators with no wallet on the network** (portal Validator role, formerly called
  "graduated"; roster `status: "missing"`, portal health "Not deployed") are not part of
  the set: they stay out of the Validators table and are listed in their own panel right
  below it, **"Validators not on this network yet"** (name, portal status, portal link, row count in the footer) — the
  outreach list of who has not rejoined.
- (It has an **explorer** since 2026-11-25 ~14:00 UTC: `scan.bradbury.genlayer.com`
  — the host that was Phase 2's — switched to Phase 3 after a morning of 500/503s.
  Same routes and shapes; all 11 `/validators` are the chain's selectable set.
  `appeal_window_s` = **1800** (the `decided` timeout; accepted → finalized measured
  1811 s on 11 txs via `/transactions/consensus-steps/{hash}`), not Phase 2's 60.)
- ⚠️ **Phase 2 therefore has NO explorer any more** (`explorer: None` in its profile).
  The repo's `network.json` / `validator_profile.json` are regenerated without explorer
  queries, but **they are not uploaded**: live `gl-testnet-network` (the public URL)
  and `gl-validator-profile` still run the 2026-11-22 version, whose explorer panels
  now show **Phase 3** data (epoch 2, 33 txs, 462K GEN, "GenLayer Labs 1-11") next to
  Phase 2's validator set, telemetry and roster — and its time to acceptance subtracts
  60 s instead of 1800 (reads ~29 min). Owner's call: upload the regenerated Phase 2
  files, or move `CURRENT` to Phase 3. Until then repo ≠ live for those two boards.
- **Node telemetry**: no node pushes `network="bradbury-phase3"` (metrics or logs). The
  label exists only on the Heartbeat monitors' series (`epoch_monitor_*`, `heartbeat_*`,
  `ban_monitor_*`, `balance_monitor_*`). None of the 11 Phase 3 validators reports under
  any label, so Reporting reads 0 and every table row reads `silent` — true, not a bug.

**Nodes are matched by address and staking contract, not by names (2026-12-25)**, the same rule as
the portal's Grafana sync (points repo, `backend/validators/grafana_service.py`: change both together).
Operators choose `job`, `network`, `instance` and `validator_name` freely, so none of them decides.
- **Metrics**: `genlayer_node_info{staking_address=~"(?i)<contract>"}`. Only `genlayer_node_info`
  carries the contract; every other metric is `and on (node)` joined to it.
- **Logs**: the JSON `node` field, or, for plain console text (`| json` cannot read it), an `instance`
  or `node` stream label that is a whole address. `validator-001`, `MyValidator`, `v4-l1` never count.
- The one exception is "Nodes online" → logs: a bare count cannot be joined to metrics, so it goes by
  network name (`label`, `label_aliases`, or none). A node with no name counts on every network board.
- The validator board selects by `$node` alone, and reads level and message out of text logs.

**The Validators table reads the active and quarantined sets from the portal roster (2026-12-25)**, not from
the RPC (targets `E` and `Q`, refIds kept: the transformations name fields after them). The public RPC answers
429/504 when a full board loads, and without those two frames the table listed only joined-but-inactive wallets
and doubled its columns, on every public load. The roster is the chain's own status at most ~5 min old
(checked 2026-12-25: same sets on Clarke and Phase 3). The Validator set stat still reads the chain.

**A missing source is generated as an empty inline Infinity query** (`source: inline`,
`data: "[]"`, `root_selector: "[]"`), never a guessed URL: the panel reads "No <source>
for <network> yet", gets an `[Incomplete: …]` description, and a note panel is added at
the top (`networks.stub_unavailable`). An unknown roster key would otherwise 400 and
error the panel. Links to a missing explorer are dropped.

**Validator names without a roster (2026-11-25)**: the table's `Name` merge gained the
explorer's `metadata.name` (`xname X`) as a fallback after the roster and metrics names,
so a network with an explorer but no roster shows names ("GenLayer Labs 1"), not
addresses. Order: portal name > metrics `validator_name` > explorer name > address.

**Stake pending activation (2026-11-25)**: a validator that joined but whose deposit is
not live yet is in `getValidatorsJoined` and NOT in `selectableValidators()`, so the
"current set only" table hid it (the Foundation's Phase 3 node, joined in epoch 2, was
the report). The table's explorer target `X` now emits `pend` (explorer
`status == "inactive"` with a non-empty `pending_deposits`) and `pending_gen`; rows pass
the final filter on `shown = live1 + pendflag` (was `live1`), and a yellow **Pending
activation** column shows the GEN waiting. Missing metrics/logs stay gated on `live1`,
so a pending validator is never counted as a problem: Telemetry reads its real state if
it reports, `-` if not. **Validator set** gained a yellow **Pending** count (second
target, explorer). Both need the explorer: a network without one (Phase 2) shows neither.
Exited `inactive` wallets with no pending deposit still appear nowhere.

**Red error badges on the four RPC panels at full-board load** (incentives, penalties
per epoch, penalties by validator, Validators): present on the public Phase 2 board
too, so not new. NOT the RPC rate limit as far as tested — 11 concurrent `eth_getLogs`
through Grafana and each panel's own queries all return 200 with no error, and each
panel is clean when rendered alone. Cause not found; read the badge tooltip in a browser.

**Penalty events need an address filter (2026-11-25).** Chain 4221 hosts several
deployments (Phase 2, Phase 3, Phantom Bradbury, Pre Phantom), so a topic-only
`eth_getLogs` mixes them: since Phase 3 genesis every `ValidatorBannedIdleness` /
`ValidatorSlash` came from Phantom Bradbury's staking and every
`ValidatorPenaltyRecorded` from the Phase 2 and Phantom FeesProcessors. Emitters:
**Staking** (`ValidatorSlash`, `ValidatorBannedIdleness`, `ValidatorJoin`) and
**FeesProcessor** (`ValidatorPenaltyRecorded` — the `0x040a…a775` this file used to call
"fee manager" is Phase 2's FeesProcessor). The generator writes
`address` + `fromBlock = genesis_block` into every `eth_getLogs`. ⚠️ The public Phase 2
board live in Grafana is still **topic-only**, so its penalty panels count Phantom
Bradbury's events too, and the wide range now times out (504) at times. The regenerated
`network.json` in the repo has the filter; it is not uploaded yet (see above).

**The public URL moved to Phase 3 on 2026-11-25**: `network.json` (Phase 3) went to uid
`gl-testnet-network` and `validator_profile.json` to `gl-validator-profile`, same uids,
so the public token `71f94ef4…` and every old link kept working. The upload goes panel
by panel, so the public board is incomplete for a few minutes while it runs.

**Moving the public URL to another network** in general: set `CURRENT` to it, run both generators
with no argument, upload `network.json` to uid `gl-testnet-network` (same uid, so the
public share and token `71f94ef4…` stay) and `validator_profile.json` to
`gl-validator-profile`; the old network comes out as `network_<slug>.json`. A source
the network lacks shows as "No <source> for <network> yet" on the public board too —
the generator says which when it writes the file.

**Adding a network**: fill its profile (the generators list what is missing), set
`boards: True`, run both generators for it **and for every other network with
`boards: True`** (their link bars gain the new board), upload every file they name to
folder `fkpd6m`, add a row above.

**Clarke (2026-11-26)** runs in parallel with Phase 3 on the same chain (4221): Staking
`0x711d111510Af2Bb35c3929b709677a1E9f8ffce2`, FeesProcessor
`0x7e226Fe81eF152b7eF249404a7877Be8f83FBdcF`, genesis block **713692** (AddressManager
`0xA79dA7c2…1d0E` first has code, 10:28 UTC), epoch 0 from 13:05 UTC (cannot end before
2026-12-10). Source: `genlayerlabs/genlayer-networks` `clarke/`. Its boards are
team-only; nothing about Phase 3 was re-pointed. What it lacks:

- **GenLayer explorer since 2026-12-11**: `https://scan.clarke.genlayer.com` (same app and
  routes as Bradbury's: `/tx/<hash>`, `/address/<addr>`, validators too). Until then
  (`explorer: None`) every explorer panel was an empty inline query. Setting `explorer` made
  the Clarke boards match Phase 3's explorer calls and links one for one (46 explorer refs on
  the network board, 59 on the profile, same as Phase 3). `appeal_window_s` = 1800: accepted →
  finalized measured 1811-1820s on 22 of 25 Clarke txs, 2026-12-11. The GenLayer node RPC is
  `https://rpc.clarke.genlayer.com` (`gen_*` works); no board reads it.
- **Roster**: key `clarke` lists joined wallets only (1 row 2026-11-26 ~16:00 UTC: the
  Foundation, `inactive`), with no `missing` rows and no Grafana label set in the portal.
  Profile flag `roster_no_missing_rows: True` makes "Validators not on this
  network yet" read "The portal does not list who is missing on Clarke yet" instead of
  "Every validator is on this network". **Drop the flag and regenerate once
  the portal adds `missing` rows for Clarke.**
- **Joined validators are listed (2026-11-26, profile `joined_label`)**: in epoch 0 nobody
  is selectable, so the current-set table would be empty although validators have
  registered (Ivan wants the public Clarke board to show who is registering). For a profile
  with `joined_label`, `build_network.show_joined` adds:
  - **Validator set** gains **Joined**: roster rows with a real wallet (status not `missing`).
  - **Validators** table: every such row passes the filter (`joinflag` from a roster field
    `joined`, added to target A's `columns`, since Infinity emits listed columns only), and a
    row the portal calls `inactive` reads Health "Joined, not selectable yet" (yellow).
    These rows sort **last** (2026-12-25): they are not in the set, and ~40 of them hid the active validators.
  - **Latest joins** (right of the not-joined panel): chain `ValidatorJoin` events since
    genesis (time, self stake, address) with the portal name.
  Joined comes from the **portal roster, not the chain**, on purpose: see the 429 note below.
  Epoch 0 ended 2026-12-10 13:05 UTC (`epoch()` went straight to 2; epochs are now >= 1 day),
  so since 2026-12-11 the label reads "Joined, not selectable yet" (was "Joined, waiting for
  epoch 0 to end"). Phase 3 has no `joined_label`: its board is unchanged.
- ⚠️ **The red badges are the public RPC rate-limiting (HTTP 429)**. With ~10 RPC targets
  firing together at board load, `rpc.testnet-chain.genlayer.com` answers 429 to several
  (reproduced 3/3 by querying every panel of the public Clarke board in parallel: incentives,
  penalties, Validators E/Q, Latest joins). This explains the "cause not found" badges above
  and they hit the Phase 3 public board too. A panel whose RPC target fails keeps its other
  data, but only if its transformations do not depend on that frame: in the Validators
  table, the joined rows are kept because the `universalone` include also lists the
  unsuffixed names (`rone`, `joined`), and field names lose their ` A` suffix when frames are
  missing. Real fix not done: fewer RPC calls (batch E into Q, fold panel 1's batch) or a
  cached RPC source.
- **Telemetry**: the Foundation's Clarke node reports `network="clarke"` since
  2026-11-26 afternoon (the first and, at ~16:00 UTC, only one).
- The validator profile opens on the Foundation's Clarke validator (`foundation_node`).
  With no validator picked, the Chain and Stake-now stats read "No data" instead of a jq
  error (their jq now guards an empty `${node_hex}` / null `eth_call` result).

**Links between networks**: every network board's link bar starts with "<Name> board" for
each other network whose profile has `boards: True` (`networks.board_links`); each
validator profile links to its own network board and to the other networks' profiles.
The public board carries the "Clarke board" link too, but it needs a login and public
dashboards do not render the link bar anyway.

**Links public viewers can follow**: a profile's `public_token` is the public share token
of its network board. Every network board gets a 2-row text panel at the top, "Also live:
[<Name> network board](https://genlayerfoundation.grafana.net/public-dashboards/<token>)",
for each OTHER network with a `public_token` (`networks.public_links_markdown`), and a
board whose own profile has a token keeps the `public` tag.

**Two public boards since 2026-11-26** (Ivan: Clarke public "because we can see who's
registering"; Phase 3's URL unchanged):
- Bradbury Phase 3: `gl-testnet-network` →
  `https://genlayerfoundation.grafana.net/public-dashboards/71f94ef49b8340cc8a6707aa00cd68d9`
- Clarke: `gl-testnet-network-clarke` →
  `https://genlayerfoundation.grafana.net/public-dashboards/8ce16ef9604c446d8f78714dae6def95`
  (time selection on, annotations off)

Each links to the other at the top. Every panel of both was queried anonymously through
`/api/public/dashboards/<token>/panels/<id>/query`: no errors. The Validators-table link
to the per-validator board needs a login on both (that board cannot be shared publicly).

**Uploading**: the Grafana MCP `update_dashboard` takes the JSON inline, which for these
100 kB boards means pasting it panel by panel (create with the first panels, then
`add $.panels/-`). ⚠️ Every patch-mode save strips EMPTY values (`"options": {}`,
`"targets": []`, nested panels of rows it did not touch) from content already on the
board; re-send the affected panels in the same call, then compare. Grafana normalises on save (schemaVersion, drops `value: null` and
empty `transformations`); compare after normalising. An Editor token + the README's
`curl` is one call instead. **2026-11-26: the MCP's own service-account token can
save** (`canSave: true`): `POST /api/dashboards/db` with `{"dashboard": <file minus
id/version>, "folderUid": "fkpd6m", "overwrite": true}` and the token from the local MCP
config uploads a whole board in one call (used for the Clarke boards and the Phase 3
re-upload). Re-uploading `gl-testnet-network` this way keeps its public share (token and
settings unchanged, checked before/after).

## Bradbury Phase 2 — on the public board 2026-10-20 → 2026-11-25 (history)

The testnet restarted on **Arbitrum Orbit (Conduit)**, replacing ZKsync. **Asimov
(`asimov-phase5`) and Bradbury Phase 1 (`bradbury-phase1`) are sunset**; the only
network on the Foundation dashboards is **Bradbury Phase 2**:

- RPC `https://rpc.testnet-chain.genlayer.com` (chainId 4221, same as before).
  The old `https://zksync-os-testnet-genlayer.zksync.dev` still answers (old chain,
  still producing blocks) — don't point anything at it.
- Staking proxy `0xD8fBa96C0dBB0257028dBc0107060b958e5c7113` (routed "diamond";
  raw `IGenLayerStaking` ABI, genlayer-consensus `deployments/bradbury-phase-2.json`).
- Grafana `network` label **`bradbury-phase2`** (no hyphen before the 2) — the
  documented value: `NETWORK_NAME=bradbury-phase2` in
  https://docs.genlayer.com/validators/monitoring, and the setup guide says the node
  names the network `bradbury-phase2` from its consensus address. Not yet observed:
  as of 2026-10-20 no Prometheus or Loki series carries it. When the first Phase 2
  node reports, confirm with `count by (network)(genlayer_node_info)`; if it differs,
  change it in every dashboard's `network` var / literal (`network.json`) and the generator's
  `NETWORKS`. (`bradbury-phase-2` with a hyphen was a wrong guess, fixed 2026-10-20.)
- Portal roster network key is **`bradbury2`** (not the Grafana label): every roster
  target calls `/api/v1/validators/wallets/grafana/?network=bradbury2` and filters
  server-side; the jq no longer does `select(.network=="$network")`. The `index`
  directory deep-links with a hardcoded `var-network=bradbury-phase2` because the
  roster's `network` field is the portal key, not the label.
- **ABI changes** that hit the dashboards: `activeValidators()` `0xd2d49c4b` is
  **retired (reverts)** → replaced by **`selectableValidators()` `0x2d2f135d`** (same
  `address[]` ABI, same jq decoder). It is strict consensus-duty eligibility: it
  **excludes quarantined** validators (the old set included them) and is **empty
  until the first epoch advance**. `getActiveValidatorsList` does not exist on the
  router either. Unchanged and verified on the new chain: `epoch()` `0x900cf0cf`,
  `getAllQuarantinedValidators(uint256,uint256)` `0x510a6f26` (still 3-word
  elements), `getIdentity()` `0x36afc6fa` on the wallet. `validatorView` (9 words now)
  is not used by any dashboard.
- **Owner vs wallet**: the factory's first two Phase 2 validators are wallets
  `0x140457fb2eab027161a6ccdb378544dce3ea3a1d` (owner `0x5463…d866`, 500 GEN) and
  `0xf00f26f5b1a30953af621c8abfd70d8106c3f0c4` (owner `0x3850…147c`, 0.01 GEN). The
  `node` join key is the **wallet**, never the owner.
- Alerts (`grafana-alerts/`) are label-agnostic — no `network` filter in any expr,
  `network` is only carried through `by()` and templates — so they need no change.
  Re-checked against live Grafana 2026-11-25 for Phase 3: still 9 rules, none names a
  network, so Phase 3 nodes are covered the moment they push telemetry and Phase 2
  nodes keep alerting until they stop pushing.

## Grafana instance & datasources

- **Instance**: https://genlayerfoundation.grafana.net
- **Datasource UIDs**:
  - Prometheus `grafanacloud-prom` (default)
  - Loki `grafanacloud-logs`
  - Infinity `grafanacloud-infinity`
  - Tempo `grafanacloud-traces`
  - Pyroscope `grafanacloud-profiles`
  - Alertmanager (Grafana-managed)
- MCP service-account token lives in **local Claude config, never commit it**.

## Folder ownership (who owns what — critical)

- **GenLayer Foundation** — uid `fkpd6m` = **OURS**; home for everything we build.
- **GenLayer Labs** uid `dfa1v9yck3ny8b` (Darien) and **Heartbeat** uid
  `heartbeat` (Darien) = **do NOT modify**; copy (never move) if we want to build
  on them. `validator-overview` (49-panel per-validator deep-dive) is Darien's
  reference.
- **5ElementsNodes / Asimov / Bradbury** folders (editor handle `d5en12eb`) =
  5Elements' own dashboards (WOS family, Chain Metrics, LLM). Ours per the user,
  but treat as reference.
- **Retired** (deleted from Grafana, JSON recoverable from git history):
  `asimov-wall-of-shame` (dead stub, 2026-07-01); `genlayer-fleet-overview`
  (deprecated `exported_network` label) and the `fede/*` scratch boards
  (`fedngdj`/`fe75g2b`/`feb9fvx`), all 2026-07-03. The empty `fede` folder
  (uid `af7w864ddjnr4f`) still exists in Grafana. `gl-wall-of-shame` /
  `gl-wos-public` were superseded 2026-07-30 by `gl-validator-status` /
  `gl-validator-status-public` (uid+file rename, same content).
  `gl-preclarke-status` (Pre-Clarke test board, public share
  `7147dc0e…` died with it) and `genlayer-foundation-overview-v4` (Validator
  Overview — names/Metrics/Logs/version table, all covered by Validator Status)
  deleted 2026-10-27 at Ivan's call; JSON and its design notes in git history.

## Our Foundation dashboards (uid → file in `dashboards/foundation/`)

- `gl-testnet-network` → `network.json` (GENERATED since 2026-11-25 from
  `scripts/network.template.json` — the notes below describe the template) — display
  title **"GenLayer Testnet | Network"**, built 2026-10-27 as the ONE general board that replaces
  `gl-testnets-index`, `gl-network-status`, `gl-validator-status` and
  `gl-validator-status-public` (all four deleted 2026-10-27; their JSON is in git
  history). Its Validators table IS the old Validator Status table pipeline, so the
  `gl-validator-status` notes below still describe how that table works. **Variable-free on purpose** (public dashboards don't interpolate
  vars): `bradbury-phase2`, staking `0xD8fB…7113` and roster key `bradbury2` are
  literals. **Scope = the CURRENT set only** (on-chain active + quarantined, 51 at
  launch): never-deployed graduates (`missing`), registered-but-out wallets
  (`inactive`) and spectator/full nodes appear NOWHERE — Ivan: "that's not part
  of the testnet". The table enforces it with a `filterByValue live1 >= 1` right
  before `organize` (look `organize` up by id, never by index — inserting the
  filter shifted it once and raw columns came back). Layout answers three
  questions, no pie charts (Ivan rejected donuts and big coloured tiles):
  **Row 1 = "is the network healthy?"** (Ivan, 2026-10-27): **Validator set**
  (Active / Quarantined, one batched RPC, ids 21-23) · **Consensus health**
  (Agreement = majority_agree share of rounds, Succeeded = FINISHED_WITH_RETURN
  share, average Time to acceptance — latest 500 txs) · **Node health**
  (Reporting, Synced %, Worst lag in blocks). **Row 2**: **Open issues** — the
  INVERSE of the old "How the set is run" (Ivan prefers problems-to-solve, like
  Validatrium): how many of the set are not reporting metrics / not shipping logs /
  behind target version / profile incomplete / not linked, from the portal's
  findings, all bars out of the set total (`configFromQuery` max), 0 green, ≥1
  yellow, ≥10 red · **Nodes online** graph · **Epoch** (number, % through, txs).
  Then GenLayer-native sections (2026-10-27, Ivan's picks from a Validatrium /
  5Elements comparison), all from the **GenLayer explorer indexer API
  `https://scan.bradbury.genlayer.com/api/v1`** (public, no auth; NOT the Conduit
  `scan.testnet-chain…` explorer, which has no API):
  - **Consensus — latest 500 transactions**: How rounds end (`enrichment_data.rounds[].result`:
    majority_agree / majority_disagree / idle / other), How validators vote
    (`rounds[].validators[].vote`: finished_with_return / finished_with_error /
    nondet_disagree / not_voted / timeout), Rotations & appeals (rotation = tx with
    >1 round; succeeded = last round majority_agree; appeals = sum of
    `successful_appeals_7d`; minority = mean `minority_pct_7d` over the set).
  - **Transactions**: Usage (`/analytics/general-kpis` + success rate =
    FINISHED_WITH_RETURN share), Transactions per hour (`/analytics/kpi-histories`
    `interval=H1`, `${__from:date:seconds}`/`${__to:date:seconds}` — NEVER a far-future
    `to`, it returns zero-filled buckets: 641k rows), **Time to acceptance** (dots),
    Transactions per epoch. **Acceptance has no timestamp anywhere in bulk** (not in
    the tx list, not in any event — only `/transactions/consensus-steps/{hash}` per
    tx), so it is DERIVED: `finalization − 60s`. On Bradbury Phase 2 the
    accepted→finalized gap measured 60–66s over 38 txs (2026-10-27) — the finality /
    appeal window is ~1 minute here, NOT 30 minutes — so it reads up to ~6s high.
    If the window changes, change `APPEAL_WINDOW_S`. Real fix = an
    `accepted_timestamp` on the explorer's tx list (ask Labs).
    **Appeal detection**: every tx carries `enrichment_data…appeal_bond: null`; an
    appeal = a NON-null `appeal_bond`. Matching the string "appeal" flags every tx.
  - **Stake** (`/validators`, `/analytics/general-kpis`): Total staked = the
    explorer's `total_gen_staked` (same source as the "Network stake over time"
    chart; the sum of the set's self+delegated reads ~0.9M higher — don't mix
    them), delegated %, delegators, Nakamoto coefficient (fewest validators > 1/3
    stake), top-5 share, stake in quarantine; stake-by-validator bars.
  - **Rewards & penalties** — from the chain's own events (genlayer-consensus
    contracts), `eth_getLogs` from genesis block 47930, topic-only filters:
    `ValidatorSlash` `0xa627246e…` (staking; validator, validatorSlashing,
    delegatorSlashing, epoch — all in data), `ValidatorBannedIdleness` `0x46cda53c…`
    (staking; validator, txId, bannedAt, bannedUntil → quarantine),
    `ValidatorPenaltyRecorded` `0xb53a9a42…` (fee manager `0x040a…a775`; txId, round,
    validator indexed — minority vote / timeout penalty; amounts ~1e-16 GEN on
    testnet, so COUNTED, never summed). Rewards = last finalized epoch's `inflation`
    (`/epochs`). Fee rewards (`ValidatorFeeDistributed`, 57k events; swept per epoch
    via `ValidatorFeesSwept`) total ~0.0002 GEN on testnet — not shown.
    ⚠️ **`SlashEnacted` is NOT a slash**: `Slash.enactSlash()` emits it on every
    validator prime (cursor advance), so every validator gets one per epoch. The
    first version of this board showed it as "230 slashes" — wrong.
  - Table gained explorer columns (target `X`): Stake, Transactions, Idle · 7d,
    Minority · 7d, Rotations · 7d, Appeals · 7d. Address column hidden; the
    Validator name link menu: (1) portal profile (empty `profile_url` for wallets
    with no portal account, so Grafana drops it); (2) the per-validator board
    `gl-validator-profile?var-node=<address>` (team login only: public links can't
    carry a variable, so that board cannot be shared publicly); (3) Chain Explorer
    (Conduit, `scan.testnet-chain`) and (4) Network Explorer (Labs,
    `scan.bradbury`, `/address/<addr>` renders the validator page).
  **Explorer gotchas**: `page_size` max is **100** (larger → 422) and Infinity's
  built-in pagination ALSO 422s — use explicit `&page=1..5` targets (`scan(...,
  pages=N)` in the builder) + a `merge` transform. **`merge` then `reduce` only works
  when every frame has the SAME fields** — pad the odd frame with zeros (the
  Rotations and Usage stats silently lost their computed rates until padded).
  `metadata` can be `""`: use `(.metadata | objects | .name)`, and bind the address
  (`.validator_address as $a`) before any `if` that rebinds `.`.
  Collapsed **Fleet internals**: blocks behind, p95 CPU/mem, builds (version+commit+genvm).
  Design rules:
  - **Colours are the portal's health palette** (`frontend/src/lib/validatorHealth.js`,
    Tailwind 500s: green `#10b981`, yellow `#fbbf24`, orange `#f97316`, red
    `#ef4444`, grey `#9ca3af`; neutral counts `#6b7280`). No other status colours.
  - Table columns, in order: **Health** (portal verdict label, colour cell) ·
    **Validator** (merged name, no `(portal)` tag; links to portal, validator board, both explorers) · **Telemetry** (`TelCode = 3*MetricsCode + LogsCode`
    → metrics + logs / no logs / no metrics / silent / metrics only / logs only /
    -) · **Version** · **Blocks behind** · **Issues** · **Address**. `#`, In Portal,
    Identity, Linked are gone: Identity/Linked arrive via Issues. **Chain** is
    hidden too (2026-10-28): in the current set it only repeated Health.
  - **Validator** links to the portal profile `https://portal.genlayer.foundation/participant/<user id>`
    via a jq-built `profile_url` (hidden with `custom.hidden`, NOT
    `excludeByName`, so the data link can read it as `${__data.fields.profile_url}`
    — the suffixed `"profile_url A"` form resolved empty and Grafana drops
    empty links). Id source: roster `account_id` (points PR #1371, live in
    production 2026-10-28) else the `user-<id>` node of missing rows, else empty.
  - **Issues** = portal health findings AFTER the headline one (Health already
    shows `findings[0]`) and excluding `quarantined`/`no_metrics`/`no_logs`
    (shown live by Chain/Telemetry), labelled with the portal's own English
    strings. **Version lag = the portal's `version_behind` finding** (computed
    against `TargetNodeVersion`, which has no public endpoint) → "Version behind"
    / "Upgrade overdue" in Issues and the **Upgrade needed** stat.
  - **GOTCHA — identical Infinity RPC bodies on one board collide (2026-10-27).**
    The Quarantined stat and the table's `Q` target POSTed the same batch body;
    on a full-board load the table's `Q` came back empty, so every quarantined row
    read red "not participating" with Telemetry `-` (solo-panel renders were
    fine, which hid it). The table's `Q` now uses batch ids 11/12 (jq selects
    `.id==11`/`.id==12`). `gl-validator-status` has the same latent pair.
  - **PUBLIC**: `https://genlayerfoundation.grafana.net/public-dashboards/71f94ef49b8340cc8a6707aa00cd68d9`
    — the token moved here 2026-10-27 from `gl-validator-status-public` (share
    deleted there, recreated on this uid with the same `accessToken`, time picker
    enabled), so every existing link — Deckard's ops console and knowledge base
    included — kept working. All 23 panels verified through the public query API. (Was: move it
    `accessToken`) so the shared URL survives.

- **RETIRED 2026-10-27** `gl-testnets-index` → `index.json` — landing page; validator directory table
  (deep-links each row to the profile) + links to the other dashboards. Since
  2026-10-20: two Bradbury Phase 2 stats (reporting / synced, `or on() vector(0)`
  so they read 0, not No data) replace the four Asimov/Bradbury ones.
- **RETIRED 2026-10-27 — table lives on in `gl-testnet-network`** `gl-validator-status` → `validator_status.json` — display title **"Testnet |
  Validator Status"** (formerly "Wall of Shame" — display titles renamed 2026-07
  for validator-facing neutrality; uid + filenames + generator renamed too on
  2026-07-30, old uid was `gl-wall-of-shame`; displayed "SHAME" strings replaced
  2026-07-31 — stat titles are now "Not reporting (metrics/logs)" and table/stat
  cells show ON/OFF/-. The `wall-of-shame` tag and the internal shorthand
  "Wall of Shame"/"WoS"/"SHAME" in THIS DOC deliberately keep the old name).
  Portal↔Grafana reconciliation table,
  with **four summary stat rows** above it (all per-`$network`):
  1. **Validators** — `Total` (union roster ∪ reporting ∪ on-chain active, via the
     A+B+E join, count `node`), `Internal` (roster name/account_name matches
     `genlayer`, case-insensitive), `On-chain active` (live `selectableValidators()`
     since Phase 2 — EXCLUDES quarantined nodes and is empty until the first epoch
     advance; was `activeValidators()`, which included them),
     `Quarantined` (live **on-chain** `getAllQuarantinedValidators()`, NOT the
     portal), portal-status counts `Portal: active` / `Inactive` / `Banned`, and
     `Missing` (graduated validators with no wallet linked on this network — see
     the "Missing graduated validators" note below).
     Note on-chain-active (live) routinely differs from portal-active (portal
     syncs periodically) — showing both is the point.
  2. **Metrics** — `Reporting (metrics)` (`count(genlayer_node_info{…})`),
     `Not reporting (metrics)` (on-chain active ∖ reporting metrics; was
     "Metrics SHAME").
  3. **Logs** — `Reporting (logs)`, `Not reporting (logs)` (on-chain active ∖
     shipping logs; was "Logs SHAME"). Symmetric with the Metrics row.
     `Reporting (logs)` is a **Loki**
     stat: `count(sum by (node) (count_over_time({job="genlayer-node"} | json |
     network="$network" [5m])))` (count distinct nodes shipping logs in 5m).
     Reporting(logs) usually EXCEEDS Reporting(metrics) — some nodes ship logs
     but not metrics (e.g. BlockPro), which is exactly why logs are joined by
     the `node`/`operator` address from the log JSON, never `validator_name`.
  4. **Versions** (scoped to the on-chain active set, so the three sum to it):
     `Version OK` (active ∩ latest `$latest_version`), `Version behind`
     (active ∩ reporting ∩ older), `Version unknown` (active ∖ reporting — no
     metrics so version can't be read; same set as `Not reporting (metrics)`).
  - **Roster status/Internal counts** = single **Infinity `jq-backend`** query on
    the `/grafana/` endpoint returning `[{"c": (… | length)}]`; `$network`
    **interpolates inside `root_selector`** (filter `select(.network=="$network")`),
    confirmed working. Reduce `lastNotNull` on field `c`.
  - **Roster dedupe (datasource-side, 2026-07-02)**: operators who re-register get
    a NEW validator wallet; the old one stays in the portal roster as `inactive`,
    so the raw roster held ~91 rows for ~39 Asimov accounts and the table showed
    "duplicate" validators. The roster query A (table + `Total` + `Inactive` stat)
    is now `jq-backend` with a `root_selector` that groups by
    `account → name → node` (first non-empty wins, prefixed `a:`/`n:`/`x:` to
    avoid key collisions) and per group keeps all non-`inactive` wallets, or the
    LAST wallet if the whole group is inactive (fully-gone operator = one row).
    `(add // [])` guards the empty-network case. An operator can still legitimately
    show twice (e.g. one `active` + one on-chain `quarantined` wallet — both live).
    The table's `rone` flag moved from `computed_columns` into the jq
    (`map(. + {rone: 1})`) because computed columns aren't reliable with
    `jq-backend`. Don't "fix" this by filtering `status` in a transformation —
    dedupe must happen before the `joinByField` merge.
  - **`Name` column — one merged display name (2026-07-03)**: the three old name
    columns (On-chain / Portal / Metrics name) are collapsed into a single `Name`,
    priority **portal account name > on-chain identity moniker > metrics
    `validator_name` > node address**. When the portal name wins it's tagged
    `" (portal)"` so you can see the source. Built in two layers: query A's jq
    computes `pref_name` = `account_name+" (portal)" // moniker` (null otherwise;
    portal-vs-identity resolved here); after the join a `calculateField` copies
    roster `name A` into `addr_last` (a computed field, which Grafana appends
    **last** in field order), then `Name` = `reduceRow firstNotNull` over
    `[pref_name A, validator_name, addr_last]`. **Why addr_last**: `reduceRow`
    `firstNotNull` picks the first non-null in *frame field order*, and ALL frame-A
    (roster) fields precede frame-B (`validator_name`) — so a roster fallback would
    always outrank the metrics name. Re-emitting the address as a trailing computed
    field forces the intended `pref_name > validator_name > address` order.
    `firstNotNull` **does work on string fields** (verified). The three source
    columns are `excludeByName`-hidden; `Name` is organize index 1.
    **Default sort = Health severity (2026-10-24, replaced the 2026-08-11 `Name`
    sort)**: the panel's `options.sortBy` is now EMPTY on purpose — the table's own
    sort runs last on the rendered frame and used to override the `severity`
    transform sort with `Name`. With it empty, the `sortBy` transform (`severity`
    desc) is the default order; clicking a header still sorts. `severity` now
    includes `hrank_s` = portal health rank × 1e14 (red 5 > orange 4 > yellow 3 >
    gray 2 > green 1 > absent 0), which dominates every older component
    (`mis_s` 1e13 …), so rows sort by Health first and by the old worst-first
    signals within a colour. The `sortBy` transform only takes ONE field, hence one
    combined number. Sorting by `Name` (header click) only behaves because of the
    trailing `convertFieldType` — see the reduceRow/NaN gotcha below; don't remove it.
  - **`Health` column (2026-10-24, `testnet/HEALTH-STATUS-PLAN.md`)**: the
    portal's unified verdict, displayed, never computed here. Query A's jq turns
    the roster's `health` object into `health_txt` = `"<color>|<label>"` (label
    falls back to the color; `-` when `health` is absent or not an object) and
    `hrank` (numeric rank above), then `del(.health)`. Overrides colour the cell
    with regex mappings `^red\|(.*)$` → red, text `$1` (same for orange / yellow /
    `gr[ae]y` → grey / green). Organize index 2 (right after `Name`). Until the
    portal deploys the field every row reads `-` and `hrank` is 0, so the old
    worst-first order is unchanged.
    **(2026-07-28, "null" Names regression + fix)**: the `validator_name` field
    in this chain is supplied by target **D** — the 2026-07-10 fix had trimmed D
    to `max by (node, version)`, silently dropping it, so every reporting node
    with no roster row rendered a literal `null` Name (Ivan's report, spotted on
    the public dashboard). D is now `max by (node, version, validator_name)(…)`
    — keep `validator_name` in the `by()` (safe: an aggregation can't hit the
    duplicate-series error, and no node carries two validator_names — verified;
    worst case a dup name adds a row, it doesn't blank columns). Additionally a
    trailing `node_last` computed field (reduceRow firstNotNull over `node`,
    created after `addr_last`, before `Name`) gives a **full-node-address last
    resort** for rows with neither roster row nor metrics (`addr_last` = roster
    minified address only covers roster rows). Name include is now
    `[pref_name A, validator_name, addr_last, node_last]`; `node_last` is
    excludeByName-hidden. Note the merge
    fully depends on the roster's raw `moniker` (points PR #881) for the identity
    tier — until that deploys, non-portal rows fall straight to `validator_name` or
    the address.
  - **`Identity` + `Linked` columns — verdicts computed IN GRAFANA from raw
    roster facts (2026-07-03, design decision)**: the roster endpoint ships raw
    fields only (`linked` bool — wallet attributed to a portal account, safe for
    non-visible operators; raw `moniker` / `logo_uri`; `has_description` bool —
    points PR #881); query A's jq computes the display tokens and `del()`s the
    raw fields so they never enter the join. `linked_txt`: `-` if `linked` is
    null (no wallet / backend not deployed), else `linked` / `NOT LINKED`.
    `identity`: `-` when all three raw fields are null, `OK` when moniker+logo+
    description are all set, else `missing: moniker, logo, description` (subset).
    Note `portal` linkage is NOT part of Identity — it has its own `Linked`
    column. After the join they're `identity A` / `linked_txt A`, renamed
    `Identity` / `Linked`, colored via mappings (green / grey `-` / regex
    `(missing:.*)` yellow / `NOT LINKED` yellow — both were orange/red until
    2026-10-24, aligned with the shared health rule table). Until PR #881 reaches production
    both columns show `-` everywhere by design. (An earlier backend-computed
    `identity_missing` field was scrapped — verdict logic belongs in Grafana.)
  - **GOTCHA — Infinity `columns` whitelist eats jq-added fields**: table target
    A declares an explicit `columns` list; any field the jq adds (`misone`,
    `linked_txt`, `pref_name`, …) must ALSO be appended there or the frame silently
    drops it (organize/reduceRow then no-op with no error — `Linked` column simply
    never appeared until `linked_txt` was whitelisted).
  - **Missing graduated validators (2026-07-03)**: the roster endpoint appends one
    synthetic `status='missing'` row per network for each graduated portal
    validator (visible Validator role user) with no wallet linked there (points
    PR #881; until it reaches production nothing changes — 0 missing rows). On
    those rows `node` = the **account address** (unique join key only; matches no
    metric/on-chain series) and `operator` is null. Dashboard wiring: query A's jq
    adds `misone` (1 iff `status=="missing"`); transformations build `misflag`
    (reduceRow with `zeroU`, null-safe) → `mis4` feeds `PartCode` (now
    `aflag + 2*qflag + 4*misflag`, mapping `4 → MISSING`, red) and `mis_s`
    (`misflag*1e13`, added to `severity` so missing sorts above metrics-shame).
    New `Missing` stat (id 26, roster count of `status=="missing"`, always-red
    like the SHAME stats); row-1 stats are all w3 now (Total shrank from w6).
    A wallet of ANY status (incl. inactive) suppresses the missing row; an
    unlinked wallet does NOT (portal can't attribute it), so an operator can
    legitimately show both an account-less real row and a MISSING row — that
    pair means "running but unlinked". Factory `getWalletsForOperator` stays the
    definitive absence check.
  - **Gotcha — `Value #<refId>` naming**: a stat that joins Infinity(E) + a
    **single** Prometheus target does NOT get the value column suffixed
    (`Value #F` won't exist → filter matches nothing → 0). Give the panel a
    **second** Prometheus target so the suffix appears. That's why `Version OK`
    carries a dummy `B` target alongside `F` even though only `F` is filtered.
  - Removed the old `Max blocks behind` and `Not in portal` stats.
  - **`Participating` column = ON-CHAIN, not portal.** The table's status column
    reads the chain, not the roster. Two Infinity RPC targets feed it: `E` =
    `selectableValidators()` (`0x2d2f135d`; was the retired `activeValidators()`
    `0xd2d49c4b` before Phase 2) and `Q` =
    `getAllQuarantinedValidators(0,100)` (`0x510a6f26`). On Phase 2 a quarantined
    validator is NOT in the selectable set (aflag=0, qflag=1 → `2`); under the old
    `activeValidators()` it was (→ `3`). Both map to `quarantined`, and
    **quarantine takes precedence** in the label. Since 2026-10-24 `Q` also emits
    `onchain_perm` (the `permanentlyBanned` word) → `pflag`, `p8 = 8*pflag` is added
    to `PartCode`, and `10`/`11` map to red **no longer participating**; `0`/null
    (not participating) is now **red** (was grey) per the rule table. Missing
    Metrics/Logs (`m1`/`m3`) are now gated on `live1 = max(onchain_active E,
    onchain_quarantined Q) - pflag` instead of `onchain_active E`, so quarantined
    nodes show OFF too (permanently quarantined ones don't), and OFF is yellow
    (was red). `universalone` also includes `onchain_quarantined Q` so a
    quarantined-only row gets a `zeroU`. The `Not reporting` STATS are unchanged
    (still on-chain active only). Encoded as `PartCode = aflag + 2*qflag` (aflag/qflag =
    reduceRow-sum of `onchain_active E` / `onchain_quarantined Q` with `zeroU`):
    `1 → active` (green), `2`/`3 → quarantined` (orange), `0`/null →
    `not participating` (grey, e.g. reporting-but-not-in-set spectators like
    `genlayerlabs-full-1`). The top `Quarantined` stat counts the same (filtered)
    `Q` set.
  - **Decoding `getAllQuarantinedValidators` (and `getAllBannedValidators`
    `0x6461cf56`)**: return is a dynamic array of `(address, uint256
    untilEpochBanned, bool permanentlyBanned)` — 3 words (192 hex) per element,
    vs `activeValidators()`' 1 word. jq-backend `root_selector` skips the
    offset+length header (`.[128:]`), strides **192** hex/element, and now reads
    **all three** words per element: address (word 0), `until_epoch` (word 1),
    `perm` (word 2). Body `data` = selector + 32-byte `startIndex=0` + 32-byte
    `size=100` (100 is ample for testnet; more needs pagination). NOTE: right now
    `getAllBannedValidators` returns the SAME set as quarantined (all current bans
    are temporary, `permanentlyBanned:false`), so banned is NOT wired separately —
    using it would double-count.
  - **EXPIRY FILTER — the raw quarantine list contains LAPSED entries; filter by
    epoch (2026-07-04, Ivan's "explorer says 3, dashboard says 4" report)**:
    `getAllQuarantinedValidators` returns entries whose `untilEpochBanned` may
    already be in the past. A quarantine is only *current* while
    `until_epoch > currentEpoch` (or `permanentlyBanned`); once it lapses the
    validator drops out of `activeValidators()` and the explorer stops showing it
    quarantined. Both the `Q` table target AND the `Quarantined` stat now decode
    `until_epoch` (via a jq `hexval` def — `ascii_downcase | ltrimstr("0") |
    explode | reduce …` 64-hex → int) and `select(.perm or (.until_epoch >
    $cur))`. **Since Phase 2 (2026-10-20) `$cur` is read ON-CHAIN**: both
    quarantine targets POST a batch `[{id:1, epoch() 0x900cf0cf}, {id:2,
    getAllQuarantinedValidators}]` and the jq takes the epoch from `.id==1`. The
    old hidden `$current_epoch` Prometheus var
    (`max(epoch_monitor_current_epoch{network="$network"})`) was deleted: the epoch
    monitor only ever reported Asimov, so on any other network the var was empty
    and the jq failed to parse. Verified: Bradbury had 4 raw / 3 live (one at
    `until_epoch=73` vs epoch 89, also absent from `activeValidators()`); Asimov
    unaffected (all `until_epoch=125` > epoch 124). Don't revert to counting the
    raw list — it over-reports quarantines for ~one epoch (~24h) after each lapse.
- **RETIRED 2026-10-27 (public token moved to `gl-testnet-network`; generator script deleted)** `gl-validator-status-public` → `validator_status_public.json` — display title
  **"Testnet | Validator Status (Public)"**, the **PUBLIC** Wall-of-Shame
  variant (Grafana public dashboard, no login):
  `https://genlayerfoundation.grafana.net/public-dashboards/71f94ef49b8340cc8a6707aa00cd68d9`.
  The access token **survived the 2026-07-30 uid rename** (old uid
  `gl-wos-public`): Grafana's public-dashboards create API accepts an explicit
  `accessToken`, so the share was deleted on the old uid and recreated on the
  new one with the SAME token — the shared URL never changed. Same trick works
  for any future uid move.
  A self-contained, variable-free variant of `gl-validator-status` with one section
  (row) per network — since 2026-10-20 only **Bradbury Phase 2** (panel ids +200;
  it was Asimov +200 / Bradbury +400) — because
  **public dashboards do not interpolate template variables**: Prometheus exprs
  keep the literal `$network` and silently return EMPTY (no error), Infinity RPC
  bodies keep `${staking_addr}` and the jq errors; only Infinity `root_selector`
  gets interpolated (with the saved current value). Do NOT hand-edit it —
  **generated** from `validator_status.json` by
  `scripts/build_public_validator_status.py` (run from repo root, then upload
  `validator_status_public.json` as uid `gl-validator-status-public`, folder
  `fkpd6m`); rerun after any material Wall of Shame change. What the
  generator does (2026-07-28):
  - Hardcodes `$network` / `$staking_addr` per section (Bradbury Phase 2
    `bradbury-phase2` / `0xD8fB…7113`).
  - The quarantine targets already use the batch `[epoch(), getAllQuarantined…]`
    JSON-RPC call in the source board, so they copy through unchanged (the new
    Orbit RPC supports batch — verified 2026-10-20). Until Phase 2 the generator
    rewrote them itself, because the source used a `$current_epoch` var.
  - **Drops the Version OK/behind logic** (stats 30/31/32, table target F,
    `VersionCode` + related transforms/overrides) — it needs the
    `$latest_version` query var, which cannot exist publicly. The raw
    `Node Version` column stays. Removing F keeps the `Value #B/#C/#D` suffixes
    (multiple Prometheus targets remain, so Prometheus still suffixes all).
  - Rewrites the Legend once at top; sections are plain uncollapsed rows.
- **RETIRED 2026-10-27** `gl-network-status` → `network_status.json` — per-network fleet health
  (metrics-only).
- `gl-llm-providers` → `llm_providers.json` — **"GenLayer Foundation | LLM
  Providers"** (2026-11-03), team-only, network-independent (it follows the Foundation
  node by `validator_name`). GENERATED: edit
  `scripts/build_llm_providers.py`, never the JSON. What the Foundation node's
  LLM rotation (unhardcoded / morpheus / pearl, random lead per session) does:
  prompts vs attempts, answered %, first-try %, failures + timeouts, calls /
  failures / p95 latency per provider, fallback paths, lead → who answered, and
  logs of failures/prompts — all from `node-llm-calls.log` written by OUR patched
  `genvm-llm-rotate.lua` on the node (⚠️ re-apply after every node upgrade, or the
  board silently goes to 0; source + reinstall steps in `node-telemetry/`). Bottom row = which model/upstream unhardcoded actually
  served `profile:default`, from `node-llm-unhardcoded.log`, which a 5-min
  systemd timer on the node writes from the router's `/v1/usage` — the key stays
  on the node, Grafana never holds it. See INTEGRATIONS.md.
- `gl-testnet-network-phase3` → `network_phase3.json` — the network board for Bradbury
  Phase 3, GENERATED by `scripts/build_network.py` (never edit it; edit
  `scripts/network.template.json` or the profile). Team-only. See "Networks" at the top
  for what is empty and why. `gl-validator-profile-phase3` →
  `validator_profile_phase3.json` is its per-validator board (uploaded 2026-11-25).
- `gl-validator-profile` → `validator_profile.json` (and `validator_profile_<slug>.json`
  for other networks) — GENERATED by `scripts/build_validator_profile.py [network]`;
  per-validator drill-down;
  select by **`validator_name`** (primary), node derives from it; ⚠️ both vars come
  from `genlayer_node_info`, so the profile cannot select a validator that does not
  push metrics (true of every Phase 2 validator as of 2026-10-20); has an
  on-chain identity + validator-status (Wall-of-Shame) row + health + logs.
  - **Full on-chain identity block** (panels 25/26/27, y=4): reads the whole
    `getIdentity()` tuple in one `eth_call 0x36afc6fa` to `${node}` and decodes
    all fields via `jq-backend`. **Avatar** (id 25, table w/ `image` cell) shows
    `logoUri` — GitHub `blob` URLs are rewritten to `raw.githubusercontent.com`
    in the jq so they render as an image. **On-chain Links** (id 26, stat,
    `reduceOptions.fields="/.*/"` so the string tiles actually render — `""`
    would only pick numeric fields and show blank) shows website/twitter/github/
    email/telegram. **On-chain Description** (id 27, stat). Tuple field order:
    0 moniker, 1 logoUri, 2 website, 3 description, 4 email, 5 twitter,
    6 telegram, 7 github, 8 extraCid(bytes). The three name-comparison stats
    (on-chain moniker / portal account_name / metrics `validator_name`) stay in
    the y=0 row. Note: `node` == the validator wallet contract, so getIdentity()
    is callable straight on it.
  - **Version Status** (id 21, stat, y=22, replaced the old "Fleet Top Version"
    stat): shows **`Up to date`** (green) when the selected node runs the fleet's
    latest version, else **`Behind → <latest>`** (red, includes the version to
    upgrade to), `n/a` if the node isn't reporting. Latest = hidden template var
    **`$latest_version`** (same natural-sort-desc pattern as the Wall of Shame —
    `query_result(count by (version)(genlayer_node_info{network="$network"}))`,
    regex `/version="([^"]+)"/`, `sort: 8`, `current` empty). "Node Version"
    (id 20) still shows the node's own version next to it.
  - **Gotcha — value-mapping text does NOT interpolate `$vars`** (only query
    strings, titles, descriptions do). So the display string is built **in
    PromQL**: `label_replace(count(... version="$latest_version"), "disp", "Up to
    date", "", "") or label_replace((count(node)>=bool 1)*on() group_left()
    absent(... version="$latest_version"), "disp", "Behind → $latest_version",
    "", "")` (`$latest_version` interpolates because it's inside the query),
    format `table`, `reduceOptions.fields="/^disp$/"`, and **regex** value
    mappings color `disp` green/red (`(Up to date)`→green, `(Behind.*)`→red).
  - **Stake pending activation (2026-11-12)** — one state, one colour across the
    portal, Deckard and this board: a validator that has staked but whose deposit
    is not live yet (deposits go live 2 epochs after they are made) is **yellow
    "Stake pending activation"**, not red / inactive. Three places:
    (1) **Health (portal verdict)** shows the portal's `health` as-is, so it turns
    yellow by itself once the portal ships the `activation_pending` finding
    (points PR #1473; until it is deployed the portal still says red).
    (2) **Things to fix** has an `activation_pending` row in the generator's `FIX`
    map ("Nothing to fix…"); same dependency on the portal.
    (3) **Chain** is live on-chain and does NOT wait for the portal: its batch
    gained `validatorView(node)` (id 4) and the jq says pending when the node is
    not selectable, not banned, epoch > 0, `vStake + vDeposit >= 42,000 GEN`, and
    either `vDeposit > 0` with `vStake` under the minimum (day one, live at
    epoch+2) or `eBanned == 0 and ePrimed == epoch` (day two: stake credited,
    `vDeposit` back to 0, still not selectable; live at epoch+1). Day two is an
    APPROXIMATION of the portal/Deckard rule, which reads the deposit commits
    (`validatorDepositByEpoch(node, epoch)` / `(node, epoch-1)`): a dashboard
    target cannot put a computed epoch in a request body. It can differ for an
    old, fully staked node that re-primes after dropping out (yellow here, red
    there). 42,000 GEN is `DEFAULT_VALIDATOR_MIN_STAKE()`; the live
    `validatorMinStake()` reads 0.01 GEN and is not what lets a node join.
    The **network board** needs nothing: its Health column already maps
    `yellow|<label>`, and its table only lists the current set (active +
    quarantined), where a pending node never appears; the Issues label map got
    `activation_pending` → "Stake pending activation" for completeness.
    "Status and money per epoch" still shows the explorer's own per-epoch word
    (`inactive`, red) for those two epochs — that is history, not the verdict.
    No alert rule looks at participation, so none can fire on a pending node.
  - **Patch-by-index gotcha**: Grafana stores/returns `panels[]` sorted by
    `gridPos` (y,x), which differs from this file's hand order. When patching a
    panel via `update_dashboard` `operations` with `$.panels[N]`, resolve `N`
    from the **live** dashboard (`get_dashboard_property $.panels[*].id`), not the
    file — indexing off the file clobbers the wrong panel.

Always save any Grafana change back to the matching JSON file here.

## Data model & conventions

- **Networks**: the `network` label value is `bradbury-phase2` (documented — see the
  top section; NOT the portal key `bradbury2`). Sunset 2026-10-20:
  `asimov-phase5` / `bradbury-phase1`. Deprecated `exported_network` label is
  broken — don't use it.
- `genlayer_node_info{job="prometheus.scrape.genlayer_node", network=...}` labels:
  - `node` — validator addr, the **JOIN KEY**; **CHECKSUMMED in metrics,
    lowercase in the portal roster** → lowercase BOTH sides before joining.
  - `validator_name` — operator-set display, inconsistent, **NOT a key**.
  - `version`, `commit`, `genvm_version`, `staking_address`.
- **Roster (identity)** via Infinity = the `/grafana/` endpoint (see root
  `CLAUDE.md` → points key facts).
- **Common metrics**: `genlayer_node_blocks_behind`, `_synced` (0/1),
  `_latest_block`, `_synced_block`, `_cpu_usage_percent`, `_memory_percent`,
  `_disk_usage_percent`, `_genvm_permits_current`, `_genvm_executions`,
  `_transactions_activated_total`, `_uptime_seconds{component="node"}`,
  `up{validator_name!=""}`.
- **Logs**: Loki `{job="genlayer-node"} | json | network=... | validator_name=...`; plain-text
  shippers by stream label (see "Two telemetry shapes are accepted").
- **Loki METRIC queries must carry `| __error__=""` right after `| json`
  (2026-07-28)**: one node shipping a malformed (non-JSON) log line makes Loki
  hard-error the ENTIRE metric query for that network (`pipeline error:
  'JSONParserErr'` — the error series reaches the aggregation), so Reporting
  (logs) / Not reporting (logs) / the table's Logs column all break at once. A Bradbury
  node triggered exactly this; all Loki metric exprs in `gl-validator-status`,
  `gl-validator-status-public`, and `gl-preclarke-status` now filter
  `__error__=""`. Any NEW
  Loki metric query needs the same filter. (Plain log-browsing queries are fine
  without it.)

## Live on-chain "participating" (Wall of Shame)

We read the consensus set **directly from the chain**, not from the portal cache.

- Infinity `url`/POST to RPC `https://rpc.testnet-chain.genlayer.com`, body:
  ```json
  {"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"${staking_addr}","data":"0x2d2f135d"},"latest"]}
  ```
  (`0x2d2f135d` = `selectableValidators()` → `address[]`. Before 2026-10-20:
  `activeValidators()` `0xd2d49c4b` on the ZKsync RPC — retired, it reverts.)
- Parser MUST be **`jq-backend`** (plain `backend` treats `root_selector` as
  JSONata and fails). Tested decoder (skip offset+length words, chunk 64 hex,
  last 40 = address, drop the zero address to match the portal's own filtering):
  ```jq
  .result | ltrimstr("0x") | .[128:] | [range(0;(length/64)) as $i | .[$i*64:($i+1)*64]] | map(select(length==64) | {node:("0x"+(.[24:64]|ascii_downcase)), onchain_active:1}) | map(select(.node != "0x0000000000000000000000000000000000000000"))
  ```
- **Staking contract**: Bradbury Phase 2 `0xD8fBa96C0dBB0257028dBc0107060b958e5c7113`
  (sunset: Asimov `0x63Fa…687A`, Bradbury Phase 1 `0x4A44…21A5`). Per-network target
  via a hidden `staking_addr` template var: Prometheus
  `query_result(topk(1, count by (staking_address)(genlayer_node_info{network="$network"}) or label_replace(vector(0), "staking_address", "0xD8fB…7113", "", "")))`
  + regex `/staking_address="([^"]+)"/`. topk self-corrects a mislabeled node; the
  `or label_replace(vector(0), …)` arm is a **fallback default** (value 0, so any
  real reporting count wins) — without it the var is EMPTY while no node reports,
  and every RPC target fails with `Invalid params`. Verified both ways 2026-10-20.

## active vs reporting (DIFFERENT axes — expected to differ)

- **Active** = in the on-chain consensus set (`selectableValidators()` since
  Phase 2; `activeValidators()` before).
- **Reporting** = node pushing metrics to Grafana now.
- **Active ∖ Reporting** = the core SHAME (validating but no telemetry).
- **Reporting ∖ Active** = up but not in the set (low stake / infra full-node
  like `genlayerlabs-full-1`, or synced spectators like Nodes.Guru / Finoa).

## Wall of Shame — node version columns ("Node Version" + "Version")

Two columns flag nodes running an outdated release (added in dashboard v14+):

- **Node Version** — the node's actual running version string, from the
  `genlayer_node_info.version` label. Sourced from **query D**
  (`max by (node, version)(genlayer_node_info{…}) * 0 - 1`); the `version` field is
  un-hidden in the `organize` transform. `-` if not reporting. (Was query B's
  `group_left(version)` until 2026-07-10 — that vector-match erred out on a
  duplicate `validator_name`, see the "vector-match duplicate" gotcha below.)
- **Version** — `OK` (green) if the node runs the **latest version seen in the
  wild** for that network, `behind` (red) if older, `-` if not reporting. This is
  **fully dynamic — NO manual target** (deliberately decoupled from the points
  system's `TargetNodeVersion`; that lives in the backend, not here).

How the dynamic "latest" works:
- Hidden template var **`$latest_version`** = `query_result(count by (version)
  (genlayer_node_info{...network="$network"}))`, regex `/version="([^"]+)"/`,
  **`sort: 8` (natural desc)** so the auto-selected first option is the max
  semver. Per-network (chained on `$network`). **Keep `current` EMPTY (`{}`) in
  the JSON** — that's what makes it re-pick the max on every load; a saved
  `current` would pin it (sticky) and mis-flag after the fleet upgrades.
- Query **F** = `max by(node)(genlayer_node_info{...network="$network",
  version="$latest_version"})` → value 1 for nodes on the latest. Joined by
  `node`, it becomes `Value #F`.
- Transforms mirror the Metrics/Logs tri-state: `onlatest0 = sum(Value #F,zeroU)`
  (1 if on latest), `hasrep0 = sum(repone,zeroU)` (1 if reporting), `VersionCode
  = hasrep0+onlatest0` (2=OK / 1=behind / 0=n-a, mapped to text+color), and
  `behindFlag = hasrep0-onlatest0` → `ver_s = behindFlag*1000` folded into the
  `severity` reduceRow so behind nodes sort up (weight sits between logs-shame
  1e6 and raw blocks-behind).
- **Renderer caveat**: Grafana's headless image renderer mis-selects the default
  for a chained multi-option var on the **non-default network** — PNG exports of
  bradbury may mis-flag versions. The **live browser dashboard is correct** (it
  applies the natural sort and re-resolves per network). Don't "fix" this by
  pinning `current`.

## Transform gotchas (hard-won)

- `joinByField` (outer) SUFFIXES Infinity-frame fields with ` <refId>` (e.g.
  `status A`, `network A`, `onchain_active E`) while Prometheus/Loki value
  columns collide into `Value #B`, `Value #C`, `Value #D`. Downstream
  filters/organize/overrides must reference the **SUFFIXED** names.
- **Lowercase both `node` sides** before join (metric checksummed, roster
  lowercase).
- **A Prometheus vector-match (`* on(x) group_left(...)`) that hits a DUPLICATE
  series on the right ERRORS the WHOLE query → the target returns nothing → its
  columns silently vanish (2026-07-10).** The WoS `Blocks Behind` + `Node Version`
  columns were blank because target B was
  `genlayer_node_blocks_behind * on(validator_name) group_left(node,version) genlayer_node_info`
  and `[NODERS]` runs two scrape instances reporting the SAME `node`, so
  `on(validator_name)` found duplicate right-hand series and the query erred out for
  every node. Fix: `genlayer_node_blocks_behind` ALREADY carries a `node` label —
  read it directly, deduped: **B = `max by (node)(genlayer_node_blocks_behind{network="$network"})`**,
  and source the version string from **D = `max by (node, version, validator_name)(genlayer_node_info{…}) * 0 - 1`**
  (D was `max by(node)` — adding `version` gives the `Node Version` column its
  field without a second vector-match; `validator_name` re-added 2026-07-28, the
  Name merge needs it — see the null-Names note above). Never join genlayer metrics on
  `validator_name` — it is NOT unique (operators reuse it across nodes); join on
  `node`.
- **`Value #<refId>` column naming is NOT always suffixed — the FIRST value-bearing
  frame can stay bare `Value`.** Observed: with exactly two value frames
  (1 Prometheus + 1 Loki, as in `gl-preclarke-status`) the Prometheus value is bare
  **`Value`** and Loki is **`Value #L`**; with four (WoS B/C/D/F) they are all
  suffixed `Value #B/#C/#D/#F`. So verify per-panel: if a tri-state silently shows
  `-`/blank while the node reports, the calc is likely referencing the wrong value
  column name. `filterFieldsByName` matches `field.name` (often NOT the displayed
  `Value #X`, which is a displayName) — don't use it to probe; strip to
  `[formatString, joinByField]` and read the rendered headers, or bust the image
  renderer's aggressive cache with `theme=light`.
- Wall of Shame Metrics/Logs are **tri-state**: ON (reporting) / OFF (on-chain
  active but not reporting; displayed "SHAME" until 2026-07-31) / `-` (not
  active & not reporting → not expected).
- **`calculateField` output is always TYPED number — a reduceRow-built STRING
  column (e.g. the merged `Name`) sorts "randomly" until you re-type it
  (2026-07-10, Ivan's "can't order by name" report).** The values render fine,
  but the table's sort comparator picks numeric compare from the declared field
  type → every string is NaN → clicking the header shuffles arbitrarily. Fix:
  append a `convertFieldType` transform (`targetField: "Name"`,
  `destinationType: "string"`) — placed last, after `organize`, since organize
  doesn't rename `Name`. Any future reduceRow/calculateField string column needs
  the same re-type or its sort (and substring filtering) will misbehave.
- **`reduceRow firstNotNull` respects FRAME FIELD ORDER, not `include` order**, and
  all frame-A (Infinity) fields precede frame-B (Prometheus) which precede computed
  fields. To make a later-frame or fallback value rank *below* an earlier one, force
  order by re-emitting the loser as a trailing `calculateField` (Grafana appends
  computed fields last) — that's the `addr_last` trick behind the merged `Name`
  column. It DOES work on string fields.
- **MCP `update_dashboard` `operations` "add" at a numeric array index REPLACES that
  element, it does NOT insert-before** (RFC-6902 insert semantics are not honored).
  To insert mid-array, append with `/-` and reorder, or replace the whole array.
  (Learned the hard way clobbering the table's `organize` transform.)

## Reference docs in this repo

- `DASHBOARD-AUDIT.md` — full inventory of all ~42 dashboards + ownership + which
  are dead/duplicate.
- `FOUNDATION-DASHBOARDS-PLAN.md` — identity model, roster decision, dashboard plan.

## Alerts

- `grafana-alerts/*.json` — 9 rules synced from live Grafana; multi-network via
  the `network` label; routing labels `component`/`severity`/`threshold` (legacy
  `asimov-alert` label was dropped). **Label-agnostic** (re-checked 2026-10-20 for
  Phase 2, 2026-11-26 for Clarke): no expr filters on a `network` value, so a new label
  needs no change, and every rule has `noDataState: OK`, so a network with no series
  (Clarke today) cannot fire. They live in the **GenLayer Labs** folder: do not modify.
- ⚠️ **Validator Down (`afa2validator-down`) is broken: health `error`, firing "Alerting
  (Error)" since 2026-10-29.** Its expr joins `* on(validator_name) group_left(network)
  (max by(validator_name, network)(genlayer_node_info) …)`: an operator whose node
  reports on two networks under one `validator_name` (5 today: ITRocket, STAKEME,
  Synergy_Nodes, Tecnodes, SenseiNode, Phase 2 + Phase 3) makes the right side
  many-to-many, the query fails and `execErrState: Alerting` fires the "ignore this
  notification" error alert. So no real node-down alert is delivered for any network.
  Clarke adds more such operators. Fix belongs to the Labs owner: join on the series
  identity, e.g. `on(instance, job, validator_name)` with `max by(instance, job,
  validator_name, network)` on the right (verify `up` and `genlayer_node_info` share
  `instance`/`job` first).

## Convention

Keep THIS file updated whenever a dashboard/query/convention/gotcha changes —
future sessions rely on it.
