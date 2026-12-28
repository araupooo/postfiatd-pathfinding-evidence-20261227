#!/usr/bin/env python3
"""Synthetic decision model of postfiatd pathfinding.

Stdlib only. This model does NOT execute postfiatd and does not include
upstream code. It re-implements, in miniature, the Pathfinder search,
path-table, liquidity/quality ranking and best-path selection rules and
the RippleCalc wrapper decisions read from the pinned upstream text
(see REPORT.md for path:line anchors), and checks each rule against a
fixed expected value. Ledger contents, trust lines, order books and
flow() outcomes are inputs. Quality is modelled as a scaled in/out
ratio (lower is better), preserving the ordering of the upstream
getRate encoding except its zero special case, modelled explicitly.
"""
import hashlib
import json
import sys

MAX_COMPLETE = 1000
TABLE = {
    "pt_XRP_to_XRP": [],
    "pt_XRP_to_nonXRP": [(1, "sfd"), (3, "sfad"), (5, "sfaad"),
                         (6, "sbfd"), (8, "sbafd"), (9, "sbfad"),
                         (10, "sbafad")],
    "pt_nonXRP_to_XRP": [(1, "sxd"), (2, "saxd"), (6, "saaxd"),
                         (7, "sbxd"), (8, "sabxd"), (9, "sabaxd")],
    "pt_nonXRP_to_same": [(1, "sad"), (1, "sfd"), (4, "safd"),
                          (4, "sfad"), (5, "saad"), (5, "sbfd"),
                          (6, "sxfad"), (6, "safad"), (6, "saxfd"),
                          (6, "saxfad"), (6, "sabfd"), (7, "saaad")],
    "pt_nonXRP_to_nonXRP": [(1, "sfad"), (1, "safd"), (3, "safad"),
                            (4, "sxfd"), (5, "saxfd"), (5, "sxfad"),
                            (5, "sbfd"), (6, "saxfad"), (6, "sabfd"),
                            (7, "saafd"), (8, "saafad"), (9, "safaad")],
}
NODES = {"s": "nt_SOURCE", "a": "nt_ACCOUNTS", "b": "nt_BOOKS",
         "x": "nt_XRP_BOOK", "f": "nt_DEST_BOOK", "d": "nt_DESTINATION"}


def payment_type(src_xrp, dst_xrp, same_currency):
    if src_xrp and dst_xrp:
        return "pt_XRP_to_XRP"
    if src_xrp:
        return "pt_XRP_to_nonXRP"
    if dst_xrp:
        return "pt_nonXRP_to_XRP"
    return "pt_nonXRP_to_same" if same_currency else "pt_nonXRP_to_nonXRP"


def find_paths_gate(dst=100, src="A", dst_acct="B", eff="B", same_cur=False,
                    ledger=True, src_exists=True, eff_exists=True,
                    dst_exists=True, dst_xrp=False, reserve=10):
    """Early-return decision of findPaths; 'proceed' reaches the table."""
    if dst == 0:
        return False
    if src == dst_acct and dst_acct == eff and same_cur:
        return False
    if src == eff and same_cur:
        return True
    if not ledger:
        return False
    if not src_exists:
        return False
    if eff != dst_acct and not eff_exists:
        return False
    if not dst_exists:
        if not dst_xrp:
            return False
        if dst < reserve:
            return False
    return "proceed"


def search(ptype, level, complete_after=(), callback=True):
    """Paths tried at a search level; stops on callback or >1000 complete."""
    tried = []
    for i, (cost, path) in enumerate(TABLE[ptype]):
        if not callback:
            return (False, tried)
        if cost <= level:
            tried.append(path)
            done = complete_after[i] if i < len(complete_after) else 0
            if done > MAX_COMPLETE:
                break
    return (True, tried)


def smallest_useful(amount, max_paths):
    return amount / (max_paths + 2)


def quality(amount_out, amount_in):
    """Scaled in/out; zero out (or overflow) is 0 upstream, lower better."""
    if amount_out == 0:
        return 0
    return amount_in * 1000000 // amount_out


