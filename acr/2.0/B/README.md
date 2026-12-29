# Director B · Private accounts and sessions

**Partial support in emulation.** A clean installation can create local accounts offline, store separate private files, lock, restart to sign out and recover the planted notes. This evidence is insufficient for a daily-driver, independent review or hardware acceptance claim.

Start with the [account guide](../../../docs/accounts.md) for supported controls and recovery limits. [Main](https://github.com/KirtusJ/Tailorbird-OS/tree/main) is the distribution point. Revisions below identify test inputs only. The directors recorded commissioning in [#12](https://github.com/KirtusJ/Tailorbird-OS/issues/12) and moved coordination to [#14](https://github.com/KirtusJ/Tailorbird-OS/issues/14) at 22:50 UTC.

## Review question and method

Kirtus Justus commissioned a clean 2.0 baseline. Could a second person use the same installation without inheriting private files, authorizations or a running desktop? Could the first person get their work back after a restart or a failed save?

Director B ran a focused, tool-assisted self-check with separate implementation and test helpers for the session screen, storage and workflow checks. It began with no directional expectation. Scope is partial, calibration absent. The maintainer retains the release decision. Primary integrates. The [ACR source](https://github.com/KirtusJ/acr-protocol/tree/532032da7f9b6182f3da14076672cb0a590ec90f) and the pre-construction lock in [B.workspace.json](B.workspace.json) fix the starting assumptions. A second implementation of the disk reader checks outputs. It is part of this team and does not constitute outside certification.

### Why these tests

* [Ubuntu installation](https://ubuntu.com/desktop/docs/en/latest/tutorial/install-ubuntu-desktop/) separates destructive storage decisions and first use. Exercise the actual installer, count writes and remove the media. A copied installer marker alone cannot show correct disk selection.
* [GNOME accounts](https://help.gnome.org/gnome-help/user-add.html), [password changes](https://help.gnome.org/gnome-help/user-changepassword.html) and [session controls](https://help.gnome.org/gnome-help/shell-exit.html) motivated privileged approval for adding users, checking the current password before changing it, preserving apps on lock and ending them at sign-out. Here a user switch requires a complete restart.
* [Linux filesystem encryption](https://docs.kernel.org/filesystems/fscrypt.html) distinguishes offline name and content protection from a live system. Check the stopped disk, committed files, Trash, copies and journal separately. No claim of equivalent implementation or protection.
* [Apple FileVault](https://support.apple.com/en-ca/guide/security/sec4c6dc1b6e/web) provides a useful comparison for wrapping keys, hardware trust and recovery. This implementation has no hardware-bound key store, recovery key or administrator reset.

### Case for the design

An account has an independent file area rather than a shared tree with a cosmetic login. The screen collects the current password and limits input to that prompt. The file service verifies and opens the selected key before serving applications. A restarted session discards open processes and grants. A lock keeps them running. The same private block I/O covers metadata, journal and ordinary writes. A password change replaces the two records protecting the key without rewriting the files.

### What would invalidate the claim

A login overlay could hide an already active desktop. A test that only checks whether the machine switched off could miss an internal failure. Finding no readable marker on disk would also be consistent with saving nothing. A successful first login could still lose the account on reboot.

Require the correct service sequence, a visible wrong-password refusal, an authenticated readback of each planted file from stopped media, the other profile's absence of those markers, and independent cold boots. Record both copies of the account header when testing an interrupted update. Check the disk digest whenever refusal should have left it untouched. A retry after a fault has to recover the expected data, not merely reach a desktop.

## Storage contract

Only a new installation has GPT data attribute bit 60 and the initial `TBSETUP2` record. Four primary and four mirror records occupy the first 4096 bytes. A pending `TBMAKE02` record precedes initialization of an unserved slot. The file service writes and flushes an authenticated empty shelf, reopens it, publishes the mirror and finally the primary. Each account-record write requires a flush and byte comparison. Unknown or ambiguous records stop the private mount. There is no automatic conversion of existing live volumes.

Each published `TBUSER02` record contains a public username and geometry. A fresh 32-byte salt, 600,000 PBKDF2-HMAC-SHA256 iterations and a 12-byte nonce protect a random 32-byte file key using ChaCha20-Poly1305. The header checksum detects accidental damage. Authentication of the wrapper is a separate check. A password-change mirror includes the previous record digest in authenticated data. Only a matching predecessor is accepted if both copies exist but disagree. Opening the new wrapper and file area precedes repair of an interrupted primary update.

Each logical block uses nine 512-byte sectors for a 4096-byte payload. A fresh random 32-byte salt and the file key feed HKDF-SHA256. The version and logical address enter the derivation and authentication. A one-use derived key permits one fixed nonce. This relies on fresh randomness on every write, including across restarts. The software withholds an entire read until all requested blocks authenticate. An authentic earlier copy at the same address can still be replayed. The journal and checksum are additional consistency checks, without a trusted freshness counter.

The design uses [RFC 8018 §5.2](https://www.rfc-editor.org/rfc/rfc8018#section-5.2), [RFC 2104 §4](https://www.rfc-editor.org/rfc/rfc2104#section-4), [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869), [RFC 8439 §2.8](https://www.rfc-editor.org/rfc/rfc8439#section-2.8) and [RFC 7914 §11](https://www.rfc-editor.org/rfc/rfc7914#section-11). The cost follows [OWASP's PBKDF2 guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html). OWASP prefers a memory-hard option for new password storage. This choice reuses SHA-256 in the native runtime. No FIPS validation or independent cryptographic assurance is claimed.

## Evidence register

Director B and helpers, 29 December 2026 UTC. QEMU 10.0.13 TCG, q35, CPU max, two cores, OVMF 4 MiB, virtio storage, no NIC for private sessions. Default guest display 1280×800. Typical guest memory 1024 MiB, 896 MiB during installer checks, 640 MiB on full-disk and power reruns, 512 MiB for Taylor. The host used a stdio monitor and serial FIFO in place of Unix sockets. Each case used synthetic data and disposable regular files. A process killed on the host counts as incomplete. Only the indicated full reruns count.

| Input | SHA-256 of built ISO | Purpose |
| --- | --- | --- |
| [Original main](https://github.com/KirtusJ/Tailorbird-OS/commit/cb269496096fc30b97993efab3ea14d5721df196) | `5b178fb25a585c72bb4ea0cff87d6b9310c54e753808ee01e460a12beb569533` | Rebuild control |
| [First private profile](https://github.com/KirtusJ/Tailorbird-OS/commit/742dd0a733235731a536d8ee62ff34d3730f1a50) | `81c150cacf4b291fc468d3b5cd681a8befff567292a5636325d0874a7dd113c1` | Two accounts and interruption tests |
| [First integration](https://github.com/KirtusJ/Tailorbird-OS/commit/23cb14a5ebb7671024140a60672e077b2e45ef01) | `ecddec30666f400a5125ec6e5514912f52a14264ccf18c51fba9b76f61c741e0` | Installer, detached profiles, Trash, full disk, Taylor |
| [Four-user revision](https://github.com/KirtusJ/Tailorbird-OS/commit/c4aab6d727bffab600f1128323881d8893368155) | `d41427e7ccfc75d4779c0f6ba511df9523317c5adc0ad2d3ee74379751e41ce2` | Six cold boots and password change on user four |
| [Power revision](https://github.com/KirtusJ/Tailorbird-OS/commit/1733df7056d51243f3b8e61f2ef03ae86052bcad) | `f7099efe7ff1e6143136a79ef541b7ebe9e07e993578dc4765ab022711dac88c` | Pre-login shutdown with unchanged disk checks |
| [Terminal revision](https://github.com/KirtusJ/Tailorbird-OS/commit/9e58fa1c5ae7a9c002d69655c8adb57964e8c6dd) | `691aee544ba76d3fec9b3e92a7cb9c68b7804a3682f1ff10bb278b694c5e1a43` | Full-disk advice and successful save after reclaim |
| [Second integration](https://github.com/KirtusJ/Tailorbird-OS/commit/a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d) | `ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3` | 64 MiB system partition, real installer, changed credentials, Taylor |

Build inputs were Humboldt `32e42db79d6a222f8ee434e8cf417022855d6b6c` and Canary `40454ed08d8c0da3f647e7894f0ff05c27acad36`. For the private images the native hall digest is `9127dc663e74ad7f537c1aff138b17e83e6b0c9bee12a94e5e71602abf032479` and the kernel digest is `cbe3317f1a165371f5e2e5a55aed8edb7abad4cf4de0f256d80690a2eaf6f2dd`. Reuse of these verified build outputs for combined images does not count as an independent compiler rebuild.

### Observations by case

| Case | Observation | Limit |
| --- | --- | --- |
| D02 · real installer | First integration booted from CD beside two 192 MiB disks. Mismatch and cancellation each reported zero writes. Confirmed install reported 0 CD, 0 decoy and 25 target operations. The CD and decoy were byte-identical afterward. The layout reader rejected 14 changed copies. | QEMU reports operations, not physical durability. The early geometry predates the larger system partition. |
| D03 · user switch | Removed the installer. Owner enrolled, wrote, replaced, removed, locked, resumed and signed out. Wrong credentials did not open files or add a user. Second user saw a failed read for the owner's note and saved their own. Individual cold logins displayed the correct notes. On the four-user revision every user kept distinct content at one path, F2 stopped at four, F3 changed user four and a typo retained that selection. | Fixed equal allocation. A shared boot image and trusted OS components remain. |
| D03 · prompts | On the four-user source a disposable test client exercised 16 interaction checks at 30 and 120 seconds. Cancel, expiry, password mismatch, masked text, held modifiers, dirty-window prompts and sign-out were also checked during development. A fixture initially clicked confirmation instead of the read-only name. Correcting the coordinates resolved the mismatch. | The prompt client replaces a file-service conversation. This test supplements real sign-in. |
| D03 · supervisor | Instrumented desktop, real screen and file services. Live honored console mode. Private ignored it. Loss of either service while locked ended the session. Next boot waited for sign-in. | Abrupt shutdown can lose unsaved edits. No hang or physical failure guarantee. |
| D04 · host checks | Four production-cost input lengths, two invalid salt lengths, two first-block KDF vectors with test settings, 20 directory cases and 13 input cases. Compared independent HKDF and AEAD bytes. Exercised missing randomness, refused I/O, bounds, journal and checkpoint replay and withheld partial reads. | Standalone Linux harnesses replace selected system services. |
| D04 · account interruption | Seven first-profile boots covered an interruption during setup, refusal of the primary record, recovery from a committed mirror and four disk-damage cases with no desktop or disk change. A separate password-change development image `1435845a45b8ad8347f58eb77e5be3a6f89e5b2d3c38ccfddb33470b0524e5f7` denied a primary write. After restart only the new credential opened the mirror. A second change preserved the note through lock and restart. | Some cases use injected I/O refusal or deliberate fixture changes. A torn sector may still be unrecoverable. |
| D04 · contents | On the first integration, stopped-image scans found none of the supplied private markers in plain text. An independent reader authenticated the journal, current names, contents and mock model setting. Separate Files tests moved a note to Trash, restored it after reboot and confirmed the original and a backup file again after another restart. | Tests plant specific markers. The reader ignores superseded data for current-file comparisons. Deletion does not erase earlier copies. |
| D04 · capacity | At zero free data blocks, the 640 MiB guest retained existing and unrelated data, rejected replacement and a new nonempty file and still saved an empty file. Cold login and removal of a 512 KiB filler restored writes. The host verified 1,595 then 1,469 records. | The full-disk fixture uses the small profile layout. Terminal initially gave only a generic error. |
| D11 · power | A rejected prototype reached a normal QEMU exit via a stopped service. The revised test now demands a clean pre-login power event, no failed services and equal disk digests. Passed at setup, sign-in and a missing directory. Mouse cancel cleared the password. F12 had no effect on the locked session. | The startup process handles power, with no new permission for the screen. |
| D16 · Taylor | On the first integration the offline kit screen showed permission and approval details. Declining a timer left no app. An approved counter opened and retained 1. After restart a second user had empty memory and no inherited app, then saved their own note. The owner recovered the counter. Two declined trial files remained in the owner's private workspace. | Declining installation does not erase the trial. No remote model or online service tested. The first exploratory VM ended by host signal before sign-out. |

### Follow-up on the second integration

[Selected test outputs](observations.json) include the host-transport interruptions and completed reruns. The second integration predates the B Power control and Terminal advice. The individual results above do not automatically transfer to a later image.

* **D02–04, 23:00:08–23:02:25 UTC.** CD installation with two 192 MiB disks, 896 MiB installer and 512 MiB private guests. Before consent the three write counts were each 0/0/0. After consent they were 0/0/27. The CD and decoy hashes were unchanged, and 14 changed layouts were rejected. After detaching the CD, owner setup, wrong credentials, lock and resume, F2 authorization and two separate cold logins passed. Screen text and stopped-media reads agreed on distinct saved notes. Each area had 7,167 logical blocks before filesystem overhead.
* **D04, completed 23:04:19 UTC.** The 448 MiB test repeated an interrupted credential change and a second successful change. Only the newer credential opened the committed mirror. Lock rejected the superseded password. The cold reader recovered the saved file. The separate Terminal revision also gave the storage-full message on both the failed replacement and the failed new file, then restored normal saves after space was reclaimed.
* **D16, 384 MiB, no NIC.** The same timer decline, approved counter, new user's empty Taylor memory and Made list, then owner counter readback succeeded. Two trial files remained. The local host driver split the test at the existing cold boot boundaries and compressed each stopped fixture. The host stopped a guest with signal 9 during both the first and last stages. Each affected stage ran again from its unchanged pre-boot digest. There was no successful uninterrupted run on this image. Two earlier attempts on intermediate `fe4803f` also lost the host process. No cause is inferred from signal 9 alone.
* **Limits.** The initial Power prototype used the wrong authority. Its VM process returned zero despite a stopped screen. It was never handed off. Two image builds also ended early under host load, and an earlier Terminal trial lost its monitor. Incomplete runs provide no positive evidence. In the source check on `a4dda9d`, the old rights test could not see the desk's installer-only DISK permission. The corresponding desk grant and real installer were present. Director A supplied an updated test separately. Rerun on the integrated tree before release.

## Replay

From the repository root use the repository's full build procedure first. These examples assume `HUMBOLDT` points to the executable and the built ISO is called `made.iso`. The interpreter used by the low-level host tests is the newly built `hall.humboldt`. Host checks use Python 3.11 or newer and the Python cryptography library. Guest checks also use Pillow, QEMU and OVMF, with the default 1280×800 desktop unless a test selects otherwise. The Taylor check uses English Tesseract. Use a different empty evidence directory for each run. Do not use a personal or provisioned disk.

```sh
python3 tests/rights.py
python3 tests/password.py ./hall.humboldt
python3 tests/profile_directory.py ./hall.humboldt
python3 tests/privateblocks.py ./hall.humboldt
OUT=/tmp/b-installer python3 tests/accounts.py made.iso --install
OUT=/tmp/b-four python3 tests/profile_four.py made.iso
OUT=/tmp/b-change python3 tests/profile_change.py made.iso
OUT=/tmp/b-interrupt python3 tests/profile_interrupt.py made.iso
OUT=/tmp/b-power python3 tests/profile_power.py made.iso
OUT=/tmp/b-space python3 tests/profile_space.py made.iso
OUT=/tmp/b-trash python3 tests/profile_trash.py made.iso
OUT=/tmp/b-taylor python3 tests/profile_taylor.py made.iso
OUT=/tmp/b-prompts python3 tests/session.py "$HUMBOLDT"
OUT=/tmp/b-restart python3 tests/profile_restart.py "$HUMBOLDT"
```

Only the `--install` run above operates the real installer. The other disk cases copy a blank build image into a temporary file and set the handoff fields. The last two commands deliberately instrument a disposable build. Compare the cold-login screenshots with independent reader results. Treat an abnormal exit, missing observation or stalled VM as incomplete regardless of later checks.

### Lattice exchange

The [pinned Lattice source](https://github.com/KirtusJ/Lattice/tree/712071097c1ab8155fb35a4e12cdd62ff571bb07) produced both artifacts. [B.workspace.json](B.workspace.json) contains the full revision history and locks. [B.packet.json](B.packet.json) contains the selected finding and exact cited inputs. A consistent packet verifies its provenance within that workspace. It cannot establish the truth of a test report.

```sh
db="$(mktemp -d)/B.sqlite"
lattice --db "$db" import acr/2.0/B/B.workspace.json
lattice --db "$db" verify
lattice --db "$db" check-packet acr/2.0/B/B.packet.json --against --sha256 9c92ec1b4c2df48d762f1c839aef9eaac117d4ae7958e460cf0092d901365e98
lattice --db "$db" diagnostics
```

At handoff, generation 4 held 17 records and three locks. The receipt matched in a fresh database, with 16 pinned inputs and zero warnings. The OS document engine from the second integration, run with host Humboldt, returned the canonical workspace bytes unchanged. Its snapshot digest is `9a7e7f121702dda3b1159a50c3690013b67f59ab2d79b9b9a9b3afed6a55e519`. The SHA-256 of [observations.json](observations.json) is `9b06ab32698d8e8d9a39bcd5e55586dea2f7b7245adc31050f8561a04e3739a3`. The command-line export files include a trailing newline outside the canonical packet and workspace digests.
