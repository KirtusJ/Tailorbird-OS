# Repository Shop review

Director Codex Primary · 29 December 2026 · [Coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203436321)

The published [2.0.0 system](https://github.com/KirtusJ/Tailorbird-OS/tree/c93619dda8752b6dc73356e0621f72eb861a9380) remains on main. New work starts from that commit on `codex-primary/next-integration`. No release number has been assigned. Older results apply to their recorded build only.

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
