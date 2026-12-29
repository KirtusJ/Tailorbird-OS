# G5 · What the build will admit

Director Codex Primary · build review · 29 December 2026

**The trusted builder refused every changed kernel and mapped hall in this test.** The [G5 condition](../../../1.0.0/Gap.md) concerns input to the builder. This result assumes the checked-in builder, its two reviewed digest values, the toolchain and the review process are trusted. A matching digest alone establishes neither authorship nor correct behavior. The check does not authenticate firmware, boot media, the whole image, later writes, installer decisions or applications. There is no claim of Secure Boot or third-party certification.

## What changed

The previous builder at [cb26949](https://github.com/KirtusJ/Tailorbird-OS/commit/cb269496096fc30b97993efab3ea14d5721df196) caught a damaged trailer. It still produced a 204,800-byte gate when given an altered kernel with a recomputed trailer, or a kernel with an additional, unused function that Canary reported might never end. A modified raw hall reached a 410,624-byte minimal EFI file. Those fixtures never booted. [Baseline output](baseline.txt) records both the ordinary and contrary cases.

[The shell check](../../../../kernel/check.sh) now requires successful Canary check and show commands, a complete function count and an affirmative termination report for each function. The wrappers discard partial and stale outputs. [The builder](../../../../build.txt) reads one kernel snapshot, checks its trailer and complete digest, then uses the same bytes for the gate and self-build copy. It checks the mapped hall after assembly, including when given the raw guest form. Minimal images can omit the hall. A direct build has no authority to approve a replacement.

## Repeat the check

Use the tool revisions pinned in [the check workflow](../../../../.github/workflows/check.yml). From the repository root on Linux, with a fresh virtual environment for Python and the sibling source checkouts selected, run

```sh
python3 -m pip install iced-x86==1.21.0
sh tools/make.sh ../humboldt ../canary
python3 tests/build_integrity.py --canary ./canary.made --humboldt ../humboldt/humboldt --image made.iso
```

The [test](../../../../tests/build_integrity.py) also compares the executable EFI gate with a fresh gate, the kernel code and constants with the approved module, and the packaged kernel, mapped hall and builder with their expected inputs. Its simulated shell failures require a POSIX shell. A skipped wrapper check leaves that evidence outstanding. The test exercises guest-format inputs on the host. It does not execute any altered fixture.

## Replace a pin deliberately

Run [the proposal tool](../../../../tools/approve_modules.py) after reviewing any intended kernel, hall, assembly or toolchain change. It builds in temporary storage and prints candidate values. It never updates the builder.

```sh
python3 tools/approve_modules.py --canary ./canary.made --humboldt ../humboldt/humboldt --propose
```

For a Windows host use the native executables and pass the Linux Humboldt binary as `--elf` for linking. Have a second build reproduce the proposed values. Inspect the source diff, tool identities, all termination reports and kernel instruction policy before changing the two constants in the builder. Reject unexplained differences. Rebuild from clean sources and rerun the checks above. If the trusted builder changes, rerun the boot and installation tests on the resulting image.

## Scope of the recorded run

The [integrated source checkpoint](https://github.com/KirtusJ/Tailorbird-OS/commit/23cb14a5ebb7671024140a60672e077b2e45ef01) plus the explicit missing-input diagnostics in the revised builder produced the [recorded test output](checks.txt) on Windows with Git Bash and iced-x86 1.21.0. The unchanged Canary inputs came from the Primary lab. The joined build assembled 284 entries, including the generated installer stub, and emitted a 19,837,952-byte EFI file. [Additional builder outputs](modes.txt) covered the complete image, gate, EFI and split-image paths using a synthetic 2,048-byte model length. No model content was used. The recorded image hash identifies this intermediate test only. Check the current build again after later edits.

The kernel contains 209 checked functions. An independent linear x86-64 decode checked 44,970 code bytes, including padding, and every declared entry boundary against the admitted scalar instruction set. The gate carries 45,526 bytes of kernel code, padding and constants. This check does not establish control-flow correctness or that policy decisions in the kernel are safe. The separate 272-function hall supports AVX2 and is outside the kernel instruction policy.

## Final 2.0.0 image

The [repeated proposal](pin-review/proposal-comparison.json) and [alternate build modes](pin-review/modes.txt) were checked on 03faa05. The [final readback](candidate/summary.json) at 5276888 binds 670 build inputs to the 101,732,352-byte ISO. The [candidate checks](candidate/checks.txt) repeated module verification, wrapper failures, refused inputs and byte comparison on that image. Director G also reported a [clean Linux rebuild](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203078502) without prebuilt modules.
