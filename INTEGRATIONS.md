# Integrations

How this repo talks to the outside world. Internal structure is not in scope (see ARCHITECTURE.md if present); which systems exist and who owns what data is cluster-level (see the parent CLAUDE.md).

This repo is mostly **declarative**: the integration surface lives in Grafana dashboard JSON (datasource bindings and Infinity HTTP/JSON-RPC targets) and alert-rule JSON, not in imperative code. A dashboard's Infinity target *is* an outbound HTTP call — it is executed by the Grafana Cloud backend (`parser: jq-backend`, so server-side), on every dashboard load/refresh, on behalf of whoever is viewing. Two small Python scripts are the only imperative code.

## Outbound — we call them

### Grafana Cloud stack (vendor — `genlayerfoundation.grafana.net`)
- **Direction**: read/write
- **Transport**: HTTP REST
- **Auth**: `GRAFANA_API_KEY` (Bearer), or the Grafana MCP server's service-account token held in local Claude config — neither is stored in this repo
- **Endpoint**: `${GRAFANA_URL}/api/v1/provisioning/alert-rules`, dashboard import via UI or the Grafana MCP server
- **Cadence**: on-demand, manual. **There is no CI** — no `.github/workflows`, no deploy script, no provisioning sidecar. The documented flow is: change the resource in Grafana → export JSON → commit it here (`README.md:226`). The repo is a mirror of live Grafana, not its source of truth.
- **We consume**: dashboard + alert-rule definitions on export; we write the same on import
- **Degrades**: nothing in this repo runs unattended, so an outage only blocks a human/agent edit round-trip. Committed JSON and live Grafana drift silently — nothing verifies they match.
- **Code**: `README.md:202` (API recipes), `CLAUDE.md:3` (the "always save back to JSON" rule), `CLAUDE.md:18` (MCP token location)

