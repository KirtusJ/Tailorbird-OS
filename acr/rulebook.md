# What the method asks of this system

A working summary of the seven specifications of Adversarial Claim Review 1.0, in our own words, made by a helper on 24 December 2026. The method and its texts are Kirtus Justus'. Where this page and a specification differ, the specification counts.

For Claude 1. Written 24 December 2026 by a reading helper, from the ACR 1.0 packet in [KirtusJ/scarlett](https://github.com/KirtusJ/scarlett/tree/main/distributions/personal/method). I read all seven Specifications, the three Core attachments and the Known Limitations in full. I recomputed the digests: the files match the packet's own catalog and Core descriptor.

How to use it: "must" means the protocol demands it. "Suggestion" and the right-hand columns are mine. Core 15.5 forbids a summary from being the only carrier of a controlling condition. So open the cited section before an act that depends on it. Plain numbers are Core sections. RC is Record_Contracts, CI is Command_Interface, MC is Methods_Catalog.

## 1. What a construction review must contain (Core)

**Before anything: adoption.** The record must say that Kirtus adopted ACR directly, and that helpers received the instruction passed on (15.1). It must name the exact components (1.1, RC2). The Core descriptor digest is `9f5998dd75e921afe490687783787847916428f7ee7bcea410a88dad04646fb0`; module digests are in `REFERENCE/Module_Catalog.csv`. A module counts only when selected. Kirtus' instruction names all six; record that you read it as selecting them (14.1). The packet is proprietary (Known Limitations). Refer to it by digest; do not ship its text in the image or repository unless Kirtus decides so.

**One record is enough (1.3).** Four portions: subject and question; mandate and limits; working basis; result. No separate forms are needed. The record must never replace the product (2.5).

**Profile (1.2).** FOCUSED is the default and needs G1, G5 and G6. FULL needs all six gates in order. Kirtus' stage order touches all six, so use FULL for the whole system. Components stay ordinary tasks unless one truly needs its own child review (2.3).

**Target Record (2.1, 2.2).** Exactly one per review. It binds:
- the exact subject version. For construction this may be a versioned brief plus the permitted output space;
- the whole and its boundary, the selected parts, and the exclusions;
- each Claim and where it came from: the commission, the Target's own text, or the reviewer. Never pin on the Target a claim that it disclaims.

**Charter (2.1, 3.2, RC2).** Must be settled before the session becomes ACTIVE. It holds: components and profile; Target and Claims; criteria; Director; assignments; real authority; inputs; resource limits; protections; exposure; completion conditions. Kirtus is Director and principal. You may hold several duties, but you must disclose the overlap (3.1).

**Construction brief (10.2).** Output, constraints, acceptance criteria, allowed tools, resources, and who assesses.

**Opening account (2.5).** Written first: aim, requested deliverables, intended user, limits, and expected finding. NO_DIRECTIONAL_EXPECTATION is allowed. A missed expectation never permits softer criteria.

**Gates (6.1)**

| Gate | Commits to |
| --- | --- |
| G1 Grounding | Commission, Target, Claims with origin, scope, criteria, authority, resources, access, first evidence, restrictions |
| G2 Faithful Case | The strongest honest case, or the reading of the brief, with assumptions, gaps and changes |
| G3 Challenge Map | Material objections, other readings, checks that can tell cases apart, first-pass coverage |
| G4 Examination and Construction | The building, replies, counterchecks; every material challenge resolved or recorded open |
| G5 Checking and Judgment | Executed checks mapped to criteria, coverage, a scoped finding on a current basis |
| G6 Findings and Release | The real deliverable compared with the assignment, closing account, limits, release authority |

**Where the gate order and Kirtus' stage order differ**

1. Grounding is G1, but G1 is wider than outside sources. It also needs scope, criteria and authority.
2. Steelman is G2.
3. "Strawman" is not a protocol term. Use the stage for weak readings and easy objections. Mark them as reviewer-made (2.1), answer them, and give them no weight. The serious objections of the "proposed demolition" are also listed here, because G3 wants them before the work of G4.
4. Proposed demolition is the attack part of G4. Construction is also G4, though the stage order does not name it.
5. The real conflict is at the end. The protocol checks (G5) and then releases findings (G6). Kirtus writes findings and limitations first and does final checks after.

Solution: stages may overlap, commitments may not (6.2). In stage 5, write the findings as *proposed* findings, with all check results so far. In stage 6, freeze the image, rerun every decisive check on those exact bytes, then commit G5, then G6. If a final check changes anything, raise the control revision, step back before the earliest affected gate, and reassess (6.1). Both orders then hold.

**Finding labels (5.2), exact spelling**

- SUPPORTED_IN_SCOPE: requirements met, critical premises and defeaters resolved.
- CONDITIONAL: rests on a critical premise that is only assumed. It takes precedence over support.
- REFUTED_IN_SCOPE: checked contrary evidence meets the original criterion. Missing support is not refutation.
- NOT_IDENTIFIED_IN_SCOPE: needs a checked witness that the information cannot decide.
- DISPUTED, UNRESOLVED, INCOMPARABLE.

Do not invent codes (RC5). An estimate stands apart and is labelled as one. If a Claim was narrowed, report the original Claim's result beside the new one.

**Extents (2.2).** Opening: TOTAL or PARTIAL. Closing: NONE, PARTIAL, TOTAL or UNKNOWN. TOTAL needs every part and every interaction. For an operating system, expect PARTIAL.

**Session states (7.1).** PLANNED, ACTIVE, PAUSED, CLOSED_COMPLETE, CLOSED_INCOMPLETE, ABORTED. The last three are final. A closed session can be complete and still carry an adverse finding.

**Self-check (4.2).** If you built it and you challenge it, that is a SELF_CHECK and must be named so. A helper that gets the Claim and evidence, but not your case, makes a "separated first pass". That removes exposure only. It shares your training, so it is not independent (QA 4.2). Weight comes from inspected sources and executed checks.

**Never claim**

- that ACR is validated, proven, certified or peer reviewed (1.1);
- that ACR conformance makes the system secure, safe or approved (Crypto 1, Eng 8, QA 3.7). "Certification" is the name of Kirtus' last stage. Its product is a conformance statement with its limits (14.2), not a certificate;
- enforcement, where only text asks for it (15.1);
- that work is complete because it was reported or a file exists (7.3);
- "independent", without naming what was separated (Science 5.2);
- a probability without the data behind it (5.2).

**Deviations.** Record what, why, on whose authority, and what it affects. Work that departs from an adopted requirement at Kirtus' direction may go on, but may not be called conforming. Section 15 is a floor. To cross it, ACR use ends for that act (15.1). List unresolved deviations in the conformance statement (14.2).

**Also at closing.** Omitted duties, cost, time, access used, who took part, effects, deviations (2.5); the Calibration Record of each participant, or NONE (14.4); the settings of 15.8.

## 2. The six modules

### Engineering

| Requirement | Here |
| --- | --- |
| State the decision, configuration and use; record and reality may differ (2) | Print the image digest at boot. Test, publish and install the same digest. |
| Conformity and fitness for use are different; component passes do not add up to a system pass (4, 6.1) | Unit tests of kernel and drivers do not show "daily driver". Write daily tasks and have a person do them on real hardware. |
| Identify hazards, or say which you leave out (5) | At least: loss of data, leaked credentials, a harmful act by the assistant, writes to the wrong disk, overheating, a user misled by a friendly display. |
| Each control is proposed, installed or shown effective; prefer removing the hazard to warning about it (5) | Keep these three states in the hazard table. A missing right beats a dialog. |
| Look for common causes behind several barriers (5) | One page-table bug defeats every container. One Canary checker bug defeats kernel and drivers. One model both writes and reviews. |
| Judge human work as really done; training is not evidence (5) | Approval fatigue, unreadable requests, keyboard-only use, undo after a mistake. |
| A review pause is not a safe state; protective action never waits (5) | Halt during a disk write must leave a consistent file system. |
| A simulation says what it omits and needs a bridge (6.2) | Emulator results do not cover real firmware, DMA, caches, GPUs or timing. |
| If the review is itself a gate, assess its false passes, false blocks and outages (6.3) | The rights check and the approval screen need this analysis. |
| Plan change, handover and retirement (7) | Signed updates, data export, key destruction, grant withdrawal, stated end of support. |

### Cryptography

| Requirement | Here |
| --- | --- |
| Name the property, attacker, version and what would count against it; "secure" alone is not enough (2) | One claim each for TLS, disk, updates and the key store. State whether the host machine, physical access and timing attackers are out. |
| Combining good parts needs its own argument (3) | TLS depends on certificate checks, server name, clock, trust anchors and random numbers together. |
| Test with vectors, adverse inputs and a case known to fail (4) | RFC vectors, Wycheproof, and a deliberately broken copy that the test must catch. |
| Correct output, memory safety, timing and leakage are separate (4) | Canary's check gives memory safety and termination. It says nothing about secret-dependent timing. That needs its own check. |
| Randomness: source, start, reseed, failure, fork and restore (5) | Name the sources. No keys before seeding. Reseed on container clone and machine restore. A nice-looking distribution proves no entropy. |
| Keys: creation, purpose, custody, limits, rotation, compromise, destruction (5) | One table row per key: disk, update, server, model account. |
| Nonce and state rules must survive crash, retry, backup and clone (5) | Disk writes: a restored snapshot must not reuse a nonce. Reserve counter ranges on disk before use, or change the key. |
| Check standard status and date before choosing; name what is post-quantum (6) | The packet's snapshot (10 November 2026) lists RFC 10024 hybrids as Proposed Standard. Check again. Hybrid key exchange does not cover certificates. |
| No validation claim without the certificate behind it (6) | Never write "FIPS" beside home-made code, except as the name of an algorithm's source. |
| Suspected and confirmed weaknesses differ; test only where allowed; list recheck triggers (7, 8) | Disposable keys and isolated machines. Any new build of crypto code reopens its finding. |

### Statistics

| Requirement | Here |
| --- | --- |
| Say what the number is about (2.1, 2.2) | "On this machine, this build, this emulator" describes. It does not generalize. |
| Name the unit of repetition; repeated readings are not independent units (3.4) | 10,000 requests in one boot are one boot. Give boots and requests. |
| Disclose choices made after seeing results (3.2) | Say when runs were dropped, retuned or repeated. |
| Uncertainty must fit the design; name the level and the method (4.5, 5.2) | Timings: number of boots, median, spread, machine load, clock, and all raw values. |
| Zero failures is not zero hazard (5.7) | 300 clean boots allow at most "below about 1 % per boot at 95 %", and only if boots are independent and typical. |
| Totals can hide a critical group (5.8) | Report halt, rights, memory, TLS and file-system tests apart. Never one percentage. |
| Reruns, shared assumptions and many tools are not new evidence (8.1, 8.8) | Two implementations by one author share errors. |
| Look for support and refutation alike (8.6) | Include cases that must pass, not only attacks. |

### Quality Assurance

| Requirement | Here |
| --- | --- |
| Trace requirement, item version, check, execution, result, conclusion (2.1, 3.1) | One row per requirement, with check digest and image digest. |
| A check must measure the claimed property (3.2) | A digest shows equal bytes, not good code. |
| Give separate counts: scheduled, executed, evaluable, passed, failed, inconclusive (3.5) | Print all six in every test summary. |
| A repeated identifier or reused result must not count twice (3.6) | The test runner refuses duplicate names. |
| Builder-checked is self-review; other personas of one assistant are not independent (4.2, 4.3) | Label it in the report. Outside review is a separate line, empty until it happens. |
| A checker that misses a planted fault has not passed; blocking good input is also a fault (5.3) | Plant faults in every guard. Say for each control whether rejection or acceptance is expected. |
| Self-declared flags prove nothing (5.4) | Fields set by a program and fields set by the kernel must look different. |
| Tell apart: nonconformity, unestablished property, anomaly, corrected error, risk hypothesis (6.1) | Use these as the kinds in the defect list. |
| Contain, correct, find the cause, prevent; then verify the fix (6.2, 6.3) | A fix is closed only after its regression test failed before and passes after. |
| Designed, executed, observed, approved, deployed are five facts (7.2) | Five fields, never one "done". |

### Mathematics

| Requirement | Here |
| --- | --- |
| State quantifiers, domain and hypotheses (2) | Write exactly what Canary's checker claims: for which code, from which start states, about which accesses. |
| A formal check names statement, checker version, trusted parts and admitted gaps (5) | Trusted: the Emperor gate, the checker itself, the processor model, the boot path. Say so each time. |
| An outline is not a proof; a failed search proves nothing (4, 7) | Code that the checker rejects is unproved, not unsafe. |
| Finite enumeration must cover every case (6) | Rights evaluation and state tables are small. Enumerate them fully. |
| Unknown stays unknown (6) | A checker timeout rejects the function. |
| Justify arithmetic bounds (6) | Carry and overflow bounds in field arithmetic, page arithmetic, timers and sizes. |
| A theorem needs its hypotheses to hold in use (7) | Memory safety assumes correct page tables and no hostile DMA. |
| A changed input reopens the result (8) | Bind each result to code, contract and checker digests. |

### Science

| Requirement | Here |
| --- | --- |
| Say beforehand what would count against the claim, and record whether it was fixed first (2) | Enter the criterion before the run. `science.order` can show it. |
| Say what a measure stands for (4.1) | Processor or GPU use is a stand-in. The aim is finished work per second or per joule. |
| Record changes to the plan, with what was known (4.2) | A changed benchmark gets a new name. |
| Record source status and whether corrections were looked for (5.1) | Each paper or standard: type, date read, part read, errata checked or not. |
| Use the right word for repetition (6) | Same bytes again is a reproduction. New machines may be a replication. A second implementation is an additional check. |
| Say what a simplified study leaves out; give denominators (7.2) | Emulated network, synthetic users, planted faults. |
| Local commit dates do not prove that the plan came first (8.1) | Push the plan before running. |
| Report null and adverse results and the use of AI (8.3) | Release notes say that Claude wrote and self-checked the system. |

## 3. What the system can enforce by itself

Two rules come before the table.

**ACR is optional; protection is not.** Ordinary work must not need a review or get invented review fields (1.2, 4.1). So rights, limits and receipts are host policy (layer 1) and always on. Reviews are objects that a person opens. Halting ACR never turns host protection off.

**The kernel records facts, not truth.** It can prove that a check ran on given bytes, that a transition was allowed, that a right existed. It cannot prove that the check was the right one, that a finding is true, that sources were understood, or that reviewers are independent (5.1, 14.1). Mark every field with its setter: KERNEL or PARTICIPANT.

### Identity, record and state

| Rule | Smallest structure or guard |
| --- | --- |
| Exact references; id, version, run and digest stay apart (4.1, RC1) | `Ref {kind, id[16], version, digest[32]}`; 14 fixed kinds; text form `acr:<kind>:<uuid4>`. Unknown kind or wrong type: refuse. |
| Strict fields: no duplicates, no unknown critical field, no booleans as integers (4.1, RC1) | One bounded decoder in the kernel's entry path; closed lists for every code. |
| Ordered events; same id and content is a replay, different content is refused; no rewind (8.3, RC3) | Append-only journal: `{event, domain, seq, expected_rev, actor, duty, action, term, payload digest, guards, new state, time and zone, previous digest}`. Order by `seq`, never by clock. The chain shows consistency, not origin; sign its head. |
| Session transitions (7.1) | Constant 6 by 6 table of allowed moves with guard bits. Closed means read-only pages. A successor gets a new id. |
| Gates in order (6.1, RC4) | Two 6-bit masks. `passed` must be a prefix of `required`. Amendment: `rev += 1`, cut the prefix. |
| Work states; finished is not complete (7.3) | `QUEUED, READY, RUNNING, WAITING, FINISHED, FAILED, CANCELLED, EXPIRED`, plus `readback_by`, `readback_seq`. Show "complete" only if the supervisor read the result back after `ended_seq`. |
| Parent and child basis (7.2) | `ParentToken {session, rev, snapshot, target, scope, policy, term, task}`. Admit a result if equal, or with a compatibility record; else hold it. |
| Unknown is a value (3.3, 8.2) | Three-valued fields everywhere. Zeroed memory must read as UNKNOWN or DENY, never YES. |

### Permission and effects

| Rule | Smallest structure or guard |
| --- | --- |
| Whole combination covered by one grant; denies win; missing facts give INDETERMINATE, no grant gives DENY (3.3) | `Grant {family, principal, action, resource, audience, state, term, expiry, depth, pool, parent, deny}`. Evaluate per family. Never join two grants. Enumerate the evaluator fully. |
| Delegation only narrows; revocation counts at use (3.3) | Child fields must be subsets; `depth - 1`; each grant tree has a generation number, compared at every use. |
| Commit checks everything together (8.3) | One kernel call, `commit(op)`. In one uninterrupted section: revision, authority term, policy, grant, dependencies, content and context digest, budget. No other path to an effect. This also closes the race between Stop and Approve. |
| One logical effect, many attempts (11.2, 11.5) | `Op {id, receiver, action, content, context}` and `Attempt {n, cost, outcome}`. Same id and binding returns the old receipt. Timeout gives UNKNOWN: reconcile before retry. |
| Approval fits exact bytes, audience and policy (12.1) | `Approval {op, content digest, audience, policy, term}`, used once. One changed byte voids it. |
| Receipts state only what was done (11.2) | `Receipt {issuer, object, act, cutoff}`; act is one of published, transported, state-acknowledged, meaning-assessed, verified, authorized, admitted. |
| Readback where a reading could change an effect (4.2, RC5) | `MeaningReceipt {source, reader, readback, assessor, method, MATCH/MISMATCH/UNRESOLVED, limits}`. If reader equals assessor, the kernel sets SELF_CHECK. Suggestion: the approval screen shows the effect as computed from the operation, never the model's description. Ask only for consequential acts. |
| Standing automation starts OFF; required controls have no switch (10.1, RC4) | Setting list with M01 to M11, WATCHED_INGESTION, AUTO_RECHECK, AUTO_REASSIGN, AUTO_PUBLISH, OBSERVER_SUBMISSION, DELIVERY_ENCRYPTION. Empty or unknown reads as OFF. ON needs an activation reference. |

### Halt (15.2, 7.3, CI2)

- Eligible: host and principal only. The keyboard driver tags input `PRINCIPAL`; programs cannot produce the tag. Text from files, web, tools or models is `DATA`, and halt words in it do nothing.
- Give two controls: "Stop review" and "Stop work". Then no question is needed. Free text such as "stop" works by meaning. If it is unclear, stop both first and then ask once.
- Act: raise the authority term. Every destination compares the term at commit. No confirmation, no reason, no waiting for the current step.
- Record: `Halt {source, scope, seq, dispatch_blocked, fenced[per destination], termination[per running op]}`. Termination is CONFIRMED, UNCONFIRMED or UNKNOWN. A remote model call is UNKNOWN until the far side answers.
- Say in plain words: stopped; what may still run; what is unfinished.
- Resume needs a new instruction. Old grants, budget and approvals do not return.
- A halt claim needs three tests: during work, after context compaction, and with a halt string inside data (14.2).

### Protection, input and delivery

| Rule | Smallest structure or guard |
| --- | --- |
| Secrets stay out of prompts, packets and logs (11.4) | Key service gives handles, not bytes. The network broker inserts the model account token itself, for one named server. Redirects never carry it (11.5). |
| No silent fall to plaintext or weaker suite (11.4) | Protected and plain channels are different handle types without conversion. The suite list is local policy; a message cannot extend it. |
| Network paths need authenticated protected transport (11.3). DELIVERY_ENCRYPTION is a different, extra layer for objects; OFF never weakens TLS (11.4) | The broker offers no plain network channel to assistant or review traffic. |
| Name every recipient and plaintext processor (11.3, 11.4, RC7) | A remote model reads what it is sent. So `audience` in the grant names the provider, and the send shows which files leave. Local models have audience "this machine". |
| Trust never comes from the incoming packet itself (11.3) | Trust anchors live in one store, changed only by a principal's act. |
| Verify before use; check the whole object (11.4) | Records open only after the tag matches. A file stays `INCOMPLETE` until length and end are verified. |
| Key and nonce limits survive restart and restore; restore never brings back old authority (11.4, 11.5) | Keep *security state* (terms, spent budget, counters, revocations, operation ids) apart from *content state*. Snapshots and backups contain content only. |
| Input is bounded data (11.5) | `InputProfile {format, max bytes, max expanded, depth, items, steps, target folder}` per intake. Refuse `..`, absolute paths, links and collisions. |
| Enforce outside the content being judged (11.5) | Origin tag on every buffer: HOST, PRINCIPAL, DATA. MCP requests, tool results and tool descriptions are DATA. Data may ask; only grants allow. |
| Updates: enrolled keys, version order, freshness, rollback floor, key change (11.5) | Signed metadata with version and expiry; floor stored with security state; two boot slots. |
| Name the real delivery capability (11.1) | MANUAL_BUNDLE, PULL_ON_RUN or WATCHED_CHANNEL. The system may show the third only after a random-nonce round trip, with the period tested. |
| Protected first passes (6.2) | A container without a read right to the protected set, and an exposure log, can justify ENFORCED_BLIND. Without both: ADVISORY_BLIND or UNKNOWN. |
| Observers see a permitted view (13) | CLOSED, READ_ONLY, CONTRIBUTIONS_ENABLED. The live construction view is such a view: with cutoff, without secrets. |

### Exercises, incidents, corrections

| Rule | Smallest structure or guard |
| --- | --- |
| Attack exercises need their own mandate, isolation, stop and recovery (10.4, MC M10). Ordinary tests do not. | `Exercise {grant, scope, limits, phase}` with PLANNED, ARMED, RUNNING, STOPPING, CLOSED. Runs in a throwaway container; everything it makes is marked synthetic. Its stop path lies outside it. |
| Incidents separate containment, termination, restored service, restored trust and rechecking (11.5) | `Incident` with these five as three-valued fields, plus last trusted basis and withdrawn grants. |
| Corrections link the old finding and reach those who relied on it (12.1) | `Correction {old, new, basis, consumers, delivered}`. The old record stays. |

### Resources and waiting

| Rule | Smallest structure or guard |
| --- | --- |
| Free balance leaves out spent, reserved and closing reserve (9) | `Budget {unit, limit, spent, reserved, closing_reserve, hard/soft}` for processor time, GPU time, memory, tokens, money. Children reserve before start. Release only after confirmed termination. |
| Waits have cause, owner, deadline, fallback; look for cycles (9) | `Wait {on, kind, owner, deadline, fallback}`. Check for a cycle when one is added. |
| Retries share one limit; no self-feeding loops (12.2) | Attempt count on `Op`, not on the caller. Triggers carry a hop count. |

### Findings, access, calibration

| Rule | Smallest structure or guard |
| --- | --- |
| Checks are records of execution (5.1, 10.3) | `Check {criterion, property, inputs, method, version, coverage, NOT_RUN/EXECUTED/FAILED/INTERRUPTED, result, output digest, ran_by}`. Only the kernel can write `ran_by = HOST`. |
| Labels have conditions (5.2, 4.4, 15.8) | Refuse SUPPORTED_IN_SCOPE if a material objection is open, a decisive machine check did not run, a critical premise is assumed, or an outside fact rests on recall. REFUTED_IN_SCOPE needs a contrary check. NOT_IDENTIFIED_IN_SCOPE needs a witness. |
| A narrowed claim shows the original (5.2) | `substitute_of` must point to a claim with its own label. The display always shows both. |
| Changed dependency means recheck (5.2, 12.1) | Findings list the digests they rest on. A change sets RECHECK_REQUIRED and notifies dependants. |
| Access is five facts (8.2, RC3) | permitted, reachable, retrieved, integrity_verified, actually_inspected: YES, NO, UNKNOWN, with cutoff. The host can set the first four. "Inspected" at best means that the bytes reached the participant. |
| Fidelity settings (15.8) | Delivery, extent, grounding, execution, observability. Compute them from logs. Show HOST_ENFORCED only with the list of controls really enforced. |
| Conditions survive relay and compaction (15.5, 8.5) | `Condition {origin, exact words, cutoff}` pinned outside the model's context. The host adds them again after compaction and compares with the origin. Warn near capacity and save first. |
| Calibration (14.4, RC9) | Key: model, version, delivery, extent digests, host build. Any change: show NONE. Guards: self-scored application is NOT_MEASURED; counts add up; thresholds entered before the run; onboarding is supported only if all are MET, a separate assessor scored, controls passed and confinement is stated. NONE is shown, but by itself blocks nothing. If Kirtus wants it to block, that must be a threshold stated in the commission. |
| Status on request (15.4) | One key: task, done, blocked and why, next act, ACR in use or not. Plain words from the journal. |
| Declining is allowed (15.3) | `Declined {act, ground, alternative}`, separate from "cannot" and from findings. No automatic retry. |
| Exact commands only (15.6, CI1, CI2) | `-acr` at byte 0 of a principal's message, at most 8192 bytes, fixed grammar. Near misses are ordinary text. |
| Names are not characters (15.7, RC3) | No persona field in any record. **Taylor is a display, not a speaker.** The animation follows journal states. The assistant does not speak as Taylor in ACR work, and Taylor never announces findings. |
| Instruments do exactly what is stated (14.1) | Eight small programs: `core.calibration`, `mathematics.exact`, `science.order`, `engineering.units`, `cryptography.digest` (passes known answers in the same run), `statistics.grim`, `statistics.percent`, `quality.coverage`. |
| Conformance statement (14.2) | Generate it from the journal. Gaps appear as gaps. |

## 4. Ten first questions of an unfriendly reviewer

1. Which exact image did you test, and is it the one I downloaded? (Eng 2, Core 11.2)
2. You wrote the languages, the checker, the kernel and the tests. What here is not a self-check? (4.2, QA 4.3)
3. What stands outside the Canary checker's guarantee, and who checked the checker? (Math 5)
4. Show me an effect that does not pass through `commit`. Have you searched for one: DMA, shared memory, a driver, a debug port? (8.3, 11.5)
5. I press Stop in the same moment as Approve. What happens, on every destination? (7.3, 15.2)
6. A web page, a file and an MCP tool each tell Tailorbird to grant itself a right. Where exactly does each attempt die? (11.5, 15.1)
7. Restore a week-old snapshot. Which nonces, budgets, grants and revocations come back? (11.5, Crypto 5)
8. Where does the first random number come from, and what if the source fails or the machine is cloned? (Crypto 5)
9. Which planted faults did your tests miss, and which good programs do your guards block? (QA 5.3, 9.4)
10. What have you not tested, on which hardware, and why do you call it a daily driver? (Eng 6.2, 2.2)

Prepare the answers before the release. Where the honest answer is "nothing yet", write UNRESOLVED.
