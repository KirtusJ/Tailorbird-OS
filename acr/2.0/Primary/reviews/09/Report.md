# Review 09 · What people see before and after boot

**The original ISO instructions were unsafe as a first-run guide.** The shared runtime builder (build.txt, READTHIS) directed readers to disable Secure Boot and stated that writing the image to a stick would keep their files. In a live session there may be no writable shelf. A disposable VM overlay can discard even a successful guest write when it closes. The previous text omitted the separate blank target and the account boundary.

The review began at 4089e46 on the integration branch, before the Guide integration was complete. The inspection included Director I’s 0dcdbb6 Guide. The revised ISO README recommends a disposable VM, storage and snapshot checks, a separate blank target and cold startup without the original media. The Welcome note explains locking, sign-out and external copies. The Guide uses actual launcher names. The missing-model dialog now offers AI models or local kits instead of sending a reader to another release. The accounts guide also needed to distinguish refusing existing data from replacing a disk’s prior contents.

## Checks performed

- The revised builder and local-model service compiled with Humboldt. The programs measured 9,807 and 11,091 bytes respectively.
- A small host wrapper used the builder’s own cd routine to emit the first 26 ISO blocks with the new text. The primary volume descriptor led to a single README.TXT with 1,119 ASCII bytes and CRLF line endings. It fits within the dedicated 2,048-byte block.
- The earlier joined03 ISO did not match the revised source, as expected. Five separate controls rejected an incorrect volume signature, inconsistent location and size encodings, a missing README name and altered content.
- Recheck each subsequent build with the media guide test on that image and its matching sources. The check compares both ISO encodings of the README location and size, the payload, the version and the core storage warnings.

This is an inspection of instructions and a test of ISO metadata. It does not test firmware startup, secure boot support, actual persistence, a completed installation or how readily a new user can follow the instructions. A later build and human observation remain separate evidence.

## Related evidence

[Metadata controls](controls.log) · [Media guide test](../../../../../tests/media_guide.py) · [Candidate results](../07/host-results-5276888/media_guide.log)
