# Additional review 10 · Release and maintenance

**Verdict. Keep 2.0.0 experimental.** A working firmware update needs room in two different places. The EFI partition must permit a backup and staging. The desktop profile must separately hold the source tree and the new loader. Tests of the first requirement cannot establish the second.

## A material counterexample

On 321c1847 the system catalogue had runnable parts named macaw, store and taylor, followed by files under identically named folders. The read-only shelf listed each runnable part as a file. Its directory deduplication then skipped the folder. Terminal's recursive copy followed that listing, leaving out sources needed by the builder, even when free space was ample.

The fix gives a folder priority in LIST and FACTS when a runnable part shares its name. Named reads of the original part still work. An executable check using production shelf handlers and simulated part reads failed on the original tree. It passed on 9d998c43cab43577baaf20771bb7442ea74f169d with 20 directories and 295 visible parts. It also passed reversed catalogue order, a synthetic nested collision, same-prefix controls and direct reads. See the [verification record](applied.log).

## Space and content checks

The table uses bytes. The projected copy excludes only the three redundant runnable aliases. It rounds every file to the shelf allocation block. The equivalent loader is also rounded for the copy-plus-loader column.

| Candidate | Loader bytes | Projected source copy | Copy plus loader | EFI clusters after staging reserve |
|---|---:|---:|---:|---:|
| [1cb6c0e](joined04.json) | 20,203,008 | 11,505,664 | 31,711,232 | 10,611 |
| [321c184](joined06.json) | 20,616,704 | 11,755,520 | 32,374,784 | 8,187 |

The [first](joined04-esp.log) and [second](joined06-esp.log) firmware checks use the live GPT and FAT32 and compare ISO and FAT loader locations. They reserve staging, backup and one directory cluster. Both images predate the directory fix. For the rebuild check the host projected the corrected directory tree from each trusted test ISO. The pinned Humboldt command recompiled each projected tree with its shipped kernel, raw hall and 500,000,000-byte command limit. The [first loader](rebuild04.log) and [second loader](rebuild06.log) matched their original bytes. This is host evidence only. It does not exercise the guest copy operation, real drive writes or firmware fallback.

## What users can rely on

Using these two layouts, a fresh 128 MiB installation has an estimated upper bound of 11,567,104 working bytes per profile. A 192 MiB installation has 24,621,056 bytes. The original writable live image has 28,286,976 bytes before further use. None can hold both the projected copy and the equivalent new loader. The extra room on a 1 GiB test installation makes a practical difference. The revised Guide advises at least 40 MB free in an account, independent backups, stopping on failure and a trusted new build. Recheck this estimate after changing the app catalogue or firmware.

**Residual limits.** A successful write and readback cannot establish the origin of an arbitrary boot file. The backup EFI cannot recover a lost password or personal files. Outstanding physical device qualification, explicit independent human review, native wireless connectivity, sleep and battery reporting prevent a general daily-driver recommendation. Keep observations bound to their image hashes. Repeat the final image checks after merging subsequent changes.

## Related evidence

[95a7c59 review](ReleaseCheck.md) · [Original failure](original.log) · [Directory results](tree07.log) · [Space estimate](joined07.json) · [EFI capacity](joined07-esp.log) · [Rebuild](rebuild07.log) · [Space calculator](working_space.py) · [Host reproduction for trusted images](from_image.py)
