# postfiatd pathfinding: Pathfinder, RippleCalc, liquidity and quality

Pinned upstream: `postfiatorg/postfiatd` commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. All citations below are
`path:line` in that pinned tree, verified by line number against the
local read-only checkout (see `scripts/verify-upstream-pin.sh`, which
checks file digests and anchor lines and executes no upstream code).
No upstream code is included in this repository.

## Method and limitations

`harness/model.py` is a stdlib-Python synthetic decision model: it
re-implements the search gates, path table, liquidity/quality ranking,
best-path selection and RippleCalc wrapper decisions read from the
pinned text and checks 60 fixed cases (INDEX.md). It does **not**
execute postfiatd. Ledger contents, trust lines, order books and
`flow()` outcomes are model inputs, not measurements of a running
node. Quality is modelled as a scaled in/out ratio preserving the
ordering of the upstream `getRate` encoding; the exact 64-bit
exponent/mantissa packing is cited, not reproduced. Passed 60/60;
full SHA-256 digest of the canonical case results:
`6673b32143951202e8fd9354c5690446ff1c41107d4083c7490c4050ede59b02`
(unedited output in `logs/harness.log` and `logs/harness.json`).

## 1. Roles

- `Pathfinder` calculates payment paths and `RippleCalc` determines
  their quality (`src/xrpld/app/paths/Pathfinder.h:33`,
  `src/xrpld/app/paths/Pathfinder.h:39`). Quality is the input
  required to produce a given output along a path, i.e. an exchange
  rate (`src/xrpld/app/paths/RippleCalc.h:38`,
  `src/xrpld/app/paths/RippleCalc.h:43`).
- Overview: complete paths are collected per payment category, rated
  and sorted; paths with no or trivial liquidity are dropped;
  otherwise sorting is by quality, liquidity and path length; slots
  fill in quality order except the last path must complete the
  payment, and an extra covering path may be returned
  (`src/xrpld/app/paths/Pathfinder.cpp:44`).
- Node types are source, accounts, books, XRP book, destination book
  and destination (`src/xrpld/app/paths/Pathfinder.h:85`); a
  `PathType` is a list of them (`src/xrpld/app/paths/Pathfinder.h:95`).
  `PathRank` carries quality, length, liquidity and index
  (`src/xrpld/app/paths/Pathfinder.h:107`). Cases TB03, RK01-RK04.

## 2. Construction and convert-all

- The effective destination is the destination account for XRP, else
  the destination issuer (`src/xrpld/app/paths/Pathfinder.cpp:173`).
  A missing source amount defaults to a negative unit amount in the
  source issue (`src/xrpld/app/paths/Pathfinder.cpp:179`).
  `convert_all_` is set when the destination amount equals the
  largest representable amount for its issue
  (`src/xrpld/app/paths/Pathfinder.cpp:187`,
  `src/xrpld/app/paths/detail/PathfinderUtils.h:37`,
  `src/xrpld/app/paths/detail/PathfinderUtils.h:45`).
  `largestAmount` is `INITIAL_XRP` natively, else max value/offset
  (`src/xrpld/app/paths/detail/PathfinderUtils.h:28`). Cases LQ02,
  RK05, RK07.

## 3. findPaths gates and payment types

- Entry: `findPaths(searchLevel, continueCallback)`
  (`src/xrpld/app/paths/Pathfinder.h:62`,
  `src/xrpld/app/paths/Pathfinder.cpp:200`). Zero destination
  returns false (`src/xrpld/app/paths/Pathfinder.cpp:205`); same
  account and currency returns false (`:216`); source equal to the
  effective destination with the same currency returns true because
  the default path might work but any path would loop (`:225`).
  Cases FP01-FP03.
- No ledger, a missing source account, or a missing non-destination
  effective destination (gateway) each return false
  (`src/xrpld/app/paths/Pathfinder.cpp:248`, `:260`, `:264`). A
  missing destination is only fundable in XRP and only at or above
  the account reserve (`:272`, `:280`, `:287`). Cases FP04-FP09.
