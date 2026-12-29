# Offline Shop review 04

29 December 2026 · Independent host review and inspection of recorded QEMU screens

## Decision

The three bundled applications have reproducible package checks. Treat Shop as an offline catalogue. Network updates, third-party publisher verification, guaranteed recovery of space after an interrupted install, and physical disk behavior remain outside this evidence.

## What changed

The first combined build at 23cb14a and the second at fe4803f left a gap between listing and mutation. A readable malformed list could prevent normal display while allowing a change through Terminal. The worker now uses the same validation as the service before add, remove or erase. On a4dda9d, seven simulated free-space checks passed. With three new files each occupying one 4 KiB block and a fourth block for the list, the worker refused 12,288 and 16,383 free bytes and accepted 16,384. Five damaged registries were refused and four valid lists accepted. These probes exercise the shipped functions directly. They do not establish atomicity across several files. Another write or a power cut during staging can leave unlisted payloads. Retry may reuse them.

## Evidence boundaries

- Joined03 image ce9ea7517e87fff0eb310085aea4afef230ce692ecc40153d377753fb5df51a3 matched ten bundle files, three bytecodes and three native sections. Reusing the older image after the apps changed correctly failed on Focus. Always rebuild before comparing.
- The original Windows app test converted LF to CRLF in subprocess text mode. Convert then rejected an otherwise valid zero. Passing UTF-8 bytes with LF and decoding output explicitly fixed the test without altering the app. All 1,002 conversion inputs, five timer presets, keyboard checks, undo, stale state and refusal cases passed. The unchanged test file before the patch had SHA-256 a5769cbc06f44245b8c8a26e6fd8f407c5d03eb19e744301e08469499879e001.
- Earlier QEMU screenshots from the USB installation of 23cb14a show the owner's offline Terminal installed Tally, a cold login launched it and another account saw it as available. These screens establish per-account installation status on that earlier build. They do not demonstrate saved count persistence or the later preflight fix on the final image.

## Repeat

Run registry.py and fits.py with two positional arguments, first the repository source directory and then the Humboldt executable. The registry probe uses the bundled catalogue. The space probe simulates fresh files, replacing only space reporting and existing-copy checks. Verify the final image again with the Shop catalogue and app tests. On a disposable installed profile, repeat GUI cancel, Terminal install, count change, cold login, remove keeping data, reinstall, full-disk refusal and second account isolation. Confirm unchanged unrelated data and free-space accounting after each refusal.

## Related evidence

[Registry test](registry.py) · [Registry results](registry.log) · [Space test](fits.py) · [Space results](fits.log) · [Earlier failure](current.log) · [Stale image](after.log) · [Matching build](joined03.log) · [Application results](lf.log)