def path_liquidity(first, second=None, convert_all=False, exception=False):
    """first/second: (result, actual_in, actual_out) rippleCalculate inputs."""
    if exception:
        return ("tefEXCEPTION", None, None)
    if first[0] != "tesSUCCESS":
        return (first[0], None, None)
    q = quality(first[2], first[1])
    amount = first[2]
    if not convert_all and second and second[0] == "tesSUCCESS":
        amount += second[2]
    return ("tesSUCCESS", amount, q)


def rank(paths, convert_all=False):
    """paths: (quality, length, liquidity, index, result); drops failures
    and empty paths (length 0), sorts quality asc (unless convert_all),
    liquidity desc, length asc, index desc."""
    kept = [(q, ln, liq, i) for (q, ln, liq, i, r) in paths
            if ln > 0 and r == "tesSUCCESS"]
    if convert_all:
        kept.sort(key=lambda p: (-p[2], p[1], -p[3]))
    else:
        kept.sort(key=lambda p: (p[0], -p[2], p[1], -p[3]))
    return [p[3] for p in kept]


def min_dst_amount(dst, max_paths, convert_all):
    return "largest" if convert_all else smallest_useful(dst, max_paths)


def best_paths(main, extra, max_paths, remaining, dst_amount,
               issuer_is_sender=True):
    """main/extra: ranked (quality, liquidity, index, starts_ok, is_default).
    Returns (selected indices with source tag, full_liquidity tag or None,
    remaining). Last slot must fill remaining; a later path covering the
    whole dst_amount becomes the full-liquidity path."""
    selected, full = [], None
    i = j = 0
    while i < len(main) or j < len(extra):
        if i >= len(main):
            use_main, use_extra = False, True
        elif j >= len(extra):
            use_main, use_extra = True, False
        elif extra[j][0] < main[i][0]:
            use_main, use_extra = False, True
        elif extra[j][0] > main[i][0]:
            use_main, use_extra = True, False
        elif extra[j][1] > main[i][1]:
            use_main, use_extra = False, True
        elif extra[j][1] < main[i][1]:
            use_main, use_extra = True, False
        else:
            use_main = use_extra = True
        rank_ = main[i] if use_main else extra[j]
        tag = ("main" if use_main else "extra", rank_[2])
        if use_extra:
            j += 1
        if use_main:
            i += 1
        slots = max_paths - len(selected)
        if not (slots > 0 or full is None):
            break
        if not issuer_is_sender and use_main and (rank_[4] or not rank_[3]):
            continue
        if slots > 1 or (slots > 0 and rank_[1] >= remaining):
            remaining -= rank_[1]
            selected.append(tag)
        elif slots == 0 and rank_[1] >= dst_amount and full is None:
            full = tag
    return (selected, full, remaining)


def ripple_calc(max_req, dst_req, same_currency=True, issuer_is_src=True,
                inputs=None, flow_exception=False):
    """Wrapper decisions: defaults, limitQuality, sendMax, exception."""
    if flow_exception:
        return ("tecINTERNAL", None, None, None, None)
    default_paths = True if inputs is None else inputs.get("default", True)
    partial = False if inputs is None else inputs.get("partial", False)
    limit_q = None
    if inputs and inputs.get("limit_quality") and max_req > 0:
        limit_q = (max_req, dst_req)
    if max_req >= 0 or not same_currency or not issuer_is_src:
        send_max = max_req
    else:
        send_max = None
    return ("flow", default_paths, partial, limit_q, send_max)


def no_ripple_out(path, flags):
    """path: list of (is_account, account); flags: set with no-ripple set
    for the final link. Empty or non-account end is False."""
    if not path or not path[-1][0]:
        return False
    return bool(flags)


def paths_out(cached=None, account=True, frozen=False, book_size=0,
              lines=(), auth_required=False):
    """lines: (same_currency, balance, limit_peer, auth, is_dst_peer,
    no_ripple_peer, freeze_peer). Destination peer counts +10000."""
    if cached is not None:
        return cached
    if not account:
        return 0
    if frozen:
        return 0
    count = book_size
    for (same, bal, limit, auth, is_dst, nr, frz) in lines:
        if not same:
            continue
        if bal <= 0 and (limit is None or -bal >= limit
                         or (auth_required and not auth)):
            continue
        if is_dst:
            count += 10000
        elif nr or frz:
            continue
        else:
            count += 1
    return count


