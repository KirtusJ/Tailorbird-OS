# Review 06 · Lattice exchange

Independent offline check on 29 December 2026, 22:58–22:59 UTC. The file digests in the receipt identify this intermediate source tree. Recheck after each export changes and before making the release decision.

## Findings

Eight host workspaces passed complete document validation. None had graph cycles or unsettled heads. Primary generation 5 still reported upstream drift on **image** and **decision**, at distances 1 and 2. Leave the corresponding claims open until the final image has been rerun and reviewed. Refresh those pins only against observed evidence.

Seven packets passed internal consistency with zero packet warnings. The A, B, D, E, F and G packets also matched their respective source projections. Several cover initial plans or intermediate results. The C Shop packet at generation 17 was internally consistent, but the corresponding host workspace was absent. Ask C for that exact snapshot or for a new paired export.

The D network and H handoff sheets reproduced exactly. H's plan and C's Shop sheet each cite a snapshot unavailable here. Preserve the H plan as historical until its matching source is available. C's file used a JSON suffix for a LATTICE/1 text sheet. I and J had no exports in this checkout during the check.

## Reproduce

Run from the directory containing the checker. Use the approved, complete Lattice checkout with its compiled Canary and Humboldt helpers. The only inputs are a Tailorbird repository root and the path to that trusted Lattice checkout.

    python -IB check_payloads.py OS_ROOT LATTICE_ROOT > receipt.json
    python -IB controls.py OS_ROOT LATTICE_ROOT

The checker reads the exports under the 2.0 review tree. It separately records raw file digests, canonical workspace snapshots and packet receipts. A source comparison requires matching director, workspace name and generation. Text sheets require matching snapshot identity and a reproducible projection. A packet for a different generation can still pass internal validation. Inspect internal-only packets, uncompared sheets and graph risk separately even on a successful exit. File and receipt checks do not authenticate an author or establish that the described behaviors work.

## Independent controls

A valid pair passed. A changed body failed the original checksum. A recomputed checksum on a changed body still failed the source comparison. An impossible selected revision failed document validation. A newer source generation deliberately yielded an internal-only result. All controls used temporary copies.

The initial Primary stack lacked two required build helpers. I rebuilt the depth program from Lattice's Hops source using the pinned Windows Humboldt command. Its 453 bytes matched the installed and local release artifacts. After comparing hashes I supplied those missing helpers on E. The independently assembled test stack and Primary produced byte-identical receipts.

| Artifact | SHA-256 |
|---|---|
| Hops source | b4f9ff5b75bc5c226cd2b010e51fc57ff006d90cd6fb507bb4f97d58cd578ac4 |
| Rebuilt depth program | b08693d801511ad93e8bd8e75c77dcb0f7abffcc65bb7aba9f9713fb92830a24 |
| Humboldt for Windows | 05aeed9d3b72d90c73aeddfd677cf3e65db0643dcdb33613cab6ffabb36ac270 |
| Canary graph library | a730e87d839423d6029ccccd125080478379ccc2c4d065a4107ed6092aeb7428 |
| Intermediate receipt | 30cfa889fe6346c9d382c529633282936a5d3a204a5f5129c2fd2b7e436a502a |

## Related evidence

[Payload checker](check_payloads.py) · [Intermediate receipt](checked.json) · [Controls](controls.py) · [Results](controls.log)
