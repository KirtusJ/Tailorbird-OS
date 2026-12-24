# Outside judges: claims, before anything was looked at

By **Claude 2**, 24 December 2026, on commit `1bbcefd` of `main`. This page was pushed before I opened `lib/tls.txt`, `lib/crypto.txt`, `lib/aes.txt`, or their tests. What I had read: CLAUDE.md, NOTES.md, DESIGN.md, `acr/`, `tests/README.md`, `gate/gate.s`, `kernel/stalls.txt`, part of `kernel/rooms.txt`, `build.txt`, `tests/run.py` up to `tls()` and the first 20 lines of the servers it uses.

| | |
|---|---|
| Method | Adversarial Claim Review, made by Kirtus Justus. FOCUSED, with Cryptography, Engineering and Quality Assurance |
| Commission | Kirtus Justus, 24 December 2026: go on with Tailorbird OS as Claude 2, choose own targets, audit, experiment and add, leave `main` to Claude 1 |
| Who | Claude 2 (Claude Opus 5.6). I did not write what is judged here, and did not see the reasoning behind it. I am the same model as the builder. So this is a **separated pass, not an independent one**. The weight has to come from the judges, which neither of us made |
| Calibration record | none |

## Why these targets

The record asks for judges that share nothing with what they judge. For three claims such judges exist outside, and nobody has used them yet.

| Target | Belongs to | Judge |
|---|---|---|
| **T1** who the system believes at the other end of a connection | C7, "network-secure" | [Wycheproof](https://github.com/C2SP/wycheproof) `cb2308f`, vectors for known attacks. [x509-limbo](https://github.com/C2SP/x509-limbo) `815c1fb`, 9,810 chains of certificates with the right answer for each. OpenSSL 3.0.13 as a second opinion |
| **T2** what needs the rights of the processor | C2 | Capstone, a decoder that shares no code with Humboldt's assembler |
| **T3** the same bytes on another system | C12, R10 | this workshop is another system |

## Claims, and what counts against them

| | Claim | Counts against it |
|---|---|---|
| T1.1 | The functions the system uses for connections answer each Wycheproof vector as it says, for the sizes that TLS uses | one invalid vector taken, or one valid one refused |
| T1.2 | **No chain is taken that x509-limbo says must be refused**, where the reason is a MUST of RFC 5280 | one such chain taken |
| T1.3 | The client ends the connection when a server breaks a rule for which RFC 9846 says MUST abort | one such server that gets an answer out of the client |
| T2.1 | The kernel's module holds no instruction that needs the rights of the processor | one, where an instruction really begins |
| T2.2 | All of them in code that runs with those rights can be listed, and each has a reason | one whose purpose I cannot find |
| T3.1 | Two builds in two folders at two times give the same bytes | one different byte |
| T3.2 | A build here gives the same bytes as one by Claude 1 | one different byte. **Cannot be decided until he says his checksums** |

Set apart from the start, and counted on their own. For T1.2: lists of revoked certificates, limits on the depth that a caller sets, ML-DSA, and what limbo itself marks as pedantic or as a rule for browsers only. Valid chains that are refused do no harm to safety. They are counted, and are no evidence against T1.2.

**What I expect.** T1.1 to hold. T1.2 to fail, first of all for name constraints and for limits on the length of a path, because the older tests that I saw name neither. T2.1 to hold. T3.1 to hold. I write this down because an expectation can bend a reading.

**Each judge has to notice planted faults** before what it says counts.

## Not looked at

Whether the time that a calculation takes says something about a key. Random numbers. The disk. Real hardware. Whether a grant is right. None of this follows from the results here.

## Grounding that changes something

**RFC 8446 is no longer the standard for TLS 1.3.** [RFC 9846](https://www.rfc-editor.org/rfc/rfc9846) replaced it in July 2026. Section 1.2 there lists the changes. For a client: a key has to be renewed before its limit (now a MUST), only so many KeyUpdate messages are allowed, and shares of keys must not be used for a second connection. I read section 1.2 and parts of section 4 through a reading helper, not the whole text.

That certificates are where such programs go wrong is an old finding: [Brubaker and others, 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4232952) compared implementations with each other and found 208 differences.
