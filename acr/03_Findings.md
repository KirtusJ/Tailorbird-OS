# 3 Findings

Everything that was found wrong with the system since it first ran as a whole, who found it, and what became of it. A finding counts as confirmed when it was seen to happen **here**, with a test of our own, before anything was repaired. The test stays.

Who: **R1** is a review that Kirtus Justus passed on as [issue 1](https://github.com/KirtusJ/Tailorbird-OS/issues/1) on 24 December 2026, made on commit `7dbe6b2` with a system built from its sources on Windows. **R2** is a second set of notes from the same source, given on the same day. Of R2 there were only notes: no code of it was seen, and none was taken over. **C1** is Claude 1, who built the system, so what C1 found is a self-check.

"Serious" means: something gets out of its bounds, or something the person was told is not true.

| | What was wrong | Who | Seen here | Repaired, and what keeps it so |
|---|---|---|---|---|
| F1 | **Serious. A program in a stall could write into `/secret`**: over the keys for models, over the token of MCP. A name was judged where a file came from and not where it went. Ordinary programs could do it too | R1 | yes: tries 19, 20, 21, 100, 101 of `tests/hostile.sh` got out | The check stands in `whole`, through which every name of a question goes. The same tries |
| F2 | **Serious. Any program with a window could have the desk run a file in the terminal**, which may do far more than the calculator | R1 | by reading. The try for it (106) stopped the desk first, which is F3 | Only programs whose line in `assets/apps.txt` says `runs`, and those that manage the system. Try 106 |
| F3 | The same question with a wrong kind of value stopped the desk. It was started again, but its windows were gone | C1 | yes, try 106 as it was first written | Try 115. `tests/hostile.sh` fails if any part of the system stops |
| F4 | A firewall rule that ended with the bytes 13 and 10, as Windows writes them, was not understood and had no effect | R1 | yes: 1,233 of 12,000 answers wrong once the judge writes such lines | 13 stands between words like a space. `tests/wall.py` |
| F5 | After a name was looked up, the rule for the address behind it was not asked for a ping | R1 | by reading | `resolved` in `programs/net.txt`. **No test yet** |
| F6 | What had just been installed could not be opened by name until somebody had opened the menu | R1 | by reading | The desk looks again before it says no. **No test yet** |
| F7 | A checkout on Windows changes the ends of lines, and then the kernel is refused | R1 | not here, there is no Windows | `.gitattributes` |
| F8 | A line in the window of the checkweighman and the place of windows of fixed size side by side | R1 | open | open |
| F9 | `tests/hostile.sh` read only the last 3,000 letters of the log. With more tries than before it would have been content with the last ones | C1 | yes: 50 tries counted of 80 | The program says how many there were, and the test compares |
| F10 | **Serious. Behind the end of a file larger than 256 KiB lay bytes of whatever was read or written before**, which can be a key | R2 | yes: `tests/shelf` found them on the second disk | Zeros. The judge now looks behind the end of every file |
| F11 | Writing: two waits for the disk for each file, and one file at a time | C1 | 609 files in a second with four programs, no more than with one | Everybody who waits is served together, with one wait: 1,381. A changed folder is one record now, so all of it moves or nothing |
| F12 | First version of F11: a file written and replaced in the same go could take everything promised with it that was in the same go | C1 | yes, `tests/shelf` found it after it was made to cut the power more often | Whoever touches such a file ends the go first |

From before: what was found while the system was first put together stands in [the notes](../NOTES.md#mistakes-of-mine-that-others-should-know-of).

## The judges themselves

A test that has never failed says little. What was planted, and whether it was noticed:

| Judge | Planted | Noticed |
|---|---|---|
| `tests/shelf` | contents not compared after a power cut; blocks free at once; answers before it is safe (two ways); no chain between records; everything believed that the disk holds; reading before writing is done; "done" although the disk refused; going on after a refusal; bytes behind the end | 10 of 10. "Going on after a refusal" with one of two starting numbers only |
| `tests/wall.py` | 13 not understood | yes |
| `tests/hostile.sh` | the system as it was: F1 and F3 | yes |

What `tests/shelf` cannot find: anything between the files and the real disk, that is the drivers. It plays the disk itself.
