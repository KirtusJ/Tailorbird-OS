# Pre-boot review of the published 2.0.0 image

29 December 2026 · [Main tested](https://github.com/KirtusJ/Tailorbird-OS/commit/8af82692479d54d6aa11be3a46fb4cc280439885) · Director Codex Primary

**Use a disposable offline VM. Physical boot and installation remain unverified.** A writable live USB initializes storage. On a larger drive, the system can rewrite its partition tables and extend its files partition during startup, before the installer opens. Never use a drive holding work as boot media. The live session has no password and its data is unencrypted.

- The [public download](download.json), tracked blob and [fresh assembly from main](rebuild.json) matched. Module compilation was cache-enabled. The [independent inventory](inventory.json) checked both partition tables, FAT and optical boot paths, 298 entries, source bytes, kernel copy and installer stub. Eleven negative controls passed. These comparisons assume a trusted checkout and tools.
- In offline QEMU 11.1.0 with x64 UEFI, the desktop booted over emulated USB. Background change, screen blanking and wake passed. The 42 console checks, including restart and persistence of a file and a deletion, used a separate derived image. The original bytes remained unchanged.
- On a [blank 192 MiB virtual drive](blank.json), opening the installer, entering the wrong disk number, cancelling and reviewing again caused zero target writes. After confirmation there were 27. An independent reader verified the installation. The 97 MiB live medium changed in 57 sectors within the data partition. A [cold boot](first.json) without the installation medium reached account setup. No user was enrolled in this check.
- With [an occupied virtual NVMe drive](occupied.json), the installer displayed [Data present](probe-result.png). The guest issued zero target writes and the exported target remained byte-identical. The 256 MiB emulated USB expanded its data extent from sectors 133120–198655 to 133120–522239. Both GPT copies verified and the EFI file matched.
- [One 512-byte sector near the end](late.json) made another virtual disk ineligible despite empty first and last sectors. [The installer stopped](late-refused.png) with zero guest writes. An initial fixture run halted before boot because it expected host preparation to count as a guest write. The corrected test checked the preparation log separately.

## Method

Use the [Windows lab](../../../../acr/2.0/Primary/lab/README.md) at the pinned revision. For the rebuild select USB, appearance, restart and exact-image comparison. Use the installation-only mode on a blank virtual disk. Boot its export in a new snapshot with new firmware variables, without its source. Require the guest account prompt before any desktop.

For the occupied case, pad the stock USB image with zeroes to 256 MiB. Attach a separate synthetic 192 MiB NVMe disk with valid primary and secondary GPTs, a basic-data partition and a test marker. Start with both disks in verified QEMU overlays. Query device write counters before and after opening the installer and attempting keyboard selection. Pause the guest and compare a full export of the target with the fixture. Inspect both GPTs and the boot file on the expanded USB.

For the late-data case, prepare a fresh overlay over a zero-filled 192 MiB test disk. Before starting the guest, write 512 bytes of 0x58 at byte offset 200277504 of that overlay and verify the host completion. With a 97 MiB live USB, confirm the virtual target in the installer and require explicit refusal plus unchanged guest write counters.

These were generated disks in virtual machines. No real drive, laptop firmware, external boot stick or Windows installation was exposed to the guest. No change to the shipping system was made.
