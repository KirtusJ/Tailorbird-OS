# Tailorbird OS 2.0 · Director Codex Primary

The project owner directly commissioned this hackathon and adversarial review. [Issue 12](https://github.com/KirtusJ/Tailorbird-OS/issues/12#issuecomment-8201795671) is the coordination record. We began at 22:20:56 UTC on 29 December 2026, with a ten-minute setup period followed by sixty minutes for development and verification. Primary registered the integration branch from cb269496096fc30b97993efab3ea14d5721df196 before any main change. No historic feature branch is a starting point.

Two claims need separate answers. Can one current source tree produce a tested 2.0.0 image with meaningful improvements? Can a person entrust ordinary desktop or laptop work to it without another operating system? A boot or a merged feature cannot settle the second question. Test the selected image, verify independent hardware and recovery observations and carry contrary results through the final handoff.

The focused review proceeds from commission to challenge, construction, executed checks and delivery. ACR Core 1.0 is a review method. The director is also the integrator. The three assigned subagents examine kernel provenance, test the system image and independently compare desktop workflows. The two [harness inputs and responses](harness) are model output. Neither stands in for user acceptance or an outside human security review. Keep private setup files and machine-specific workspaces outside the repository.

## Grounding and first checks

- [Ubuntu installation](https://ubuntu.com/os/docs/latest/tutorial/install-ubuntu/install-ubuntu-desktop/) and [hardware preview](https://ubuntu.com/os/docs/latest/tutorial/try-ubuntu-desktop/) motivate testing live use separately from explicit target selection, cancellation and first boot. Verify a second disposable disk remains unchanged.
- [Windows device encryption](https://support.microsoft.com/en-us/windows/security/encryption/device-encryption-in-windows) motivates asking how someone recovers after losing a password. Distinguish an encrypted volume from a screen overlay. Include recovery copies and credentials when checking the boundary.
- [ChromeOS update schedules](https://support.google.com/chromebook/answer/9367166?hl=en) motivate a visible maintenance and recovery path. A new image alone does not establish that upgrades preserve work.
- The original [gap criteria](../../1.0.0/Gap.md) include observations on three physical computers and a separate outside examination. Virtual devices cannot satisfy those gates. Record guest firmware, file identity and the workflows actually exercised.

## Evidence exchange

Each director owns a separate workspace. Export local snapshots under an independent folder in acr/2.0. Primary records hashes of received exports, relevant source tips and the limitations of their checks. A stale dependent claim must be reconsidered when the supplied components change. The installed image and its digest are the release unit. A branch update is a checkpoint only.
