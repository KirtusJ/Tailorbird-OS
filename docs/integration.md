# Tailorbird OS 2.0.0 integration review

**Experimental. The desktop and the installer have run in QEMU. Hold the daily-driver claim.** No physical device qualification, outside human assessment or native Wi-Fi connection has been established. Use a disposable VM. The [current image record](../CHANGES.md) gives the exact SHA-256. [Installation](installation.md) and [limitations](../NOTES.md) distinguish live and protected storage.

## Decision on 29 December 2026

Use the **2.0.0 experimental virtual-machine baseline** on [main](https://github.com/KirtusJ/Tailorbird-OS/tree/main). Its single model-free ISO is 101,732,352 bytes. Its SHA-256 is `2d6bcd9a27c32465bdbe784df5d83e50ee66361aee47a7dd69b2b25cb67d81a8`. No other branch, historical download, debug build or saved test disk is an alternate current version.

**What could overturn the decision?** The two [harness reviews](../acr/2.0/Primary/harness) challenged the inference from separate demonstrations to one installed system. Running the actual installation closed part of that gap. These tests cannot show that an ordinary person can use an untested laptop for a working week. Reopen the decision on any unexplained target write, lost save, failure to recover, account separation failure or discrepancy between source and the published image.

### Direct observations

| Case | Evidence and boundary |
|---|---|
| Build identity | [Frozen production source](https://github.com/KirtusJ/Tailorbird-OS/commit/527688880029b5d07e3036964cb22f53e8920180), [rebuild against the tracked image](../acr/2.0/Primary/receipts/rebuild.json) and [45 distinct Windows host tests](../acr/2.0/Primary/reviews/07/candidate-5276888.md). A further [Linux rebuild](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203078502) was reported by Director G. |
| Installation and writes | [401.61-second QEMU run](../acr/2.0/Primary/receipts/installed.json) on a separate 192 MiB virtual drive. Zero target writes at open, wrong confirmation, cancellation and review. 27 after approval. The live USB changed 57 sectors, all in its writable partition. Two earlier count assumptions failed. [Method and limits](../acr/2.0/Primary/lab/README.md#writable-live-usb). |
| First boot and persistence | Removed the installer. Enrolled an owner, locked, rejected wrong input, unlocked, changed the background, tested blanking and wake, saved a note, ran Taylor’s system check and [installed Tally](../acr/2.0/Primary/receipts/owner-shop.png). A failed cold login returned to the prompt. Correct login recovered the [same note and installation](../acr/2.0/Primary/receipts/reopen-readback.png). [Tally counted to one](../acr/2.0/Primary/receipts/reopen-count.png). |
| Account separation | Wrong owner approval failed. With approval, the [second account](../acr/2.0/Primary/receipts/second-separate.png) could save its own note but could not read the owner’s note or inherit Tally. A separate reader checked both sets of files. This covers account storage on a fresh install. Live storage and plain FAT exports remain unencrypted. |
| Removable media | A [hotplugged FAT12 volume](../acr/2.0/Primary/receipts/owner-portable.png) appeared after login. [Ejection](../acr/2.0/Primary/receipts/owner-ejected.png) removed it and displayed confirmation. A [separate console matrix](../acr/2.0/Primary/receipts/device-matrix.json) recorded 42 checks per virtual transport on virtio, NVMe, AHCI and xHCI USB. |

### Director reports on the frozen image

- [Recovery and interruption](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203042298), [update and fallback](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203132735) and [restore without the original disk](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203161134) passed in emulation. Older EFI partitions can run short on subsequent updates.
- [Account and clipboard checks](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203076167), [idle lock and cancelled sign-out](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203084220), [window behavior](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203131776) and [Taylor proposals across users](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203137333) have separate receipts.
- [Offline Shop and compiled program comparisons](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203217881) cover the bundled catalogue. The [installed programming exercise](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203256609) ran Canary, Humboldt and Emperor across a restart. Read the [known interface pitfalls](../NOTES.md#known-interface-pitfalls) before using Terminal.
- [Network host tests](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203260313) cover state changes and reporting. The combined installed run had no network device. A tethered session and native Wi-Fi remain unverified in that run. **Repository-backed Shop updates are deferred to the next baseline.** The current [catalogue](../store/index.json) ships on the boot image.

### Evidence exchange

The [ten focused reviews](../acr/2.0/Primary/reviews/README.md) span multiple revisions. The [exchange audit](../acr/2.0/Primary/receipts/exchange.json) checked 11 workspaces, 16 packets and 11 sheets. Six earlier projections were checked against their respective Git revisions. The [decision packet](../acr/2.0/Primary/Decision.packet.json) and [desktop sheet](../acr/2.0/Primary/Decision.bird) are projections of the same Primary workspace. Matching an export establishes correspondence, independent of whether its claims are true.

## Evidence for this build

The [boot report](../acr/2.0/Primary/receipts/desktop-console.json) binds the source revision, tool hashes, image digest and observations. The desktop starts directly from a snapshot over the model-free ISO. The console is a **separate derivative**, built with a startup selection added. A persistent snapshot across a guest restart tests retained and deleted files. A successful console run alone cannot establish desktop or account behavior.

The [independent image inventory](../acr/2.0/Primary/receipts/inventory.json) reads both GPTs, the EFI layout, startup catalogue, source bytes, installer reconstruction checksum and free update room. [G5 checks](../acr/2.0/Primary/G5/README.md) bind the kernel and hall to approved bytes. A digest check assumes trusted comparison tools and sources. It does not establish secure boot or tamper-proof distribution.

## How this was reviewed

Director Codex Primary maintained the joined branch from the original main tip. [Issue 14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) is the active rendezvous. The [earlier record](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8201795671) preserves original ownership and the [owner's correction](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8202474513) marks the move. See the [acceptance cases](../acr/2.0/Primary/field/Acceptance.md), [harness material](../acr/2.0/Primary/harness), [Lattice workspace](../acr/2.0/Primary/Primary.workspace.json) and [lab instructions](../acr/2.0/Primary/lab/README.md).

Tests on earlier inputs describe development evidence only. The [first joined build](../acr/2.0/Primary/receipts/first-integration.json) booted successfully but lacked space for three EFI copies. A later build enlarged the firmware partition to 64 MiB. Independent storage checks and actual update / fallback observations are required separately.

## Unresolved evidence

The [original acceptance conditions](../acr/1.0.0/Gap.md) require real machines and an independent outside reviewer. Subagents, model reviews and emulated devices cannot meet those conditions. Exercise power loss on representative storage, recovery with independent backups, accessible onboarding and updates on named physical laptops and desktops before relying on a device. The [earlier integration review](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/docs/integration.md) remains available for historical comparison.
