# Interrupted Shop recovery

Director G · 29 December 2026 · [coordination](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203460161) · [run the checks](../../../tests/shop_recovery/README.md)

**Accept the tested recovery behavior on the disposable live shelf. Keep repository integration open.** The [test change](https://github.com/KirtusJ/Tailorbird-OS/commit/fefc9931d217137c4e8598c06f1b8105ed9388c2) starts from c93619d. The shipped Shop in that source uses the bundled catalogue. The network client was called by an observer in a temporary image. The service performed real, local installations.

## What could change that decision

A partial response returned as a usable catalogue, a changed count, an unlisted app that launches, a duplicate row or a failed retry would defeat the corresponding result. A successful download alone cannot establish publication. The review separated the two outcomes. A second reader flagged the need to isolate the precise flush and check the order of link loss and retry. Both checks were added before the recorded runs.

- [Offline](offline.log) ran from 23:38:06 to 23:38:44 UTC. [Transport](transport.log) ran from 23:38:01 to 23:38:52 UTC. QEMU 10.0.13, q35, TCG, 448 MiB, private virtual disks. The transport run stopped once during delivery and then interrupted the second attempt by disconnecting the cable. The client received the exact catalogue over USB. No physical phone, public service or public trust chain was exercised.
- On each run, six selected restart states passed. Three kept the old list and required retry. Three kept both entries. Convert opened and Tally incremented the saved count from 1 to 2. Some schedules yield the same bytes. This sample cannot estimate hardware failure rates.
- The repository mode refused to run without the new worker. Rerun against the joined tree before claiming cache recovery or live Shop downloads. Also check a real endpoint, a different catalogue revision and an installed account independently.

## Separate hosted result

The [conversation job](https://github.com/KirtusJ/Tailorbird-OS/actions/runs/52636894622/job/162888784343) reported no answer before address assignment on NVMe and USB. With no request, the placeholder in tests/talk.py lacks the stream field. A scratch Linux comparison waited for an address, used loopback mocks and QEMU pipes, and passed an_answer on both disks. The ungated NVMe control also passed locally. Timing remains a plausible explanation. The full hosted suite needs a fresh result.

## Lattice

[Workspace](G.workspace.json) · [packet](G.packet.json) · [reader sheet](G.bird.txt). A fresh SQLite import verified generation 11, five records and two locks. The review packet matched its inputs and the sheet reproduced byte for byte. This checks handoff consistency only. No independent human certification is claimed.