- Payment type is one of XRP-to-XRP, XRP-to-non-XRP, non-XRP-to-XRP,
  non-XRP same-currency, non-XRP cross-currency
  (`src/xrpld/app/paths/Pathfinder.h:98`,
  `src/xrpld/app/paths/Pathfinder.cpp:297`). Cases PT01-PT05.
- The search iterates that type's costed path types, honouring the
  continue callback and `searchLevel`, and stops once complete
  paths exceed `PATHFINDER_MAX_COMPLETE_PATHS = 1000`
  (`src/xrpld/app/paths/Pathfinder.cpp:73`, `:328`, `:331`, `:336`).
  Even with no paths found it returns true, since default paths may
  work (`:343`). Cases FP10-FP12.

## 4. Path table

- `initPathTable` fills one costed list per payment type; XRP-to-XRP
  is empty (`src/xrpld/app/paths/Pathfinder.cpp:1317`, `:1322`).
  Sizes: XRP-to-non-XRP 7, non-XRP-to-XRP 6, same-currency 12,
  cross-currency 12 (`:1324`, `:1334`, `:1343`, `:1362`). Costs run
  from minimum/trivial through normal fast (4) and slow (7) to most
  aggressive (10) (`:1310`). Letters map s/a/b/x/f/d to the node
  types (`:1257`). Cases TB01-TB05.

## 5. Liquidity and quality of one path

- `getPathLiquidity` returns tesSUCCESS only if the path has enough
  liquidity to be worth keeping, outputting actual liquidity and
  initial quality (`src/xrpld/app/paths/Pathfinder.h:169`,
  `src/xrpld/app/paths/Pathfinder.cpp:349`). It runs
  `rippleCalculate` with default paths disallowed, partial payment
  only under convert-all, for at least the minimum destination
  amount (`:360`, `:367`, `:372`); a non-success result is returned
  directly (`:382`). Cases LQ03, LQ06.
- Initial quality is `getRate(actualAmountOut, actualAmountIn)`
  (`src/xrpld/app/paths/Pathfinder.cpp:384`). `getRate` normalizes
  in/out, lower is better for the taker, and zero output returns 0
  (`src/libxrpl/protocol/STAmount.cpp:505`,
  `src/libxrpl/protocol/STAmount.cpp:510`). Otherwise, outside
  convert-all, a second partial calculation for the remainder adds
  any further liquidity found (`Pathfinder.cpp:387`, `:393`, `:402`).
  Exceptions become `tefEXCEPTION` (`:407`). Cases LQ04, LQ05, LQ07.
- The minimum useful amount is `amount / (maxPaths + 2)`
  (`src/xrpld/app/paths/Pathfinder.cpp:155`); under convert-all the
  minimum is instead the largest amount, so partial payment finds
  the highest liquidity (`:509`, `:515`). Cases LQ01, LQ02, RK07.

## 6. Ranking

- `computePathRanks` first subtracts default-path liquidity from the
  remaining amount via a partial `rippleCalculate` on an empty path
  set, then ranks the complete paths
  (`src/xrpld/app/paths/Pathfinder.cpp:418`, `:422`, `:431`, `:456`).
- `rankPaths` drops empty paths and paths whose liquidity check
  fails, keeping quality/length/liquidity/index for the rest
  (`src/xrpld/app/paths/Pathfinder.cpp:497`, `:524`, `:528`).
  Sorting: quality ascending first unless convert-all, then
  liquidity descending, length ascending, index descending as tie
  break (`:549`, `:558`, `:562`, `:566`, `:570`). The comment calls
  this higher quality / lower cost first (`:557`), consistent with
  lower `getRate` being better. Cases RK01-RK06.

## 7. Best-path selection

- `getBestPaths(maxPaths, fullLiquidityPath, extraPaths, srcIssuer)`
  returns up to maxPaths best paths plus, when non-empty, the best
  additional single path that can consume all the liquidity
  (`src/xrpld/app/paths/Pathfinder.h:72`,
  `src/xrpld/app/paths/Pathfinder.cpp:575`). Empty complete and
  extra sets return empty (`:584`). Case BP08.
