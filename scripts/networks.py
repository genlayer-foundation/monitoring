"""Network profiles: every per-network fact the Foundation dashboards hard-code.

One entry per network. The generators (build_network.py, build_validator_profile.py)
read nothing else, so adding a network = fill a profile here, run both generators,
upload the two files they name.

A value of None means "not known / not available yet". Never guess one: leave it None.
  - portal_key or explorer None  -> the panels that need that source are generated with
    an empty inline query and say so on the board; everything else is live.
  - any REQUIRED field None      -> the generators refuse to build that network.
"""

import os

PORTAL_ROSTER = "https://portal-admin.genlayer.foundation/api/v1/validators/wallets/grafana/?network="

# The network that owns the UNSUFFIXED uids: gl-testnet-network (the public board,
# dashboards/foundation/network.json) and gl-validator-profile. Every other network
# gets gl-testnet-network-<slug> / gl-validator-profile-<slug>, team-only.
# Changing this line and re-running the generators is how the public URL moves.
# NETWORK_CURRENT / NETWORK_OUT override it for one run, to generate into another folder
# what the boards would be after a move, without changing what is committed as current.
CURRENT = os.environ.get("NETWORK_CURRENT", "bradbury-phase3")
OUT = os.environ.get("NETWORK_OUT", "dashboards/foundation/")

NETWORKS = {
    # Same chain as Phase 2 (4221): told apart by contract address only.
    # Source: genlayerlabs/genlayer-networks bradbury-phase-3 (deployed 2026-11-24).
    "bradbury-phase3": {
        "name": "Bradbury Phase 3",
        "slug": "phase3",
        "label": "bradbury-phase3",        # carried today only by the Heartbeat monitors; no node pushes it yet (2026-11-25)
        "portal_key": "bradbury3",         # live since 2026-11-25 ~15:45 UTC
        "rpc": "https://rpc.testnet-chain.genlayer.com",
        "chain_explorer": "https://scan.testnet-chain.genlayer.com",
        "explorer": "https://scan.bradbury.genlayer.com",   # serves Phase 3 since 2026-11-25 ~14:00 UTC (was Phase 2's)
        "staking": "0xcE16862EAf10B97A0619BeBb662991fb4a52e346",
        "fees_processor": "0x0c74AC5e70E07C5E10EC8c8fC6D852F36F944Ea4",
        "genesis_block": 694191,           # found by eth_getCode bisection, 2026-11-24 17:03 UTC
        "appeal_window_s": 1800,           # the `decided` timeout; accepted -> finalized measured 1811s on 11 txs, 2026-11-25
        "appeal_window_note": "measured 1811s on this testnet), so it can read up to ~11s high",
        "boards": True,
        "public_token": "71f94ef49b8340cc8a6707aa00cd68d9",  # public share of its network board (gl-testnet-network)
        "foundation_node": "0xe04bb8b6766dd7baaeacf38a41b1338216e631b7",  # joined 2026-11-25, block 706253
        "address_manager": "0x0192C6C9482251790965B7136352B26234d81d79",
        "consensus_main": "0x0f4F0e05475723790E4a2ed0598370783C300926",
    },
    # Clarke: epoch 0 started 2026-11-26 13:05 UTC and ended 2026-12-10 13:05 UTC (epoch() went straight to 2;
    # epoch 1 has zero length, as on Phase 3; epochs are now >= 1 day). Runs alongside Phase 3, on the same
    # chain (4221). Source: genlayerlabs/genlayer-networks clarke/ (consensus v0.6.1).
    "clarke": {
        "name": "Clarke",
        "slug": "clarke",
        "label": "clarke",                 # our choice, 2026-11-26 (NETWORK_NAME=clarke)
        "label_aliases": ("clarke-phase1",),  # the StakeGen-hosted nodes report this name (5 nodes, 2026-12-25).
                                           # Same list as the portal's GRAFANA_NETWORK_LABEL_ALIASES: change both
        "portal_key": "clarke",            # exists since 2026-11-26 (answers 200 []); no Grafana label set in the portal yet
        "rpc": "https://rpc.testnet-chain.genlayer.com",
        "chain_explorer": "https://scan.testnet-chain.genlayer.com",
        "explorer": "https://scan.clarke.genlayer.com",     # live 2026-12-11 (same app and routes as Bradbury's)
        "staking": "0x711d111510Af2Bb35c3929b709677a1E9f8ffce2",
        "fees_processor": "0x7e226Fe81eF152b7eF249404a7877Be8f83FBdcF",
        "genesis_block": 713692,           # AddressManager first has code, 2026-11-26 10:28:41 UTC
        "appeal_window_s": 1800,           # accepted -> finalized measured 1811-1820s on 22 of 25 txs (outliers 1838, 1938), 2026-12-11
        "appeal_window_note": "measured 1811-1820s on this testnet), so it can read up to ~20s high",
        "joined_label": "Joined, not selectable yet",  # lists joined-but-not-selectable validators (build_network
                                           # show_joined). Was "Joined, waiting for epoch 0 to end" until epoch 0 ended
                                           # (2026-12-10 13:05 UTC)
        "roster_no_missing_rows": True,    # the portal lists joined wallets only (1 row 2026-11-26), no "missing" rows:
                                           # the not-joined panel says so instead of "every validator is on
                                           # this network". Drop when the portal adds them
        "public_token": "8ce16ef9604c446d8f78714dae6def95",  # public share of gl-testnet-network-clarke, 2026-11-26 (Ivan)
        "boards": True,                    # gl-testnet-network-clarke / gl-validator-profile-clarke, team-only, 2026-11-26
        "foundation_node": "0x80f49656ba8640f213c803a307e6924b60f64c32",  # joined 2026-11-26, block 715656
        "idleness": "0x86e53f1775BdC173468D4fA2d87154dbbB0889F2",       # reference only (emits ValidatorReceivedStrike)
        "address_manager": "0xA79dA7c238905fD0F10298cD579B0733ad1B1d0E",
        "consensus_main": "0xa44222E0beDaB12329557499ae6E555b1c9D02ee",
    },
}

