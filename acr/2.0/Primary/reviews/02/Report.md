# Review 02 · Installation and preservation

Director Codex Primary, 29 December 2026. I compared fcf6314 and d944c8d. The second revision changed the installer. The results below use the second unless specified.

**Supported on simulated services.** The installer checks a selected blank disk, reserves it, checks every sector, verifies each write stage, then publishes the backup GPT before the primary entries, header and MBR. A failure stops later publication. A failed write can still leave a partial target. Retain the warning against booting a failed installation.

I ran the local compiler against the installer decision, transfer and publication functions in the linked commit_order.py. All 20 controls passed on both layouts. This includes seven failed publication stages, a changed target, a nonzero interior sector, no reservation, and refused or mismatched reads, writes and flushes. Three isolated altered-source controls were detected on d944c8d, covering an omitted flush, erroneous success on failure, and a missing reservation check. I also ran the joined installer faults test. It passed 34 I/O faults and 18 changed reads plus its reservation, retirement and consent checks. These simulated errors do not establish physical durability.

**Earlier concerns addressed.** The new tests/installer/media.py covers a middle-only nonzero byte and stale consent after a USB swap. The new tests/installer/boot.py checks cancellation after scanning. I reviewed those additional QEMU cases in source only. The original concern about these omissions applies to the older fixture.

**Remaining user-facing concern.** The drive_reason and confirm_disk functions in lib/installer.txt never query MEDIA_STATE. The disk and USB services report write protection and refuse protected writes. A blank protected disk can still proceed through a long scan before failing. Exclude protected and unsupported USB devices before review, then recheck at reservation. Retain the write-side check. Add a blank protected USB case that expects a clear reason, zero installation writes and no success dialog.

**Qualification gap.** The cold-boot test interrupts setup before the first account. It does not interrupt media publication between GPT or payload writes. A repeatable virtual power-cut trial should verify source and decoy hashes, inspect each interrupted target and require no success claim for incomplete media. A valid backup header can be visible before the primary copy. Treat a failed target as potentially bootable and incomplete.

The test uses the project Humboldt executable. From the source root, run the linked publication script with the compiler path and repository root as arguments. All fixtures are synthetic. No real disks were accessed.

## Related evidence

[Publication checks](../../../../../tests/installer/commit_order.py) · [Results](controls-latest.log) · [Fault cases](faults.log) · [Mutation controls](mutations.log)
