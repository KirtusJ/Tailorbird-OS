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