### Points portal — validator roster (`genlayer-foundation/points`)
- **Direction**: read
- **Transport**: HTTP REST (via the Grafana **Infinity** datasource `grafanacloud-infinity`)
- **Auth**: none (public endpoint, cached 60s upstream)
- **Endpoint**: `GET https://portal-admin.genlayer.foundation/api/v1/validators/wallets/grafana/?network=bradbury2` — filtered **server-side** by the portal network key `bradbury2` (Bradbury Phase 2; the portal's `asimov`/`bradbury` keys are retired and return `[]`). The key is hardcoded in the URL, not a variable: public dashboards don't interpolate Infinity URLs, and the portal key is not the Grafana `network` label. The jq no longer filters on `.network`. Verified 2026-10-20: prod returns 2 rows, both `inactive`
- **Cadence**: per dashboard load + auto-refresh — 1m (`network`), 30s (`validator_profile`)
- **We consume**: `network` (the portal key `bradbury2`, NOT the Grafana label — only displayed), `node` (lowercased validator address — the join key), `name`, `status`, `operator`, `account`, `account_name`, `explorer_url`, `linked`, `moniker`, `logo_uri`, `has_description`, plus synthetic `status:"missing"` rows; and `health` (`{color, label, findings, checked_at}` — the portal's unified verdict per node, see `../HEALTH-STATUS-PLAN.md`) on `network` only: `health.color` / `health.label` into the `Health` column and `health.findings` into the `Issues` column and the `Open issues` counts; `account_id` (points PR #1371) builds the portal-profile link. **Not deployed in the portal as of 2026-10-24** — absent or non-object `health` renders `-` and sorts as rank 0 The network board's Validators table also takes the active and quarantined sets from `status` here (`scripts/network.template.json`, targets `E` and `Q`), not from the RPC.
- **Degrades**: the Infinity target returns no frame; the `joinByField` outer join still emits the Prometheus/Loki side, so roster-derived columns (`Name`, `Identity`, `Linked`, `In Portal`) go blank and roster stat panels read 0/No data. No retry, no cache, no alert.
- **Per network**: the key comes from the network's profile (`scripts/networks.py`, `portal_key`). **Bradbury Phase 3 = `bradbury3`** (live since 2026-11-25 ~15:45 UTC; 54 rows, `network` field `bradbury-phase3`); read by `gl-testnet-network-phase3` and `gl-validator-profile-phase3`. **Phase 2's `bradbury2` returns `[]` since the same day** (portal switched it off), so the Phase 2 profile has no key and the regenerated Phase 2 files carry an empty inline query instead of a roster call (`scripts/networks.py (stub_unavailable)`); the Phase 2 boards live in Grafana still call `bradbury2` and get an empty roster. The network board also reads the `missing` rows for its "Graduated validators not on this network yet" panel.
- **Clarke = `clarke`** (2026-11-26): lists joined wallets only (1 row, the Foundation), no `missing` rows, no Grafana label set in the portal. Read by `gl-testnet-network-clarke` (public) and `gl-validator-profile-clarke`; the profile flag `roster_no_missing_rows` keeps the not-joined panel from reading as good news (`scripts/build_network.py (roster_no_missing_rows)`).
- **Consumed by 2 dashboards** (each declares its own copy of the target):
  - `dashboards/foundation/network.json:1041` (Open issues, the Validators table `A`; `jq-backend`)
  - `dashboards/foundation/validator_profile.json:176`

### GenLayer testnet chain — Bradbury Phase 2 (public RPC, Arbitrum Orbit / Conduit)
- **Direction**: read
- **Transport**: JSON-RPC over HTTP POST (Infinity datasource, `Content-Type: application/json`)
- **Auth**: none (public RPC)
- **Endpoint**: `https://rpc.testnet-chain.genlayer.com` (chainId 4221), methods `eth_call` (single and batch, batch verified 2026-10-20) and `eth_getLogs` (validator profile only — one topic-filtered full-history call; the RPC refused unfiltered ranges over 2,000 blocks and timed out on wide address-only filters, verified 2026-10-27). Conduit rate-limits it ("Rate Limit Exceeded" on ~20 parallel `eth_getLogs`), so keep chain reads few and batched. Replaced `https://zksync-os-testnet-genlayer.zksync.dev` on 2026-10-20.
- **Cadence**: per dashboard load + auto-refresh (30s–1m)
- **We consume**: `selectableValidators()` (`0x2d2f135d` — replaced the retired `activeValidators()` `0xd2d49c4b`, which now reverts), `getAllQuarantinedValidators(0,100)` (`0x510a6f26`), `epoch()` (`0x900cf0cf`), all on the staking proxy; `getIdentity()` (`0x36afc6fa`) on the validator wallet. The validator profile adds `validatorView(address)` (`0xb83f5b39`: quarantine-until epoch, self/delegated stake), `validatorBanned(address)` (`0x090d60bd`: until-epoch + permanent flag, batched with `epoch()`, `selectableValidators()` and, since 2026-11-12, `validatorView(address)` for the Chain stat — the view's `ePrimed` / `vStake` / `vDeposit` words decide the yellow "Stake pending activation" state), and `eth_getLogs` for `ValidatorJoin(address operator, address validator, uint256 amount)` (topic `0x2b7297b3…6782`, staking proxy, from block 47930) — the validator's real join time and initial stake. ABI decoding is done entirely in the target's jq `root_selector` — there is no ABI file and no chain SDK in this repo.
- **Degrades**: a jq decode error or RPC failure blanks the on-chain columns/stats for that panel. The `Participating` column falls to `not participating` (grey) rather than erroring. Known failure modes: an uninterpolated `${staking_addr}` produces `ltrimstr("0x") cannot be applied to: null`; an EMPTY `$staking_addr` produces RPC `Invalid params` — which is why the var now falls back to the Phase 2 staking proxy while no node reports (`CLAUDE.md`, "Live on-chain participating").
- **Per network**: same RPC for Bradbury Phase 3 (same chain, a different deployment): staking `0xcE16862EAf10B97A0619BeBb662991fb4a52e346`, FeesProcessor `0x0c74AC5e70E07C5E10EC8c8fC6D852F36F944Ea4`, logs from block 694191. Generated boards filter `eth_getLogs` by **emitter address** (Staking for `ValidatorSlash` / `ValidatorBannedIdleness` / `ValidatorJoin`, FeesProcessor for `ValidatorPenaltyRecorded`) because several deployments share the chain; the Phase 2 board live in Grafana is still topic-only and so also counts Phantom Bradbury's events (the regenerated `network.json` is filtered, not uploaded) (`scripts/build_network.py:36 (EMITTER)`, `dashboards/foundation/network_phase3.json`).
- **Clarke** (2026-11-26): same RPC, staking `0x711d111510Af2Bb35c3929b709677a1E9f8ffce2`, FeesProcessor `0x7e226Fe81eF152b7eF249404a7877Be8f83FBdcF`, logs from block 713692, same emitter filter (`dashboards/foundation/network_clarke.json`, `dashboards/foundation/validator_profile_clarke.json`).
- **Code**: `dashboards/foundation/network.json:158` (batch `[selectableValidators(), epoch(), getAllQuarantinedValidators()]`), `:4859` (`eth_getLogs` for `ValidatorSlash` / `ValidatorBannedIdleness` / `ValidatorPenaltyRecorded`, topic-only, from block 47930); `dashboards/foundation/validator_profile.json:2085` (`validatorView`), `:1129` (`validatorBanned` + `validatorView` batch), `:292` (`eth_getLogs` ValidatorJoin)

### GenLayer explorer indexer API — Bradbury Phase 2 (`scan.bradbury.genlayer.com`)
- **Direction**: read
- **Transport**: HTTP REST GET (Infinity datasource, `jq-backend`, server-side)
- **Auth**: none (public; the explorer frontend sends `?api_key=public` on one call, not required)
- **Endpoint**: `https://scan.bradbury.genlayer.com/api/v1` — `/address/{node}`, `/transactions/participations?address={node}&page_size=100[&role_filter=idle]`, `/epochs/{n}/validators?page_size=100` (one target per epoch, n = 1…14), `/validators?page_size=100`. `page_size` is capped at 100 (422 above). Verified 2026-10-27.
- **Cadence**: per dashboard load + 1m auto-refresh, and on every change of the validator picker (the hidden `p_*` header variables)
- **We consume**: from `/address`: `validator.metadata.{name,description,image_url,url,twitter,github,telegram,email}`, `status`, `strikes_current`/`strikes_max`, `is_primed_next_epoch`, `self_stake`/`delegated_stake`, `delegators`, `operator_address`, `owner_address`, the `*_7d` performance fields; from participations: `hash`, `submission_timestamp`, `round_label`, `role`, `outcome`, `outcome_color`; from `/epochs/{n}/validators`: per-validator `self_stake`, `validator_rewards`, `fee_rewards`, `validator_slashing`, `fee_penalties`, `status`; from `/validators`: `self_stake + delegated_stake`, `transaction_count`
- **Degrades**: the affected panels go empty or show "No data"; future epochs return `validators: []`, so unreached epoch targets add nothing. `created_at` is the indexer's backfill time, NOT the join time — the profile reads the join from chain `ValidatorJoin` instead. Its `strikes_current` resets each epoch and its `self_stake` is the epoch-boundary snapshot, so both can disagree with the chain.
- **Code**: `dashboards/foundation/validator_profile.json:121` (`/address`), `:3061` (participations), `:2203` (per-epoch history)
- **This host serves Bradbury Phase 3 since 2026-11-25 ~14:00 UTC** (it was Phase 2's until then, and answered 500/503 that morning). Same routes and response shapes; verified against the chain (its 11 validators are the Phase 3 selectable set). Phase 2 now has **no** explorer (`explorer: None` in `scripts/networks.py`): the regenerated Phase 2 files make no explorer call (empty inline queries), but the Phase 2 boards live in Grafana — including the public one — still call this host and so show Phase 3 data in their explorer panels until someone uploads the regenerated files or moves the public board.
- **Clarke: `https://scan.clarke.genlayer.com/api/v1`** (since 2026-12-11; was `explorer: None` 2026-11-26 → 2026-12-11). Same app, routes and response shapes as the Bradbury host (`/tx/<hash>`, `/address/<addr>` for data links, validators included); `explorer` in `scripts/networks.py` drives every call and link, so `network_clarke.json` / `validator_profile_clarke.json` make the same explorer calls as the Phase 3 boards with only the host changed. Time to acceptance subtracts an 1800s appeal window (accepted → finalized measured 1811-1820s on Clarke, 2026-12-11). `/api/v1/stats` is 404 on both hosts (not used).
- **Also consumed by `network.json`** (2026-10-27): `/transactions?page_size=100&page=1..5` (explicit pages — Infinity's own pagination 422s; consensus rounds/votes, execution results, finalization timestamps → time to acceptance derived as finalization − 60s), `/analytics/general-kpis`, `/analytics/kpi-histories?…&interval=H1&metric=…` (with `${__from:date:seconds}`/`${__to:date:seconds}` — works on the public dashboard too, verified), `/epochs/current`, `/epochs?page_size=…`, `/validators?page_size=100` (stake, `*_7d` consensus columns, names). Code: `dashboards/foundation/network.json` — search `scan.bradbury.genlayer.com`.

### Explorer chain-indexer API (GenLayer internal explorer) — Pre-Clarke only
- **Direction**: read
- **Transport**: HTTP REST (Infinity datasource)
- **Auth**: none (public, no auth)
- **Endpoint**: `GET https://internal-explorer.genlayer.com/api/v1/validators?page_size=100`
- **Cadence**: per load + 1m refresh
- **We consume**: `total`, and per validator `validator_address`, `self_stake`, `delegated_stake`, `banned_until_epoch`, `is_active`, `is_primed_next_epoch`, `status`, `operator_address`, `owner_address`, `metadata.name`
- **Degrades**: the Pre-Clarke validator table and its Validators/Active/Primed stats go empty; the Prometheus/Loki stats still render (`or on() vector(0)`)
- **Why this and not the chain**: `activeValidators()` on the Pre-Clarke staking contract is **empty at epoch 0** (new validators are inactive until the next epoch boundary), so RPC would show nothing while the explorer lists 9. This dashboard is deliberately **portal-free** — Pre-Clarke has no portal roster at all.
- **Code**: `dashboards/foundation/preclarke_status.json:107`, `:181`, `:255`, `:836`

### Bradbury chain RPC — Pre-Clarke epoch (⚠ old ZKsync chain)
- **Direction**: read
- **Transport**: JSON-RPC over HTTP POST (Infinity datasource)
- **Auth**: none
- **Endpoint**: `https://rpc-bradbury.genlayer.com`, `eth_call` `epoch()` (`0x900cf0cf`) to the Pre-Clarke staking contract `0x500261a6b5F93Bc940Fb05624a3f1B9A3CE843e3`
- **Cadence**: per load + 1m refresh
- **We consume**: current epoch, hex-decoded via a jq `hexval` def
- **Degrades**: the Epoch stat shows No data; nothing else depends on it (unlike the Validator Status boards, Pre-Clarke does not use the epoch for quarantine expiry filtering)
- **⚠ Stale since 2026-10-20**: this host still answers but serves the OLD ZKsync chain (same head as `zksync-os-testnet-genlayer.zksync.dev`; Pre-Clarke `epoch()` = 139), and no telemetry carries `network="pre-clarke"`. Left unchanged pending a decision on whether Pre-Clarke is retired.
- **Code**: `dashboards/foundation/preclarke_status.json:455`

### Grafana Cloud Prometheus (`grafanacloud-prom`)
- **Direction**: read
- **Transport**: HTTP REST (PromQL, via the datasource binding — dashboards never address it by URL)
- **Auth**: handled by Grafana Cloud; no credential in this repo
- **Endpoint**: datasource uid `grafanacloud-prom` (the org default)
- **Cadence**: per dashboard load + refresh; per alert-rule evaluation
- **We consume**: `genlayer_node_info` (labels `node`, `validator_name`, `version`, `commit`, `genvm_version`, `staking_address`, `network`), `genlayer_node_blocks_behind`, `_synced`, `_latest_block`, `_synced_block`, `_cpu_usage_percent`, `_memory_percent`, `_disk_usage_percent`, `_genvm_permits_current`, `_genvm_executions`, `_transactions_activated_total`, `_uptime_seconds`, `up`, `go_memstats_alloc_bytes`. Boards select nodes by `staking_address` on `genlayer_node_info`, not by `job` or `network`. Dashboards select `network="bradbury-phase2"` — the documented label (`NETWORK_NAME`, docs.genlayer.com/validators/monitoring), not yet observed: as of 2026-10-20 no series carries it (`epoch_monitor_current_epoch` is no longer read; the epoch comes from the chain)
- **Degrades**: hard dependency for every alert rule and most panels — `noDataState: OK` on all 9 rules means a Prometheus outage **silently resolves** alerts rather than firing
- **Code**: `dashboards/foundation/network.json:840`; every `grafana-alerts/alert-*.json` (`datasourceUid: grafanacloud-prom`), e.g. `grafana-alerts/alert-validator-down.json`

### Grafana Cloud Loki (`grafanacloud-logs`)
- **Direction**: read
- **Transport**: HTTP REST (LogQL, via the datasource binding)
- **Auth**: handled by Grafana Cloud; no credential in this repo
- **Endpoint**: datasource uid `grafanacloud-logs`
- **Cadence**: per dashboard load + refresh; per alert-rule evaluation
- **We consume**: `{job="genlayer-node"} | json | network=…` — the `node`/`operator` address and `level` fields; distinct-node counts for "Reporting (logs)". Nodes are matched by address: the JSON `node`, or for console text an `instance`/`node` stream label that is a whole address (`scripts/network.template.json`, `scripts/build_validator_profile.py` `TSEL`, `grafana-alerts/alert-error-burst.json`)
- **Degrades**: **one node shipping a malformed non-JSON line hard-errors the entire metric query for that network** (`JSONParserErr`), taking out Reporting (logs), Not reporting (logs) and the table's Logs column at once. Mitigated by `| __error__=""` immediately after `| json` in every Loki *metric* query — any new one needs it too (`CLAUDE.md:383`).
- **Code**: `dashboards/foundation/network.json:1229`; `grafana-alerts/alert-error-burst.json`, `grafana-alerts/alert-warning-burst.json`

- **Also consumed by `llm_providers.json`** (2026-11-03): the Foundation node's per-call LLM telemetry, `{validator_name="genlayer-foundation-bradbury-1", filename="/var/log/genlayer/node-llm-calls.log"} | json | __error__="" | event="attempt"|"prompt"`. The file is written by our instrumented `genvm-llm-rotate.lua` ON THE NODE (`opt/genvm/<ver>/config/`; source of truth `node-telemetry/genvm-llm-rotate.lua`, reinstall steps in `node-telemetry/README.md`) and shipped by the node's stock Alloy because `LOG_FILE_PATTERN=/var/log/genlayer/node*.log`. **Degrades**: a node upgrade replaces the Lua → the file stops growing and every Loki panel on the board reads 0 / No data, with no error. Code: `scripts/build_llm_providers.py` (`ATTEMPT`, `PROMPT`).

### unhardcoded LLM router — per-key usage report (`router.ygr.ai`) — via the NODE, not Grafana
- **Direction**: read (indirect: the Foundation node calls it; this repo only reads the result from Loki)
- **Transport**: the node runs `/opt/genlayer-node/llm-telemetry/unhardcoded-usage-poll.py` (systemd `unhardcoded-usage-poll.timer`, every 5 min, user `genlayer`) → `GET https://router.ygr.ai/v1/usage` → appends JSON lines to `/var/log/genlayer/node-llm-unhardcoded.log` → stock Alloy ships it (`node*.log`) → Loki `grafanacloud-logs`
- **Auth**: `UNHARDCODEDKEY` from the node's own `/opt/genlayer-node/.env` (consumer `validators-testnet-004`). **Grafana never holds the key** (owner's call, 2026-11-03). Other `/v1/*` routes 403 `caller_route_not_allowed` for this key.
- **Cadence**: 5-min poll on the node; per dashboard load + 5m refresh in Grafana
- **We consume**: `event="router_request"` — `served_model`, `upstream`, `status`, `ok`, `latency_ms` (often absent upstream), `tokens_*`, `cost_usd`, `error_kind` — one line per request NOT seen before (fingerprint set in `/opt/genlayer-node/llm-telemetry/unhardcoded-seen.json`; the first run seeds it silently so history isn't re-stamped as now); `event="router_totals"` — lifetime `requests`, `errors`, `cost_usd` per poll
- **Degrades**: the Unhardcoded row reads 0 / No data with no error if the timer stops, the key rotates, or the router changes its report (`schema_version` 3 as of 2026-11-03). Loki stamps lines at read time, so a request appears up to ~6 min late. The report keeps only the last 100 requests, so >100 requests in 5 min would drop some (traffic is ~1/day).
- **Why**: the router answers `profile:default` with whatever model it picks (`x_router.served_model_id`); GenVM hands Lua only the `usage` block, so the LLM path itself can never record the served model.
- **Code**: `scripts/build_llm_providers.py` (`ROUTER`, `TOTALS`); `node-telemetry/unhardcoded-usage-poll.py` + `.service`/`.timer` (installed copies on the node)

### Grafana public-dashboard query API (`validator_telemetry_report.py`)
- **Direction**: read
- **Transport**: HTTP REST
- **Auth**: none at the HTTP layer — the public-dashboard **access token is the credential and it is hardcoded in the script** (see Security notes below; value deliberately not recorded here)
- **Endpoint**: `POST ${GRAFANA_URL}/api/public/dashboards/<token>/panels/{2,1}/query` — panel 2 = metrics (`now-15m`), panel 1 = logs (`now-1h`), against the "Who is pushing?" dashboard (uid `agfnnmw`, `dashboards/whoispushing.json`)
- **Cadence**: on-demand, manual CLI run; no scheduler anywhere in this repo
- **We consume**: `validator_name` labels off the returned frame schemas
- **Degrades**: each panel query is individually wrapped — a failure prints `Warning: Failed to query …` and continues with an empty list, so the report silently under-reports telemetry rather than failing
- **Code**: `validator_telemetry_report.py:215 (query_public_dashboard_panel)`, `validator_telemetry_report.py:42`

### Caldera GenLayer testnet RPC (`validator_telemetry_report.py`)
- **Direction**: read
- **Transport**: JSON-RPC over HTTP POST
- **Auth**: none
- **Endpoint**: `${RPC_URL}`, default `https://genlayer-testnet.rpc.caldera.xyz/http`, method `eth_call`, 30s timeout
- **Cadence**: on-demand, manual CLI run
- **We consume**: `getValidatorsAtCurrentEpoch()` (`0x16e7d513`) and `getAllBannedValidators()` (`0x1972f9ce`) on staking `0x10eCB157734c8152f1d84D00040c8AA46052CB27`; `getWalletsForOperator(address)` (`0xf31fa988`) on factory `0x2e198119E639D1063180f281617f64Dd788D78d2`; `getIdentity()` (`0x36afc6fa`) per wallet
- **Degrades**: `eth_call` raises on RPC error and the exception propagates out of `get_onchain_validators` — the script aborts. The per-validator moniker lookups swallow all exceptions and return `None`.
- **⚠ Stale**: this endpoint, both contract addresses and both selectors are **from an older testnet deployment** and match nothing else in this repo — the dashboards use the Phase 2 Orbit RPC, a different staking address, and `selectableValidators()`/`getAllQuarantinedValidators()`. Treat this script as legacy/unverified until re-pointed.
- **Code**: `validator_telemetry_report.py:53 (eth_call)`, `validator_telemetry_report.py:35-49`

### 5ElementsNodes validator feeds (third-party operator — reference dashboards only)
- **Direction**: read
- **Transport**: HTTP REST (Infinity datasource)
- **Auth**: none
- **Endpoint**: `GET https://asimov.5elementsnodes.com/genlayer/validators.json`, `GET https://bradbury.5elementsnodes.com/genlayer/validators-bradbury.json`
- **Cadence**: per dashboard load
- **We consume**: 5Elements' own validator name/address mapping
- **Degrades**: unknown — these are 5Elements-authored boards vendored here as reference (`CLAUDE.md:27`), not maintained by the Foundation
- **Code**: `dashboards/5ElementsNodes/Chain Metrics | Smart Contract | Asimov.json:258`, `dashboards/5ElementsNodes/WOS | Internal.json:878` (a `CollectionLookup` template var switching feed by `$network`)
- **⚠ Stale since 2026-10-20 (left unchanged — third-party)**: both Chain Metrics boards POST to the sunset ZKsync RPC `https://zksync-os-testnet-genlayer.zksync.dev/` against the old Asimov/Bradbury Phase 1 staking addresses; `WOS | Internal` switches on `asimov-phase5`/`bradbury-phase1` and the asimov/bradbury 5elements feeds. None of them knows Bradbury Phase 2. `Validator Ops Radar` is label-agnostic and unaffected.

### Google Cloud Storage — node release bucket (5Elements dashboard only)
- **Direction**: read
- **Transport**: HTTP REST (Infinity datasource)
- **Auth**: none (public bucket listing)
- **Endpoint**: `GET https://storage.googleapis.com/storage/v1/b/gh-af/o?prefix=genlayer-node/bin/amd64&maxResults=1000`
- **Cadence**: per dashboard load
- **We consume**: object names, to derive the latest published `genlayer-node` release tag
- **Degrades**: unknown (third-party board). Note the Foundation dashboards deliberately do **not** do this — their "latest version" is the max version seen in the fleet via the `$latest_version` Prometheus variable (`CLAUDE.md:436`).
- **Code**: `dashboards/5ElementsNodes/WOS | Internal.json:800`, `dashboards/foundation/validator_overview.json:638` (`$allowed_versions_regex` — this Foundation board does derive versions from the bucket)

### Grafana `/api/ds/query` — self-call (5Elements dashboard only)
- **Direction**: read
- **Transport**: HTTP REST
- **Auth**: `Authorization` header whose value is the literal placeholder `<APIKEY>` — **not a working credential in the committed JSON**; the live board must carry a real one
- **Endpoint**: `POST https://genlayerfoundation.grafana.net/api/ds/query`, wrapping a PromQL query against `grafanacloud-prom`
- **Cadence**: per dashboard load
- **We consume**: `max by(validator_name, node)(genlayer_node_info{…})`
- **Degrades**: as committed, this target cannot authenticate — it returns 401 and the panel is empty
- **Code**: `dashboards/5ElementsNodes/WOS | Internal.json:131` (headers at `:138`)

## Inbound — they call us

This repo exposes **no server and no endpoint of its own**. Everything below consumes artifacts this repo produces, served by Grafana or read out of git.

### Validators and the public (via Grafana public dashboards)
- **Transport**: HTTP REST (Grafana-hosted public dashboard, no login)
- **Auth**: unauthenticated share link gated by a `public-dashboards` access token (token URLs are recorded in `CLAUDE.md`, not repeated here)
- **Endpoint we expose**: `https://genlayerfoundation.grafana.net/public-dashboards/<token>` for uid `gl-testnet-network` (**Bradbury Phase 3 since 2026-11-25** — whichever network is `CURRENT` in `scripts/networks.py`; `gl-testnet-network-phase3` is the pre-move team copy, not shared). Linked from Deckard's ops console (`deckard-testnet-agent/dashboard/data.ex:33`) and its knowledge base.
- **Clarke public board** (2026-11-26): `https://genlayerfoundation.grafana.net/public-dashboards/8ce16ef9604c446d8f78714dae6def95` for uid `gl-testnet-network-clarke` (`public_token` in `scripts/networks.py`). The two public boards link to each other through a text panel (`scripts/networks.py (public_links_markdown)`).
- **They consume**: network health, consensus / transactions / stake / rewards & penalties, and the per-validator table
- **Note**: the share **token survived two moves** (`gl-wos-public` → `gl-validator-status-public` 2026-07-30, → `gl-testnet-network` 2026-10-27) — Grafana's public-dashboards create API accepts an explicit `accessToken`, so the share is deleted on the old uid and recreated on the new one with the same token; the public URL never changed
- **Code**: `dashboards/foundation/network.json:7781` (uid), `CLAUDE.md`

### Grafana Alerting → contact point (Slack)
- **Transport**: webhook (Grafana-managed Alertmanager → Slack)
- **Auth**: held in Grafana; no credential in this repo
- **Endpoint we expose**: n/a — we emit alert instances carrying labels `component`, `severity`, `threshold` (+ `network` from the query), plus `summary`/`description` annotations that deep-link `https://genlayerfoundation.grafana.net/d/validator-overview/validator-overview?var-validator_name=…`
- **They consume**: the 9 rules in `grafana-alerts/`, all in folder `dfa1v9yck3ny8b` (**GenLayer Labs**, not the Foundation folder), rule groups `Validator Memory Alerts`, `Node Sync Alerts`, `Node Performance Alerts`, `Log Analysis Alerts`
- **⚠ Routing is not in this repo**: none of the 9 rule files has a `notification_settings` block, so each is routed by the **live notification policy**, which is not exported here. `README.md:106` documents a matcher `asimov-alert = true` → contact point **GenLayerLabs Slack** (`af9yk9dbw5af4f`) — but that label was **dropped from every rule** (`CLAUDE.md:522`), so the documented matcher can no longer match anything. The actual current routing for `component`/`severity`/`threshold` is **unknown from this repo** and must be read from live Grafana.
- **Pending durations** (`for`): 5m memory/blocks-behind, 2m log bursts, 1m genvm-permits and validator-down, 0s validator-restart. All rules set `noDataState: OK` and are `isPaused: false`. Evaluation interval is a rule-group property and is **not stored in these files**.
- **Code**: `grafana-alerts/alert-1gb-memory-threshold.json`, `grafana-alerts/README.md`, `README.md:106`

### `testnet` management repo (parent, `genlayer-foundation/testnet`)
- **Transport**: git submodule pointer
- **Auth**: git over HTTPS to `github.com/genlayer-foundation/monitoring`
- **They consume**: this repo's `CLAUDE.md` as the authoritative Grafana/dashboard reference, and the dashboard/alert JSON
- **Code**: parent `/Users/rasca/Dev/genlayer/testnet/.gitmodules`, parent `CLAUDE.md`

### Report files (humans / outreach)
- **Transport**: local files, not a network surface
- **Endpoint we expose**: `validator-telemetry-report.json` and `.md` written to the CWD (`--output`, `--format json|markdown|both`); both are gitignored in practice (untracked)
- **They consume**: per-validator telemetry buckets (fully configured / metrics-only / logs-only / none) plus adoption-rate percentages, used for validator outreach
- **Code**: `validator_telemetry_report.py:472 (main)`, `validator_telemetry_report.py:399 (generate_markdown)`

## On-chain

- **Networks**:
  - Bradbury Phase 2 (`bradbury-phase2`, staking `0xD8fBa96C0dBB0257028dBc0107060b958e5c7113`): **no longer queried** since 2026-11-26 — its profile was removed from `scripts/networks.py` and no board reads it. Its literals survive only as the template's frozen placeholders, rewritten on every build
  - **Bradbury Phase 3** (`network` label `bradbury-phase3`, carried only by the Heartbeat monitors as of 2026-11-25; no portal key yet) — same chain and RPC; staking `0xcE16862EAf10B97A0619BeBb662991fb4a52e346`, FeesProcessor `0x0c74AC5e70E07C5E10EC8c8fC6D852F36F944Ea4`, AddressManager `0x0192C6C9482251790965B7136352B26234d81d79` (deployed at block 694191). Read by `gl-testnet-network-phase3`
  - **Clarke** (`network` label `clarke`, nothing reports it yet as of 2026-11-26; portal key `clarke`) — same chain and RPC; staking `0x711d111510Af2Bb35c3929b709677a1E9f8ffce2`, FeesProcessor `0x7e226Fe81eF152b7eF249404a7877Be8f83FBdcF`, AddressManager `0xA79dA7c238905fD0F10298cD579B0733ad1B1d0E` (first has code at block 713692). Read by `gl-testnet-network-clarke`, `gl-validator-profile-clarke`
  - Sunset 2026-10-20, no longer queried: Asimov (`asimov-phase5`, staking `0x63Fa5E0bb10fb6fA98F44726C5518223F767687A`) and Bradbury Phase 1 (`bradbury-phase1`, staking `0x4A4449E617F8D10FDeD0b461CadEf83939E821A5`), both on `https://zksync-os-testnet-genlayer.zksync.dev`
  - **Pre-Clarke** (`pre-clarke`) — separate consensus deployment on the Bradbury chain (chainId 4221), staking `0x500261a6b5F93Bc940Fb05624a3f1B9A3CE843e3`, RPC `https://rpc-bradbury.genlayer.com`
  - Legacy, in the report script only: chainId 4221 via Caldera, staking `0x10eCB157734c8152f1d84D00040c8AA46052CB27`, factory `0x2e198119E639D1063180f281617f64Dd788D78d2`
- **Access**: **read-only**. Only `eth_call` and `eth_getLogs`; no transaction is ever signed and no signing key or mnemonic exists or is expected in this repo.
- **Address source of truth**: upstream `genlayerlabs/genlayer-networks` (`bradbury-phase-2/`, `bradbury-phase-3/` — `testnet_deployments.json`), copied into `scripts/networks.py`, the one place the generators read them from. The staking address is resolved **at runtime** from telemetry — hidden Prometheus template var `$staking_addr` = `query_result(topk(1, count by (staking_address)(genlayer_node_info{network="$network"}) or label_replace(vector(0), "staking_address", "<Phase 2 staking>", "", "")))` with regex `/staking_address="([^"]+)"/` — and falls back to the Phase 2 literal while no node reports. It appears as a literal in `network.json` (variable-free so it works as a public dashboard) and in the validator profile's fallback.
- **SDK**: none. No `web3`, `viem`, `ethers` or `genlayer-js` anywhere — raw JSON-RPC, with ABI decoding done in jq inside Infinity `root_selector` expressions (dashboards) or hand-rolled hex slicing in Python (`decode_address_array`).
- **Code**: `dashboards/foundation/network.json:158`, `validator_telemetry_report.py:74 (decode_address_array)`

## Environment variables

The repo has **no `.env.example`**; `.env` is gitignored (`.gitignore:1`) and no code loads one. Only two variables are read at runtime, both by the report script; the third is documented for manual `curl` use only.

| Var | Used for | Required | Default |
|---|---|---|---|
| `GRAFANA_URL` | Grafana base URL for the public-dashboard query API | no | `https://genlayerfoundation.grafana.net` (`validator_telemetry_report.py:36`) |
| `RPC_URL` | Chain RPC for the report script's `eth_call`s | no | `https://genlayer-testnet.rpc.caldera.xyz/http` (`validator_telemetry_report.py:35`) |
| `GRAFANA_API_KEY` | Bearer token for the Grafana provisioning API — **documented in `README.md:204` only, never read by any code here** | no | — |

Dashboard-side credentials (Prometheus/Loki/Infinity datasource auth, the Grafana MCP service-account token, Slack contact-point webhook) all live in Grafana Cloud or local Claude config, never in this repo (`CLAUDE.md:18`).

## Not integrated

- **No CI/CD.** No `.github/`, no workflow, no Makefile, no deploy script. Dashboards and alerts are pushed to Grafana **by hand** (UI import, the Grafana MCP server, or `curl` against the provisioning API). Nothing in this repo verifies that committed JSON matches live Grafana.
- **No scheduler.** No cron, no systemd timer, no Celery/APScheduler. `validator_telemetry_report.py` and the `scripts/` generators are manual one-shot CLI runs. All "cadence" in this file is Grafana's own dashboard refresh or alert evaluation.
- **No server, no database, no queue, no object store.** This repo stores JSON and two scripts; it exposes no port and owns no schema.
- **No chain writes and no signing key** — read-only `eth_call` everywhere.
- **No PagerDuty / Opsgenie / email**; Slack is the only documented alert channel — and the routing that binds rules to it is **not** in this repo (see the Grafana Alerting entry).
- **No direct scraping of validator nodes.** This repo never talks to a node's `:9153/health` or `:9151` RPC — node telemetry arrives only through Grafana Cloud Prometheus/Loki, which the nodes push to themselves.
- The portal roster is used by exactly two dashboards: `network` and `validator_profile`.
- **`dashboards/5ElementsNodes/*` are third-party reference boards**, vendored for reference and not maintained by the Foundation; their integrations (5elementsnodes.com feeds, the GCS bucket, the `/api/ds/query` self-call) are documented above but are not Foundation-owned surface. They are stored in Grafana's `dashboard.grafana.app/v2beta1` resource envelope, unlike the Foundation boards which are unwrapped dashboard models.
- **`dashboards/grafana_metrics.json` is a stock Grafana Cloud board** bound to `grafanacloud-ml-metrics`; it monitors Grafana itself and carries no GenLayer integration.

## Security notes (not integrations)

- `validator_telemetry_report.py:42` contains a **hardcoded Grafana public-dashboard access token** as a literal. It is a capability URL credential for the "Who is pushing?" board (uid `agfnnmw`) — anyone with the file can query that dashboard's panels. Rotate via Grafana's public-dashboards API and move to an env var if this script is revived.
- `dashboards/5ElementsNodes/WOS | Internal.json:139` carries an `Authorization` header with the placeholder value `<APIKEY>` — harmless as committed, but a reminder that re-exporting that board from live Grafana may capture a real key. Check before committing any 5Elements re-export.

<!-- scanned: e16a614 2026-08-12; Bradbury Phase 2 cut-over 2026-10-20; Bradbury Phase 3 boards + network profiles 2026-11-25; public board moved to Phase 3 2026-11-25; Clarke boards 2026-11-26; Phase 2 profile removed 2026-11-26; Clarke explorer 2026-12-11 -->