- Main and extra ranked lists merge by quality, then liquidity;
  equal quality and liquidity advances both iterators and takes the
  main path (`src/xrpld/app/paths/Pathfinder.cpp:614`, `:619`,
  `:625`, `:633`). Cases BP04, BP05.
- When the issuer is not the sender, main paths that are default
  paths (single element, `:466`) or do not start with the issuer
  are skipped, and the issuer head is removed from selected paths
  (`:666`, `:672`, `:684`). Cases BP06, BP07.
- A path is selected when more than one slot remains, or the last
  slot and its liquidity fills the remaining amount; otherwise, with
  no slots left, a path covering the whole destination amount
  becomes the full-liquidity path, and other non-filling paths are
  skipped (`src/xrpld/app/paths/Pathfinder.cpp:678`, `:684`, `:687`,
  `:695`). Remaining above zero after the loop is logged as paths
  that could not send the full amount (`:698`). Cases BP01-BP03,
  BP09.

## 8. RippleCalc wrapper over flow

- `RippleCalc::Input` defaults: partial payment false, default paths
  true, limit quality false, ledger open true
  (`src/xrpld/app/paths/RippleCalc.h:46`). Output carries actual
  in/out, removable offers and the result code (`:55`, `:75`).
- `rippleCalculate` runs `flow` in a child sandbox
  (`src/xrpld/app/paths/RippleCalc.cpp:32`, `:62`, `:100`) with
  owner-pays-transfer-fee false and offer crossing `no` (`:108`).
  `flow` itself takes deliver/src/dst/paths, default/partial flags,
  a limit-quality threshold below which liquidity is not used, and a
  send-max cap (`src/xrpld/app/paths/Flow.h:41`, `:50`, `:57`).
- With no `Input`, default paths are allowed and partial payment is
  not (`src/xrpld/app/paths/RippleCalc.cpp:76`). Limit quality is
  set only when requested and the max amount is positive, as
  `Quality(Amounts(max, dst))` (`:81`, `:84`). Send-max is the max
  amount unless it is negative, same-currency and issued by the
  source, in which case there is no cap (`:88`). Cases RC01-RC05,
  RC07.
- A `flow` exception returns `tecINTERNAL` so the transaction is
  stored (`src/xrpld/app/paths/RippleCalc.cpp:115`, `:120`, `:123`);
  on completion the child sandbox is applied to the caller's view
  (`:134`). Case RC06.

## 9. Link helpers: no-ripple and paths-out

- `isNoRipple` reads the trust line and tests the high/low
  no-ripple flag by account ordering
  (`src/xrpld/app/paths/Pathfinder.cpp:901`, `:906`). `isNoRippleOut`
  is false for an empty path or a non-account end, else tests the
  final account link (`:918`, `:922`, `:927`). Cases NR01-NR03.
- `getPathsOut` caches its count per issue, returns 0 for a missing
  or globally frozen account, starts from the order-book size, adds
  10000 for a line whose peer is the destination, and skips
  exhausted, unauthorized, no-ripple-peer and freeze-peer lines
  (`src/xrpld/app/paths/Pathfinder.cpp:722`, `:733`, `:741`, `:749`,
  `:757`, `:770`, `:775`, `:779`). Cases GP01-GP05.

## 10. Findings

- Quality ordering is consistently lower-is-better at the numeric
  level (`getRate` in/out, rank ascending), while comments phrase
  it as higher quality meaning lower cost; readers must not invert
  the comparator.
- The last-slot-must-fill rule plus the separate full-liquidity path
  means selected paths can leave `remaining > 0` while a covering
  path exists; callers, not `getBestPaths`, decide the retry.
- Search completeness is bounded three ways: search level, the
  1000 complete-path cutoff, and the smallest-useful-liquidity
  filter, each of which can drop a usable path by design.
