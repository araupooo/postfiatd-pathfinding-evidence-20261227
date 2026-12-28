# Case index: pathfinding synthetic model

Passed 60/60. Digest (SHA-256, full): `6673b32143951202e8fd9354c5690446ff1c41107d4083c7490c4050ede59b02`.
Model does not execute postfiatd; see REPORT.md method and limitations.

| ID | Stage | Case | Expected | Observed | Result |
|---|---|---|---|---|---|
| PT01 | payment-type | XRP to XRP | `'pt_XRP_to_XRP'` | `'pt_XRP_to_XRP'` | PASS |
| PT02 | payment-type | XRP to non-XRP | `'pt_XRP_to_nonXRP'` | `'pt_XRP_to_nonXRP'` | PASS |
| PT03 | payment-type | non-XRP to XRP | `'pt_nonXRP_to_XRP'` | `'pt_nonXRP_to_XRP'` | PASS |
| PT04 | payment-type | non-XRP same currency | `'pt_nonXRP_to_same'` | `'pt_nonXRP_to_same'` | PASS |
| PT05 | payment-type | non-XRP cross currency | `'pt_nonXRP_to_nonXRP'` | `'pt_nonXRP_to_nonXRP'` | PASS |
| FP01 | find-paths | zero destination amount | `False` | `False` | PASS |
| FP02 | find-paths | same account same currency | `False` | `False` | PASS |
| FP03 | find-paths | source is effective dst, default may work | `True` | `True` | PASS |
| FP04 | find-paths | no ledger | `False` | `False` | PASS |
| FP05 | find-paths | invalid source account | `False` | `False` | PASS |
| FP06 | find-paths | non-existent gateway | `False` | `False` | PASS |
| FP07 | find-paths | new account not funded in XRP | `False` | `False` | PASS |
| FP08 | find-paths | new account below reserve | `False` | `False` | PASS |
| FP09 | find-paths | new account at reserve proceeds | `'proceed'` | `'proceed'` | PASS |
| FP10 | find-paths | search level filters costlier path types | `(True, ['sfd', 'sfad'])` | `(True, ['sfd', 'sfad'])` | PASS |
| FP11 | find-paths | complete paths over 1000 stops search | `(True, ['sfd'])` | `(True, ['sfd'])` | PASS |
| FP12 | find-paths | continue callback false aborts | `(False, [])` | `(False, [])` | PASS |
| TB01 | path-table | XRP to XRP table is empty | `[]` | `[]` | PASS |
| TB02 | path-table | table sizes by payment type | `[0, 7, 6, 12, 12]` | `[0, 7, 6, 12, 12]` | PASS |
| TB03 | path-table | makePath letters to node types | `['nt_SOURCE', 'nt_BOOKS', 'nt_ACCOUNTS', 'nt_DEST_BOOK', 'nt_DESTINATION']` | `['nt_SOURCE', 'nt_BOOKS', 'nt_ACCOUNTS', 'nt_DEST_BOOK', 'nt_DESTINATION']` | PASS |
| TB04 | path-table | level 0 searches nothing | `(True, [])` | `(True, [])` | PASS |
| TB05 | path-table | level 7 same-currency reaches saaad | `'saaad'` | `'saaad'` | PASS |
| LQ01 | liquidity | smallest useful is amount/(maxPaths+2) | `20.0` | `20.0` | PASS |
| LQ02 | liquidity | convert-all minimum is largest amount | `'largest'` | `'largest'` | PASS |
| LQ03 | liquidity | first calculation failure returned | `('tecPATH_DRY', None, None)` | `('tecPATH_DRY', None, None)` | PASS |
| LQ04 | liquidity | second calculation adds liquidity | `('tesSUCCESS', 90, 1000000)` | `('tesSUCCESS', 90, 1000000)` | PASS |
| LQ05 | liquidity | second failure keeps first liquidity | `('tesSUCCESS', 50, 2000000)` | `('tesSUCCESS', 50, 2000000)` | PASS |
| LQ06 | liquidity | convert-all skips second calculation | `('tesSUCCESS', 50, 1000000)` | `('tesSUCCESS', 50, 1000000)` | PASS |
| LQ07 | liquidity | exception becomes tefEXCEPTION | `('tefEXCEPTION', None, None)` | `('tefEXCEPTION', None, None)` | PASS |
| RK01 | ranking | lower quality (in/out) ranks first | `[1, 0]` | `[1, 0]` | PASS |
| RK02 | ranking | quality tie: more liquidity first | `[1, 0]` | `[1, 0]` | PASS |
| RK03 | ranking | liquidity tie: shorter path first | `[1, 0]` | `[1, 0]` | PASS |
| RK04 | ranking | full tie: higher index first | `[1, 0]` | `[1, 0]` | PASS |
| RK05 | ranking | convert-all ignores quality | `[0, 1]` | `[0, 1]` | PASS |
| RK06 | ranking | failed and empty paths dropped | `[2]` | `[2]` | PASS |
| RK07 | ranking | non-convert-all minimum is smallest useful | `25.0` | `25.0` | PASS |
| BP01 | best-paths | last slot must fill remaining | `([('main', 0), ('main', 2)], None, -10)` | `([('main', 0), ('main', 2)], None, -10)` | PASS |
| BP02 | best-paths | extra full-liquidity path recorded | `([('main', 0), ('main', 1)], ('main', 2), -10)` | `([('main', 0), ('main', 1)], ('main', 2), -10)` | PASS |
| BP03 | best-paths | unfilled remaining reported by caller | `([('main', 0)], None, 40)` | `([('main', 0)], None, 40)` | PASS |
| BP04 | best-paths | extra path merged by quality | `([('extra', 0), ('main', 0)], None, 0)` | `([('extra', 0), ('main', 0)], None, 0)` | PASS |
| BP05 | best-paths | equal quality and liquidity advances both | `([('main', 0)], None, 0)` | `([('main', 0)], None, 0)` | PASS |
| BP06 | best-paths | issuer constraint skips default path | `([('main', 1)], None, 0)` | `([('main', 1)], None, 0)` | PASS |
| BP07 | best-paths | issuer constraint skips wrong issuer | `([('main', 1)], None, 0)` | `([('main', 1)], None, 0)` | PASS |
| BP08 | best-paths | no candidates selects nothing | `([], None, 100)` | `([], None, 100)` | PASS |
| BP09 | best-paths | slots cap selected paths | `([('main', 0)], ('main', 1), 0)` | `([('main', 0)], ('main', 1), 0)` | PASS |
| RC01 | ripple-calc | no inputs: default paths, no partial | `('flow', True, False, None, 100)` | `('flow', True, False, None, 100)` | PASS |
| RC02 | ripple-calc | limitQuality from max/dst amounts | `('flow', False, True, (100, 90), 100)` | `('flow', False, True, (100, 90), 100)` | PASS |
| RC03 | ripple-calc | limitQuality needs positive max | `('flow', True, False, None, 0)` | `('flow', True, False, None, 0)` | PASS |
| RC04 | ripple-calc | negative max same issuer: no sendMax | `('flow', True, False, None, None)` | `('flow', True, False, None, None)` | PASS |
| RC05 | ripple-calc | negative max cross-currency: sendMax set | `('flow', True, False, None, -1)` | `('flow', True, False, None, -1)` | PASS |
| RC06 | ripple-calc | flow exception becomes tecINTERNAL | `('tecINTERNAL', None, None, None, None)` | `('tecINTERNAL', None, None, None, None)` | PASS |
| RC07 | ripple-calc | negative max other issuer: sendMax set | `('flow', True, False, None, -1)` | `('flow', True, False, None, -1)` | PASS |
| NR01 | no-ripple | empty path has no no-ripple out | `False` | `False` | PASS |
| NR02 | no-ripple | non-account end has no no-ripple out | `False` | `False` | PASS |
| NR03 | no-ripple | account end with flag set | `True` | `True` | PASS |
| GP01 | paths-out | frozen account counts zero | `0` | `0` | PASS |
| GP02 | paths-out | destination peer counts 10000 extra | `10001` | `10001` | PASS |
| GP03 | paths-out | no-ripple and frozen peers skipped | `1` | `1` | PASS |
| GP04 | paths-out | cached count returned as-is | `42` | `42` | PASS |
| GP05 | paths-out | exhausted line skipped, funded counted | `1` | `1` | PASS |
