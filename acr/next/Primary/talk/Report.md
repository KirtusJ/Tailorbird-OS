# Conversations regression

Candidate for integration is **tests/talk.py only**. SHA-256 is 31d67e1e3632122165c4eccae8d2660da051f6925bd58195dd9c63d80e3ced48. Based on c93619dda8752b6dc73356e0621f72eb861a9380. The original checkout is untouched.

[Hosted job 162888784343](https://github.com/KirtusJ/Tailorbird-OS/actions/runs/52636894622/job/162888784343) failed twice. Both logs show the first model request failing before the network card and 10.0.2.15 lease appeared. The fixture then substituted an empty request and raised KeyError on stream.

The candidate requires console and DHCP readiness, binds the three mock servers to loopback, diagnoses missing requests by expected and observed count, and requires a true streaming flag. It waits for the second answer and checks both requests when an invalid kind triggers a retry. Resetting the stand-in mid-retry had caused a real busy-model refusal in case 29. All 46 registered cases remain.

The Windows runner used QEMU 11.1.0, TCG, Q35, UEFI, 1024 MiB, two virtual CPUs and disposable image snapshots. The 300-part console image used both tests/console.sh fixture entries and only local model URLs. The optional MCP SDK 2.4.1 fixture used a scratch-only loopback binding and explicit host allowlist for 127.0.0.1 and its QEMU alias 10.0.2.2 at port 8083. No live model or external account was used.

- Initial DHCP fix passed an_answer on USB and NVMe with both stand-ins.
- First full NVMe run with the initial fix passed 44 of 46 cases. It exposed the retry race and a mismatch between the scratch SDK loopback binding and QEMU Host header. No unexpected process stops occurred.
- The broad USB run was stopped early for focused checks before handoff. The complete final matrix still requires a hosted rerun.
- Negative controls rejected console-only readiness, a partial address, and missing first or second requests. Both complete readiness orders passed.
## Final focused result

The final candidate passed an_answer, kind_by_another_name and the_official_sdk on both USB and NVMe, with **zero wrong and no unexpected stops**. Each VM booted with its virtual cable disconnected. QMP restored the cable 1.25 seconds after console readiness. The first model command followed the DHCP lease in both guests. The local controller also checked for all four streamed replies across both model formats, completion of the rejected-kind retry before the next model choice, and unchanged backing and candidate hashes.

| Disk | Console ready | Network ready | Total |
|---|---:|---:|---:|
| NVMe | 6.79 s | 8.20 s | 16.91 s |
| USB | 9.42 s | 10.93 s | 19.74 s |

See receipt.json for the machine-readable results. Timing uses host elapsed time from VM startup. The original test on a matching delayed NVMe boot reproduced the failed first command before the lease. These focused checks cover both previously failing cases. The entire final 46-case run on both disks remains unverified.