CASES = []


def case(cid, stage, name, expected, observed):
    CASES.append({"id": cid, "stage": stage, "case": name,
                  "expected": repr(expected), "observed": repr(observed),
                  "pass": expected == observed})


def build():
    # Payment-type classification
    case("PT01", "payment-type", "XRP to XRP", "pt_XRP_to_XRP",
         payment_type(True, True, True))
    case("PT02", "payment-type", "XRP to non-XRP", "pt_XRP_to_nonXRP",
         payment_type(True, False, False))
    case("PT03", "payment-type", "non-XRP to XRP", "pt_nonXRP_to_XRP",
         payment_type(False, True, False))
    case("PT04", "payment-type", "non-XRP same currency",
         "pt_nonXRP_to_same", payment_type(False, False, True))
    case("PT05", "payment-type", "non-XRP cross currency",
         "pt_nonXRP_to_nonXRP", payment_type(False, False, False))

    # findPaths early returns
    case("FP01", "find-paths", "zero destination amount", False,
         find_paths_gate(dst=0))
    case("FP02", "find-paths", "same account same currency", False,
         find_paths_gate(src="B", same_cur=True))
    case("FP03", "find-paths", "source is effective dst, default may work",
         True, find_paths_gate(src="B", dst_acct="C", eff="B",
                               same_cur=True))
    case("FP04", "find-paths", "no ledger", False,
         find_paths_gate(ledger=False))
    case("FP05", "find-paths", "invalid source account", False,
         find_paths_gate(src_exists=False))
    case("FP06", "find-paths", "non-existent gateway", False,
         find_paths_gate(eff="G", eff_exists=False))
    case("FP07", "find-paths", "new account not funded in XRP", False,
         find_paths_gate(dst_exists=False, dst_xrp=False))
    case("FP08", "find-paths", "new account below reserve", False,
         find_paths_gate(dst=5, dst_exists=False, dst_xrp=True, reserve=10))
    case("FP09", "find-paths", "new account at reserve proceeds", "proceed",
         find_paths_gate(dst=10, dst_exists=False, dst_xrp=True, reserve=10))
    case("FP10", "find-paths", "search level filters costlier path types",
         (True, ["sfd", "sfad"]), search("pt_XRP_to_nonXRP", 4))
    case("FP11", "find-paths", "complete paths over 1000 stops search",
         (True, ["sfd"]), search("pt_XRP_to_nonXRP", 10, [1001]))
    case("FP12", "find-paths", "continue callback false aborts", (False, []),
         search("pt_XRP_to_nonXRP", 10, callback=False))

    # Path table
    case("TB01", "path-table", "XRP to XRP table is empty", [],
         TABLE["pt_XRP_to_XRP"])
    case("TB02", "path-table", "table sizes by payment type",
         [0, 7, 6, 12, 12], [len(v) for v in TABLE.values()])
    case("TB03", "path-table", "makePath letters to node types",
         ["nt_SOURCE", "nt_BOOKS", "nt_ACCOUNTS", "nt_DEST_BOOK",
          "nt_DESTINATION"], [NODES[c] for c in "sbafd"])
    case("TB04", "path-table", "level 0 searches nothing", (True, []),
         search("pt_nonXRP_to_nonXRP", 0))
    case("TB05", "path-table", "level 7 same-currency reaches saaad",
         "saaad", search("pt_nonXRP_to_same", 7)[1][-1])

    # Liquidity and quality
    case("LQ01", "liquidity", "smallest useful is amount/(maxPaths+2)",
         20.0, smallest_useful(100, 3))
    case("LQ02", "liquidity", "convert-all minimum is largest amount",
         "largest", min_dst_amount(100, 3, True))
    case("LQ03", "liquidity", "first calculation failure returned",
         ("tecPATH_DRY", None, None),
         path_liquidity(("tecPATH_DRY", 0, 0)))
    case("LQ04", "liquidity", "second calculation adds liquidity",
         ("tesSUCCESS", 90, 1000000),
         path_liquidity(("tesSUCCESS", 50, 50), ("tesSUCCESS", 40, 40)))
    case("LQ05", "liquidity", "second failure keeps first liquidity",
         ("tesSUCCESS", 50, 2000000),
         path_liquidity(("tesSUCCESS", 100, 50), ("tecPATH_DRY", 0, 0)))
    case("LQ06", "liquidity", "convert-all skips second calculation",
         ("tesSUCCESS", 50, 1000000),
         path_liquidity(("tesSUCCESS", 50, 50), ("tesSUCCESS", 40, 40),
                        convert_all=True))
    case("LQ07", "liquidity", "exception becomes tefEXCEPTION",
         ("tefEXCEPTION", None, None),
         path_liquidity(("tesSUCCESS", 1, 1), exception=True))

    # Ranking
    case("RK01", "ranking", "lower quality (in/out) ranks first", [1, 0],
         rank([(2000000, 2, 50, 0, "tesSUCCESS"),
               (1000000, 3, 50, 1, "tesSUCCESS")]))
    case("RK02", "ranking", "quality tie: more liquidity first", [1, 0],
         rank([(1000000, 2, 50, 0, "tesSUCCESS"),
               (1000000, 2, 80, 1, "tesSUCCESS")]))
    case("RK03", "ranking", "liquidity tie: shorter path first", [1, 0],
         rank([(1000000, 4, 50, 0, "tesSUCCESS"),
               (1000000, 2, 50, 1, "tesSUCCESS")]))
    case("RK04", "ranking", "full tie: higher index first", [1, 0],
         rank([(1000000, 2, 50, 0, "tesSUCCESS"),
               (1000000, 2, 50, 1, "tesSUCCESS")]))
    case("RK05", "ranking", "convert-all ignores quality", [0, 1],
         rank([(2000000, 2, 90, 0, "tesSUCCESS"),
               (1000000, 2, 50, 1, "tesSUCCESS")], convert_all=True))
    case("RK06", "ranking", "failed and empty paths dropped", [2],
         rank([(1000000, 2, 50, 0, "tecPATH_DRY"),
               (1000000, 0, 50, 1, "tesSUCCESS"),
               (1000000, 2, 50, 2, "tesSUCCESS")]))
    case("RK07", "ranking", "non-convert-all minimum is smallest useful",
         25.0, min_dst_amount(100, 2, False))

    # Best-path selection
    ok = lambda q, liq, i: (q, liq, i, True, False)
    case("BP01", "best-paths", "last slot must fill remaining",
         ([("main", 0), ("main", 2)], None, -10),
         best_paths([ok(1, 60, 0), ok(2, 30, 1), ok(3, 50, 2)], [],
                    2, 100, 100))
    case("BP02", "best-paths", "extra full-liquidity path recorded",
         ([("main", 0), ("main", 1)], ("main", 2), -10),
         best_paths([ok(1, 30, 0), ok(2, 30, 1), ok(3, 100, 2)], [],
                    2, 50, 100))
    case("BP03", "best-paths", "unfilled remaining reported by caller",
         ([("main", 0)], None, 40),
         best_paths([ok(1, 60, 0)], [], 3, 100, 100))
    case("BP04", "best-paths", "extra path merged by quality",
         ([("extra", 0), ("main", 0)], None, 0),
         best_paths([ok(2, 50, 0)], [ok(1, 50, 0)], 2, 100, 100))
    case("BP05", "best-paths", "equal quality and liquidity advances both",
         ([("main", 0)], None, 0),
         best_paths([ok(1, 100, 0)], [ok(1, 100, 0)], 2, 100, 100))
    case("BP06", "best-paths", "issuer constraint skips default path",
         ([("main", 1)], None, 0),
         best_paths([(1, 100, 0, True, True), ok(2, 100, 1)], [],
                    2, 100, 100, issuer_is_sender=False))
    case("BP07", "best-paths", "issuer constraint skips wrong issuer",
         ([("main", 1)], None, 0),
         best_paths([(1, 100, 0, False, False), ok(2, 100, 1)], [],
                    2, 100, 100, issuer_is_sender=False))
    case("BP08", "best-paths", "no candidates selects nothing",
         ([], None, 100), best_paths([], [], 3, 100, 100))
    case("BP09", "best-paths", "slots cap selected paths",
         ([("main", 0)], ("main", 1), 0),
         best_paths([ok(1, 50, 0), ok(2, 100, 1)], [], 1, 50, 100))

    # RippleCalc wrapper
    case("RC01", "ripple-calc", "no inputs: default paths, no partial",
         ("flow", True, False, None, 100), ripple_calc(100, 90))
    case("RC02", "ripple-calc", "limitQuality from max/dst amounts",
         ("flow", False, True, (100, 90), 100),
         ripple_calc(100, 90, inputs={"default": False, "partial": True,
                                      "limit_quality": True}))
    case("RC03", "ripple-calc", "limitQuality needs positive max",
         ("flow", True, False, None, 0),
         ripple_calc(0, 90, inputs={"limit_quality": True}))
    case("RC04", "ripple-calc", "negative max same issuer: no sendMax",
         ("flow", True, False, None, None), ripple_calc(-1, 90))
    case("RC05", "ripple-calc", "negative max cross-currency: sendMax set",
         ("flow", True, False, None, -1),
         ripple_calc(-1, 90, same_currency=False))
    case("RC06", "ripple-calc", "flow exception becomes tecINTERNAL",
         ("tecINTERNAL", None, None, None, None),
         ripple_calc(100, 90, flow_exception=True))
    case("RC07", "ripple-calc", "negative max other issuer: sendMax set",
         ("flow", True, False, None, -1),
         ripple_calc(-1, 90, issuer_is_src=False))

    # No-ripple and paths-out counting
    case("NR01", "no-ripple", "empty path has no no-ripple out", False,
         no_ripple_out([], {"flag"}))
    case("NR02", "no-ripple", "non-account end has no no-ripple out",
         False, no_ripple_out([(False, "book")], {"flag"}))
    case("NR03", "no-ripple", "account end with flag set", True,
         no_ripple_out([(True, "A"), (True, "B")], {"flag"}))
    line = lambda **kw: (kw.get("same", True), kw.get("bal", 10),
                         kw.get("limit", 100), kw.get("auth", True),
                         kw.get("dst", False), kw.get("nr", False),
                         kw.get("frz", False))
    case("GP01", "paths-out", "frozen account counts zero", 0,
         paths_out(frozen=True, book_size=5, lines=[line()]))
    case("GP02", "paths-out", "destination peer counts 10000 extra", 10001,
         paths_out(book_size=1, lines=[line(dst=True)]))
    case("GP03", "paths-out", "no-ripple and frozen peers skipped", 1,
         paths_out(lines=[line(nr=True), line(frz=True), line()]))
    case("GP04", "paths-out", "cached count returned as-is", 42,
         paths_out(cached=42, book_size=5))
    case("GP05", "paths-out", "exhausted line skipped, funded counted", 1,
         paths_out(lines=[line(bal=0, limit=None), line(bal=5)]))


def main():
    build()
    passed = sum(1 for c in CASES if c["pass"])
    canonical = json.dumps(CASES, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    for c in CASES:
        print(f"{c['id']} {c['stage']} {'PASS' if c['pass'] else 'FAIL'} "
              f"expected={c['expected']} observed={c['observed']}")
    print(f"passed {passed}/{len(CASES)}")
    print(f"digest_sha256 {digest}")
    if len(sys.argv) > 1:
        out = {"cases": CASES, "passed": passed, "total": len(CASES),
               "digest_sha256": digest,
               "model": "synthetic; does not execute postfiatd"}
        with open(sys.argv[1], "w") as f:
            json.dump(out, f, indent=2, sort_keys=True)
            f.write("\n")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
