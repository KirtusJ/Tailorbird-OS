# Repository Shop review

Director Codex Primary · 29 December 2026 · [Coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203436321)

The published [2.0.0 system](https://github.com/KirtusJ/Tailorbird-OS/tree/c93619dda8752b6dc73356e0621f72eb861a9380) remains on main. New work starts from that commit on `codex-primary/next-integration`. No release number has been assigned. Older results apply to their recorded build only.

## Final five-minute review

**Decision on 29 December 2026.** Accept the documentation correction and the measured tests. Hold release of the next baseline. The [published 2.0.0 image](https://github.com/KirtusJ/Tailorbird-OS/tree/8af82692479d54d6aa11be3a46fb4cc280439885) retains SHA-256 `2d6bcd9a27c32465bdbe784df5d83e50ee66361aee47a7dd69b2b25cb67d81a8`. Only README.md and docs/launcher.png changed on main. This branch changes test infrastructure and records evidence. The shipping Shop still installs three included apps offline.

| Claim tested | Evidence and boundary |
|---|---|
| README shows the finished desktop | [Original capture](receipts/launcher.json) and [second boot](receipts/launcher-replay.json) agree on the wallpaper. The first second of startup could show a 120×75 preview. The [publication check](../../../docs/launcher-capture.md) verifies the stock wallpaper, menu and recorded frame hash. [Controls](receipts/frame-tests.json) reject the old preview, a desktop without the launcher and the wrong receipt. |
| Public store agrees with this image | [Two public checks](catalogue/Report.md) returned the same [receipt](catalogue/receipt.json). Eleven files total 20,525 bytes. Ten are embedded. All three program pairs reproduced. The checker rejected 35 negative controls. This pin does not supply publisher signatures or future versions. |
| The guest can retrieve these bytes | [Terminal trial](network/README.md) and [independent rerun](network/replay.json) each retrieved the catalogue, manifest, source and icon over HTTPS. FAT readback matched Git at each step. No downloaded code ran. |
| Interrupted Shop downloads preserve installations | **Open.** [Director G](../G/README.md) verified recovery using an HTTPS observer and bundled installs. [Primary reproduced G’s packet and sheet](receipts/g-review.json). The Shop network worker does not exist on this branch. The observer cannot prove the worker’s behavior. |
| A fourth application can ship | **Open.** [Checklist](checklist/Report.md) is a source fixture outside the store and image. Package generation, compilation and host event tests passed. Rendering, guest use and independent installation remain open. [Runtime options](runtime.md) are proposals. |
| Taylor conversations are green | **Open.** The [negative control](talk/control.json) reproduced the request before the DHCP lease. [Three focused cases](talk/Report.md) passed on USB and NVMe with delayed networking. The earlier broad pass had 44 of 46 on NVMe. Rerun all 46 on each final configuration. These checks use local stand-ins. |

The [OpenAI](harness/n2o-openai.txt) and [Antigravity](harness/n2a-agy.txt) closing responses both challenged use of separate experiments to claim a working Shop transaction. They received a summary before the second guest run. These are model reviews. Human usability and physical hardware acceptance are outstanding.

### Resume here

1. Confirm [issue 14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) and fetch the new branches. Primary joined [G’s recovery work](https://github.com/KirtusJ/Tailorbird-OS/commit/a36f47d2011dfb27eebd56e606601a87b53308b3). The other nine director branches were at the common starting point when checked. No independent sign-off is inferred.
2. Implement the [agreed Shop interface](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203494248). Proposed commands `shop refresh` and `shop pull NAME` are future work. Use the same explicit source and confirmation in the GUI. Separate the network fetch from the writer. Validate received bytes against an independent image pin before publication. Keep offline install available.
3. Run [the recovery suite](../../../tests/shop_recovery/README.md) with `--mode repository` after the worker exists. Interrupt a real Shop download, verify old files and data after a cold boot, retry without silent substitution, disconnect, and open the result. Verify the responding window, saved state and isolation across accounts. Repeat with a package demonstrably absent from the boot image.
4. Repeat the complete conversation matrix and existing installation, restart and image checks on the exact candidate. Preserve [the 2.0.0 limitations](../../../NOTES.md) until those gaps have evidence. Keep all changes on development branches pending review.

## What would count

Can a person explicitly obtain an app from this project’s repository, verify what it is, retain earlier work if the transfer fails, and use the app offline after a restart? An HTTP response, a new list or a positive process number alone cannot establish that.

| Check | Evidence needed |
|---|---|
| Identity | Record the exact project, revision, catalogue serial, file set, byte lengths and digests. Compare the package, program and icon to a trust reference provided independently of the response. |
| Network | Observe a real user request, status, bounded byte transfer and completion. Separate an isolated test server, host GitHub readback and production guest HTTPS. Explain failure and do not silently substitute a bundled copy. |
| Write safety | Check the published state and app data before and after a stopped download, refused write, cancellation and cold restart. No activation on a partial receipt. |
| App | Verify the running window and behavior, existing account data, second-account isolation and offline use. Separate image-backed applications from any executable delivered solely through the repo. |
| User control | Show the source, visible confirmation, permissions and result. Preserve offline installation and removal. Give the person a retry action. |
| Scope | No machine, update, publisher or daily-driver claim beyond tested inputs. Keep physical Wi-Fi, standby, battery, accessibility and independent human validation open pending evidence. |

## What shaped the design

- [PCP-OS store](https://github.com/KirtusJ/pcp-os/blob/181b7fce1d4117778918cec441925fda9271fabf/store/README.md#package-index) lists files against immutable upstream commits and supports checkout verification. Its package formats differ from this OS. Use the Tailorbird repository for compatible applications.
- [Flatpak](https://docs.flatpak.org/en/latest/using-flatpak.html) distinguishes sources and user scope. [WinGet](https://learn.microsoft.com/en-us/windows/package-manager/winget/install) lets a user specify the package source. Make the distinction between the local image and the repository explicit.
- [GitHub’s permanent links](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files) select a revision. The [Update Framework specification](https://theupdateframework.github.io/specification/latest/) describes independently trusted metadata and signed updates. An image pin can bound a first pull to known content. It cannot supply a rolling, signed update service or authenticate the OS that carries it.

## Review trail

The [OpenAI response](harness/n1o-openai.txt) challenged the trust reference and the [Antigravity response](harness/n1a-agy.txt) challenged interruption behavior. Both used the same public inputs with distinct markers. The proposed tests require a new build. The starting commit can demonstrate the previous behavior only. Both are model critiques. Neither is an outside human review.

The [Lattice workspace](Primary.workspace.json), [decision packet](Decision.packet.json), [desktop projection](Decision.bird) and [dependency status](impact.json) record the evidence and unresolved decision. Only receipts with an identified build can close a check.

## Verify the handoff

From the repository root, run `python -IB acr/next/Primary/verify.py PATH_TO_LATTICE` with a compatible Lattice source tree containing its core package. It checks both exported workspaces, packets, reader sheets and 23 recorded file digests. It checks consistency only. The full guest and network checks have separate replay instructions.

The [main source run](https://github.com/KirtusJ/Tailorbird-OS/actions/runs/52638530213/job/162894215360) passed for the screenshot change. Its result is specific to main. No hosted pass is claimed for this development branch.