REQUIRED = ("name", "slug", "label", "rpc", "chain_explorer", "staking", "fees_processor", "genesis_block")
UNAVAILABLE = "unavailable://"  # placeholder URL scheme; stub_unavailable() turns it into an empty query
SOURCE_NAMES = {"roster": "portal roster", "explorer": "GenLayer explorer"}


def profile(key):
    """The profile for `key`, or exit with the list of what is still missing."""
    if key not in NETWORKS:
        raise SystemExit(f"unknown network {key!r}; profiles: {', '.join(NETWORKS)}")
    p = dict(NETWORKS[key], key=key)
    missing = [f for f in REQUIRED if p[f] is None]
    if missing:
        raise SystemExit(f"{key}: fill these in scripts/networks.py first: {', '.join(missing)}")
    if p["explorer"] and None in (p["appeal_window_s"], p["appeal_window_note"]):
        raise SystemExit(f"{key}: an explorer is set, so appeal_window_s and appeal_window_note must be too")
    return p


def network_matcher(p):
    """The PromQL/LogQL matcher for every `network` value that means this network."""
    aliases = p.get("label_aliases", ())
    return f'network=~"{"|".join((p["label"], *aliases))}"' if aliases else f'network="{p["label"]}"'


def roster_url(p):
    return PORTAL_ROSTER + p["portal_key"] if p["portal_key"] else UNAVAILABLE + "roster"


def explorer_api(p):
    return p["explorer"] + "/api/v1" if p["explorer"] else UNAVAILABLE + "explorer"


def explorer_site(p):
    return p["explorer"] or UNAVAILABLE + "explorer-site"


def uid(base, p):
    return base if p["key"] == CURRENT else f"{base}-{p['slug']}"


