# Candidate review 07

The frozen source at `527688880029b5d07e3036964cb22f53e8920180` passed all 41 Windows host checks. The [command receipt](host-matrix-5276888.txt) records arguments, exit codes, elapsed times and summaries, including silent checks. Each command ran once and returned zero. Nonempty logs are in [the results directory](host-results-5276888/). The previous 321c184 storage and launcher-caption failures were absent on both 95a7c59 and this candidate.

I checked 808 non-ISO Git blobs before and after the run. The 670 build inputs matched this source tree. The candidate image SHA-256 was `2d6bcd9a27c32465bdbe784df5d83e50ee66361aee47a7dd69b2b25cb67d81a8` before and after testing. The receipt SHA-256 was `0159db58ea1aa5389fee6d3bcd2a2e5c3d0b4f774d35b589a43ab1aebef1af24`. See `final-verify-5276888.log`.

Installer controls included 34 simulated I/O errors, 18 changed reads and one simulated installation. The Shop checks compared ten bundled files, three Humboldt programs and three native code sections to the candidate image. Other suites covered desktop fault handling, keyboard pointer operation, network transitions, USB flush and NCM behavior, Guide layout, Taylor privacy, Lattice and rights for 48 programs.

Separate checks in `ci-extra-5276888.txt` exercise the workflow command forms and the remaining space for update staging. The 64 MiB EFI partition had 88,671 free clusters and needed 80,637 for a same-size update, leaving 8,034 clusters of margin. See `assumptions-5276888.log` for the partition boundaries, launcher search terms, shutdown test targets at 100% scale, and USB fixture hook count.

This run used an isolated source copy, Windows Humboldt, Python 3.14.7 and Pillow. It did not boot the image, run Linux Hall, test physical devices, or check the tracked release ISO and release documents. Verify release versions and byte-for-byte image parity separately for the main branch. Full Linux CI and hardware checks remain separate.

All seven supplemental invocations passed. Three repeat existing tests with the workflow's environment-only argument form. The four additional scripts cover update capacity, shelf behavior, 8,000 firewall questions and 3,000 JSON inputs.

[Supplemental results](ci-extra-5276888.txt) · [Source and image verification](final-verify-5276888.log) · [Layout checks](assumptions-5276888.log)
