# Findings of the second review

Each with who found it, how it was seen, and what became of it.

| | What | Found by | Seen how | State |
|---|---|---|---|---|
| S1 | A disk that was made larger after the first start keeps its old size for files: 50 MB of 8 GB. Every model then says "not enough room" | Kirtus Justus | started once, enlarged, started again: no growth. Only an empty shelf ever grew | Repaired: the part for files grows at every start, also when it is in use. `tests/plugged.py grow` |
| S2 | Settings said "Made of programs in Humboldt", cut off at the edge of the window | Kirtus Justus | his picture | |
| S3 | A new stick is taken for the one that was pulled out, and gets writes meant for it | a safety check by another session, [issue 9](https://github.com/KirtusJ/Tailorbird-OS/issues/9) | their steps | Repaired: a disk gets a number that nobody gets after it, a changed card is noticed, and all controllers are driven. `plugged.py swap`, `own` |
| S4 | `boot FILE` replaces the loader on an internal disk if the stick is not seen | the same | their steps | Repaired: the gate tells which partition the system came from, and only that one is written. `plugged.py boot` |
| S5 | Fourteen faults, from lost files on sticks to keys that go to the wrong window | another session, [pull request 8](https://github.com/KirtusJ/Tailorbird-OS/pull/8) | a test for each, which fails before the repair | Merged after reading, their judges run here: 0 wrong |
| S6 | If a file could not be saved, the program that wanted to save it stopped, and what was in its window was gone: Text, Drawing, Web and Terminal. The answer "nothing" was compared with a number | Claude 1, `plugged.py own` | the terminal stopped when the stick was out | Repaired in all four: `is_saved` in `lib/files.txt` |
| S7 | The stick with the files is pulled out: nothing said so, and nothing went on when it came back | Claude 1, thinking about S3 | `plugged.py own` | The bar says it, and the same stick is recognised when it comes back |
