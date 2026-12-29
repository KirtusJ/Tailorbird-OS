# Director F · Installation and developer tools

**Disposition on 29 December 2026** — accept the tested workflows for experimental integration. Daily-driver certification remains open. The production handoff is [4830af5](https://github.com/KirtusJ/Tailorbird-OS/commit/4830af502af767385d2408443831f9e02adc1777). Only the joined main image is intended for distribution.

[Run the compiler tools](../../../docs/toolchain.md) · [Install to a blank test disk](../../../docs/installation.md) · [Coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14) · [Original test register](https://github.com/KirtusJ/Tailorbird-OS/issues/12)

## Which claims survived review?

| Claim | Discriminating check and result |
|---|---|
| A guest can build a real Canary module. | Exported the module, verdict, contract, reference page and results to a separate FAT image. After poweroff, compared the bytes with the pinned native CLI. The module was identical, including its checksum. Wrong input and a preexisting destination left no replacement or partial module. |
| An accepted module runs on the desktop. | Too broad. The guest interpreter handles a bounded set of straight-line u64 functions. It refuses an accepted function with a narrower argument type. The native guest example calls a prebuilt Canary function in the hall. General native module calls use the Linux CLI. |
| Humboldt reaches Emperor EH02. | The host terminal bridge translated source and HB03 into identical EH02. The guest exported the same 2,004 bytes as the native code command and passed them to the embedded receiver. The receiver refused plain text. This covers the EH02 profile. |
| Reproducing the compiler proves the answer. | False. Both paths share the compiler and checker. Four doubling cases and 32 operation cases also matched unsigned arithmetic computed in Python. The host suite includes 12 refusal cases for Canary and a separate EH02 rejection. |
| The installer can preserve non-targets and start an account. | Offline CD, two equal-sized virtio disks, wrong confirmation, cancel at end of scan, selected target, independent layout and loader checks, interrupted enrollment, detached restart, sign-in and exact note export passed. A same-port USB replacement and one nonzero byte in an otherwise blank image both stopped installation. NVMe cold boot reached setup. |
| A disk that starts has enough room to update. | Disproved on the 56 MiB startup partition. A new 64 MiB partition passed an update to a distinct loader and recovery from BEFORE.EFI. Existing disks do not grow. The most recent F trial had 8,103 free clusters after same-size staging and the directory reserve. |

## Evidence boundary

Director F and subagents worked on implementation, separate readers, failure cases and review. They share a development environment. These checks do not satisfy independent outside review. The guest tests used q35, QEMU TCG, OVMF and disposable regular files. The local monitor used HMP over stdio because Unix sockets were unavailable. Some early VM runs ended abruptly. They were excluded from passes. Complete retries reached the expected verdicts and shut down cleanly.

The disk dispatcher tests simulate reservation, service lifetime and media status. The installer fixture injects 34 I/O failures and 18 altered reads. The image reader rejects 14 damaged copies. Actual device flush guarantees, arbitrary power cuts, destructive upgrades and physical laptop compatibility remain outside this evidence. A damaged or partly written target is never automatically erased.

The installation criteria draw on [Ubuntu](https://ubuntu.com/desktop/docs/en/latest/tutorial/install-ubuntu-desktop/), [Windows](https://support.microsoft.com/en-us/windows/deployment/install-upgrade/reinstall-windows-with-the-installation-media), [UEFI GPT](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html) and [Canonical hardware coverage](https://certification.canonical.com/docs/programmes/desktop/Desktop_Coverage_Guide_24.04/). A whole-disk choice must be explicit. Detached boot, hardware support and durable storage require separate evidence.

## Replay the handoff

The [workspace](F.workspace.json) has 15 records, three locks and the exact image hashes for the individual trials. Those images were built at different integration checkpoints. None is a second release. [F.packet.json](F.packet.json) contains the finding and its 14 inputs. [F.bird.txt](F.bird.txt) is the Tailorbird exchange export. Setup, Host and Storage packets preserve earlier checkpoints.

Use [Lattice 7120710](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07) and a fresh database. From this directory run

```sh
export LATTICE_DB="$(mktemp -d)/F.sqlite"
lattice import F.workspace.json
lattice verify
lattice check-packet F.packet.json --against --sha256 6a13312e20ed6c092a554e7900570bfd68beaf261a67f1042f1eb57dcb1c896c
```

Fresh import, packet verification and byte-for-byte Tailorbird export replay passed. The receipt checks consistency of the evidence record. It cannot establish that the observations are true. Use the two guides above to rerun the implementation tests.