def filename(base, p):
    return f"{base}.json" if p["key"] == CURRENT else f"{base}_{p['slug']}.json"


def board_links(p, base, label="{name}"):
    """Dashboard links from `p`'s board to the `base` board of every other network with live boards."""
    others = [dict(v, key=k) for k, v in NETWORKS.items() if v.get("boards") and k != p["key"]]
    return [{"title": label.format(name=q["name"]), "type": "link", "icon": "dashboard",
             "url": f"/d/{uid(base, q)}", "targetBlank": False} for q in others]


PUBLIC_BASE = "https://genlayerfoundation.grafana.net/public-dashboards/"


def public_links_markdown(p):
    """Markdown linking the public network boards of the other networks, or None.

    Public dashboards hide the dashboard link bar, so a cross-network link a public viewer can
    follow has to be a text panel, and has to target the other board's public URL (/d/<uid>
    needs a login)."""
    others = [v for k, v in NETWORKS.items() if v.get("public_token") and k != p["key"]]
    if not others:
        return None
    return "Also live: " + " · ".join(f"[{q['name']} network board]({PUBLIC_BASE}{q['public_token']})" for q in others)


def _panels(panels):
    for p in panels:
        yield p
        yield from _panels(p.get("panels", []))


def _drop_links(obj):
    """Remove every link whose url points at a site the profile does not have."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, list) and v and all(isinstance(i, dict) and "url" in i for i in v):
                obj[k] = [i for i in v if not str(i["url"]).startswith(UNAVAILABLE)]
            _drop_links(obj[k])
    elif isinstance(obj, list):
        for i in obj:
            _drop_links(i)


def stub_unavailable(dash, p, keep_jq=()):
    """Turn every Infinity query aimed at an UNAVAILABLE source into an empty inline query.

    The panel then reads "No data" (with the reason) instead of erroring, and the board keeps
    its layout, so filling the profile in later only swaps the data in. `keep_jq` names the
    variables whose jq does not read its input and must survive. Returns the missing sources.
    """
    missing = set()

    def stub(q, keep=False):
        src = q["url"][len(UNAVAILABLE):].split("/")[0]
        missing.add(src)
        jq = q["root_selector"] if keep else "[]"
        for k in [k for k in q if k not in ("datasource", "refId", "type", "parser", "format", "hide")]:
            del q[k]
        q.update(source="inline", data="[]", root_selector=jq)
        return src

    for panel in _panels(dash["panels"]):
        gone = [stub(t) for t in panel.get("targets", []) if str(t.get("url", "")).startswith(UNAVAILABLE)]
        if gone:
            why = " and ".join(SOURCE_NAMES[s] for s in sorted(set(gone)))
            if len(gone) == len(panel["targets"]):
                panel.setdefault("fieldConfig", {}).setdefault("defaults", {})["noValue"] = f"No {why} for {p['name']} yet"
            panel["description"] = f"[Incomplete: no {why} for {p['name']} yet.] " + panel.get("description", "")
    for var in dash.get("templating", {}).get("list", []):
        q = var.get("query")
        if isinstance(q, dict) and str(q.get("infinityQuery", {}).get("url", "")).startswith(UNAVAILABLE):
            stub(q["infinityQuery"], keep=var["name"] in keep_jq)
    _drop_links(dash)
    if missing:
        names = " and ".join(SOURCE_NAMES[s] for s in sorted(missing))
        for panel in _panels(dash["panels"]):
            panel["gridPos"]["y"] += 2
        dash["panels"].insert(0, {
            "id": max(x["id"] for x in _panels(dash["panels"])) + 1, "type": "text", "title": "",
            "gridPos": {"h": 2, "w": 24, "x": 0, "y": 0}, "transparent": True,
            "options": {"mode": "markdown", "content":
                        f"**{p['name']} has no {names} yet.** Panels that need it read \"No data\"; "
                        "chain and node-telemetry panels are live. Set the value in `scripts/networks.py` and regenerate."}})
    return sorted(missing)
