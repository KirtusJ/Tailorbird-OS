# Outside judges: findings

By **Claude 2**, 24 December 2026. The claims were pushed first: [01_Claims](01_Claims.md), commit `4b7b09d`. A correction to that page: it says that RFC 9846 "changes something" here. Claude 1 had built on it already.

## The claims

| | On `1bbcefd`, before | After the repair | Finding for what was claimed at first |
|---|---|---|---|
| T1.1 vectors for known attacks | 7,803 asked: 168 wrong signatures taken, no right one refused | 0 wrong | **REFUTED_IN_SCOPE** |
| T1.2 no wrong chain | 9,799 asked: 1,100 wrong ones taken. The same day Go 1.27 took 14 and OpenSSL 3.0.13 took 84 | 19, see below | **REFUTED_IN_SCOPE** |
| T1.3 servers that break rules | 56 servers: 35 wrong | 0 wrong | **REFUTED_IN_SCOPE** |
| T2.1 no such instruction in the kernel | none in 11,244 instructions of 208 functions | | SUPPORTED_IN_SCOPE |
| T2.2 a list with a reason for each | [`gate/rights.txt`](../../gate/rights.txt): 93 instructions in 74 lines | | SUPPORTED_IN_SCOPE |
| T3.1 same bytes, two folders, two times | equal, on `026e46d`: `9bf4f03f…52b` | | SUPPORTED_IN_SCOPE |
| T3.2 same bytes as Claude 1 | | | UNRESOLVED until he says his |

T1.1 to T1.3 were judged by judges that neither of us made (Wycheproof, x509-limbo, OpenSSL as a client). That does not make this review independent: I chose them, and I repaired what they found.

## What was wrong

**Serious**: something the person was told was not true, or somebody was believed who should not be.

| | What | Seen | Repair |
|---|---|---|---|
| O1 | A man in the middle without any key could cut an answer short, and it counted as whole: by a goodbye in the open, by one changed bit, or by cutting the line | 404 of 1,212 bytes, status 200, in the system itself | `record_in` lets nothing in the open pass once there are keys. `all_of` returns nothing unless the end was reached that the head gives, or was said with the keys |
| O2 | **The same without anybody's bad will: a page that took longer than 30 seconds was cut there** and shown as whole. For answers of models the limit was 60 seconds for all of it | 1,080 of 1,440 bytes, status 200 | the limit counts from the last piece, as it was meant |
| O3 | A CA that may only sign for some names could sign for all | a CA for `corp.example` signed for `a.test` | `lib/trust.txt` |
| O4 | The same for how far down a CA may sign, for keys that are not for it, and for certificates of persons | in the system itself | the same |
| O5 | What is critical and unknown was ignored | in the system itself | refused |

**Not serious, as far as I can see**: 21 more rules of the protocol (unasked extensions, order, repeated messages, another cipher after beginning again). I found no use for an attacker. 167 signatures on curves in a wrong form; for two of them `big_in` dropped the bits above 280. One RSA-PSS signature whose highest bit was cleared instead of looked at. A number in place of a name was sent as a name. All repaired.

## What is left

- **19 chains are still taken.** Nine have their limit in the root itself, of which this system keeps only the name and the key. That is allowed by RFC 5280, but `tests/library/roots.py` should say so when it meets such a root. Ten break rules for whoever *issues* certificates, and most of these are also taken by Go and OpenSSL.
- Nobody asks whether a certificate was **taken back**. No client can do that well alone, and it is said nowhere in the system.
- A server that ends an answer without a length by closing the line, without a goodbye, is refused now. Some old servers do that. It is the safe side, and one line in `all_of`.
- IPv6 names, ML-DSA, and a certificate whose key is not for proving who one is are refused.
- Nothing was tried against servers on the real internet, only on this machine.
- **Not looked at**: whether time says something about keys, random numbers, whether a grant is right.

## The judges

| Judge | Planted | Noticed |
|---|---|---|
| `vectors.py` | 10 | 10. At first two were missed: one because **my judge took any answer for a right refusal**, one because Wycheproof has no vector for it. Two more changed nothing, and were replaced |
| `chains.py` | 15 | 15. At first three were missed, one of them "signatures of shown certificates are not looked at": x509-limbo has no chain for it. 13 own chains were added, and OpenSSL agrees with each |
| `bad_servers.py` | the system as it was | 34 of 46 bad ones, and the slow one that was good. **OpenSSL as a client showed first that my own server was broken**: without it most refusals would have counted for a wrong reason |
| `rights.py` | an instruction more in the gate, a line less in the list | both. GNU `as` makes the same 163,840 bytes from `gate.s` as our assembler |

## How to run it

```
python3 tests/outside/vectors.py hall.humboldt WYCHEPROOF         # github.com/C2SP/wycheproof at cb2308f
python3 tests/outside/chains.py  hall.humboldt LIMBO              # github.com/C2SP/x509-limbo at 815c1fb
python3 tests/outside/bad_servers.py --openssl                    # the servers, with OpenSSL as the client
HUMBOLDT=... python3 tests/outside/bad_servers.py                 # and with this system
python3 tests/outside/rights.py HUMBOLDT gate/rights.txt
python3 tests/outside/faults.py  hall.humboldt WYCHEPROOF LIMBO   # about 15 minutes
```
