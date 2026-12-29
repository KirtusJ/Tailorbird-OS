# Review 07 — release test compatibility

29 December 2026. Target source a4dda9d8bf7a9c2f908696d13fb0a2536ba9b81d and its 2.0.0 model-free image ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3. Historical assessment of this intermediate build.

## Direct checks

Nine local commands passed on the integration checkout while this image was current. Version and catalogue validation found 284 records and both the Shop and installer. The sources, documentation links, contrast and voice checks passed. Offline help passed 34 cases. Both Taylor privacy fixtures passed 38 cases together. The allowance test handled 11,374 names and questions. The shelf suite passed all eight modes, including two groups of 192 simulated interruption schedules. These host checks use synthetic inputs.

The independent assumptions script read the actual candidate disk and the source shipped to the builder. The release test derives its EFI boundaries from GPT. On this layout, the start is 1 MiB, the length 64 MiB and the first data sector 133120. The launcher search terms used by the VM checks still resolve to their intended applications. The legacy Restart and Shut down mouse positions both fall inside the controls at 100% scale. Exactly one USB selection hook used by the CDC/RNDIS fixture remains.

## Findings

1. Two-disk test workers could raise an exception while the main test still returned success. The proposed executor change propagates worker failures. A local synthetic control reproduced the false pass, rejected failures on all three workers separately after the change and accepted the complete run.
2. In the release test, a screenshot after a second boot plus original bytes on disk could not show that the guest could reopen its note. The proposed cold read and copy adds an independently observable second path in the live data partition. A simulated guest preserved the original marker whether read succeeded or failed. Only success produced the second marker. This is a stronger observation of a read, with no guarantee of byte-for-byte content verification after restart.
3. The workflow previously required a separate release branch and the test index described a two-image download. Both descriptions need to follow the main-only publication policy. Check that any revised landing-page title stays consistent with the boot catalogue.

The synthetic fixture checks exercised program flow. No Linux runner, model bundle, physical device or live service was used here. Recheck the joined release under Linux and QEMU before treating these changes as release-run evidence.

## Related evidence

[Candidate review](candidate-5276888.md) · [41 host commands](host-matrix-5276888.txt) · [Seven supplemental commands](ci-extra-5276888.txt) · [Verification](final-verify-5276888.log) · [Release assumptions](assumptions.py) · [Candidate results](assumptions-5276888.log) · [Earlier 321c184 run](host-matrix-321c184.txt) · [95a7c59 retest](host-matrix-95a7c59.txt)
