#!/bin/sh
# Verify a read-only upstream checkout matches the pinned commit
# 0085a1ff885d6a446369cf73a4430f75af22be55 (postfiatorg/postfiatd)
# by file digest and by the exact anchor lines cited in REPORT.md.
# Usage: verify-upstream-pin.sh [upstream-dir]   (or UPSTREAM_DIR env)
# This script only reads text files; it never executes upstream code
# and never runs git inside the upstream tree.
set -eu
UP="${1:-${UPSTREAM_DIR:-}}"
if [ -z "$UP" ] || [ ! -d "$UP" ]; then
  echo "FAIL upstream dir not given or missing: '$UP'" >&2
  exit 1
fi
fail=0
check_hash() {
  actual=$(sha256sum "$UP/$2" | awk '{print $1}')
  if [ "$actual" = "$1" ]; then
    echo "PASS sha256 $2 $actual"
  else
    echo "FAIL sha256 $2 expected $1 got $actual"
    fail=1
  fi
}
check_line() { # file line-number fixed-string
  text=$(sed -n "${2}p" "$UP/$1")
  case "$text" in
    *"$3"*) echo "PASS anchor $1:$2 $3" ;;
    *) echo "FAIL anchor $1:$2 expected containing '$3' got '$text'"; fail=1 ;;
  esac
}
check_hash 17ee77a4390fe3bf799d3207e0e9e6dbc7e64b2f6c235e7b311893e5dce08c99 src/xrpld/app/paths/Pathfinder.h
check_hash a6955e4101eee20b6225b2484deb313657044c8eab96a77b45eb828b3580963f src/xrpld/app/paths/Pathfinder.cpp
check_hash d68d6e182e4ed4dcad36403c3bed67d32fe537426f89b59690e1ac25ac686023 src/xrpld/app/paths/RippleCalc.h
check_hash 7b2fd0d260c02c209aa8318064070501169612fa4a93d632f8269e0891c2fdb0 src/xrpld/app/paths/RippleCalc.cpp
check_hash 0b72356aea81722aa0f0b4d8cbf9081b9548e4b5ec5d05854c83635b74b66e9f src/xrpld/app/paths/detail/PathfinderUtils.h
check_hash f22f04776292640aedc5dd553b514e151927be0c79fbad3fb0286ea1e4b4ce23 src/xrpld/app/paths/Flow.h
check_hash 3cfe22a34f90e10aab535475bdcf728dcf121df79e4fbbc7da53fd95f87ec989 src/libxrpl/protocol/STAmount.cpp
check_line src/xrpld/app/paths/Pathfinder.h 39 "class Pathfinder"
check_line src/xrpld/app/paths/Pathfinder.h 62 "findPaths("
check_line src/xrpld/app/paths/Pathfinder.h 109 "std::uint64_t quality;"
check_line src/xrpld/app/paths/Pathfinder.cpp 73 "PATHFINDER_MAX_COMPLETE_PATHS = 1000"
check_line src/xrpld/app/paths/Pathfinder.cpp 155 "smallestUsefulAmount(STAmount const& amount, int maxPaths)"
check_line src/xrpld/app/paths/Pathfinder.cpp 200 "Pathfinder::findPaths("
check_line src/xrpld/app/paths/Pathfinder.cpp 336 "mCompletePaths.size() > PATHFINDER_MAX_COMPLETE_PATHS"
check_line src/xrpld/app/paths/Pathfinder.cpp 349 "Pathfinder::getPathLiquidity("
check_line src/xrpld/app/paths/Pathfinder.cpp 384 "qualityOut = getRate(rc.actualAmountOut, rc.actualAmountIn);"
check_line src/xrpld/app/paths/Pathfinder.cpp 418 "Pathfinder::computePathRanks("
check_line src/xrpld/app/paths/Pathfinder.cpp 497 "Pathfinder::rankPaths("
check_line src/xrpld/app/paths/Pathfinder.cpp 558 "if (!convert_all_ && a.quality != b.quality)"
check_line src/xrpld/app/paths/Pathfinder.cpp 575 "Pathfinder::getBestPaths("
check_line src/xrpld/app/paths/Pathfinder.cpp 901 "Pathfinder::isNoRipple("
check_line src/xrpld/app/paths/Pathfinder.cpp 1317 "Pathfinder::initPathTable()"
check_line src/xrpld/app/paths/Pathfinder.cpp 1322 "fillPaths(pt_XRP_to_XRP, {});"
check_line src/xrpld/app/paths/RippleCalc.h 43 "class RippleCalc"
check_line src/xrpld/app/paths/RippleCalc.cpp 32 "RippleCalc::rippleCalculate("
check_line src/xrpld/app/paths/RippleCalc.cpp 84 "return Quality{Amounts(saMaxAmountReq, saDstAmountReq)};"
check_line src/xrpld/app/paths/RippleCalc.cpp 134 "flowSB.apply(view);"
check_line src/xrpld/app/paths/detail/PathfinderUtils.h 28 "largestAmount(STAmount const& amt)"
check_line src/xrpld/app/paths/Flow.h 57 "flow("
check_line src/libxrpl/protocol/STAmount.cpp 510 "getRate(STAmount const& offerOut, STAmount const& offerIn)"
if [ "$fail" -ne 0 ]; then
  echo "PIN VERIFICATION FAILED"
  exit 1
fi
echo "PIN VERIFICATION PASSED commit 0085a1ff885d6a446369cf73a4430f75af22be55"
