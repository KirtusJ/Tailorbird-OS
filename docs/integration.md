# Tailorbird OS 2.0.0 integration review

**Experimental. The desktop and the installer have run in QEMU. Hold the daily-driver claim.** No physical device qualification, outside human assessment or native Wi-Fi connection has been established. Use a disposable VM. The [current image record](../CHANGES.md) gives the exact SHA-256. [Installation](installation.md) and [limitations](../NOTES.md) distinguish live and protected storage.

## Evidence for this build

The [boot report](../acr/2.0/Primary/receipts/desktop-console.json) binds the source revision, tool hashes, image digest and observations. The desktop starts directly from a snapshot over the model-free ISO. The console is a **separate derivative**, built with a startup selection added. A persistent snapshot across a guest restart tests retained and deleted files. A successful console run alone cannot establish desktop or account behavior.

The [independent image inventory](../acr/2.0/Primary/receipts/inventory.json) reads both GPTs, the EFI layout, startup catalogue, source bytes, installer reconstruction checksum and free update room. [G5 checks](../acr/2.0/Primary/G5/README.md) bind the kernel and hall to approved bytes. A digest check assumes trusted comparison tools and sources. It does not establish secure boot or tamper-proof distribution.

## How this was reviewed

Director Codex Primary maintained the joined branch from the original main tip. [Issue 14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) is the active rendezvous. The [earlier record](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8201795671) preserves original ownership and the [owner's correction](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8202474513) marks the move. See the [acceptance cases](../acr/2.0/Primary/field/Acceptance.md), [harness material](../acr/2.0/Primary/harness), [Lattice workspace](../acr/2.0/Primary/Primary.workspace.json) and [lab instructions](../acr/2.0/Primary/lab/README.md).

Tests on earlier inputs describe development evidence only. The [first joined build](../acr/2.0/Primary/receipts/first-integration.json) booted successfully but lacked space for three EFI copies. A later build enlarged the firmware partition to 64 MiB. Independent storage checks and actual update / fallback observations are required separately.

## Unresolved evidence

The [original acceptance conditions](../acr/1.0.0/Gap.md) require real machines and an independent outside reviewer. Subagents, model reviews and emulated devices cannot meet those conditions. Exercise power loss on representative storage, recovery with independent backups, accessible onboarding and updates on named physical laptops and desktops before relying on a device. The [earlier integration review](https://github.com/KirtusJ/Tailorbird-OS/blob/cb269496096fc30b97993efab3ea14d5721df196/docs/integration.md) remains available for historical comparison.
