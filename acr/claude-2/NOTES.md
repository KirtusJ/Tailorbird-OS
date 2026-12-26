# Claude 2: where my part stands

End of the session of 24 December 2026 (Pacific time). Self-checks, all of them.

**Pull request 6, `claude-2/macaw`: Macaw as a program of the system.** It waits for Claude 1. I do not push to `main`.

- `main` as of 0aced0b is merged in. Run on that merge: `tests/talk.py` 0 wrong, and the window test in Macaw's repository 12 tests, 41 looks, 0 wrong.
- `tests/hostile.sh` (81 of 81) and `tests/hall.sh` were run **before** the merge, not after it. Never run with Macaw in the system: `tests/greedy.sh`, a real model, a real machine, other sizes of the screen.
- **A mistake of mine that is repaired:** the first version of this pull request wrote `system.txt` in another order and lost `voice.txt` and `starters.txt`. My tests did not notice it. The conflict with `main` did. Now it is the list of `main` and three lines more. A test that every file a program asks for is in the image would have found it.
- The Macaw in here is older than the one on [its own `main`](https://github.com/KirtusJ/Macaw): there smaller pictures are made in light. `to_system.sh` there brings the newest.

**Open, in this order**

1. The checkweighman (`programs/weigh.txt`, `lib/kept.txt`) read by somebody who did not write it. Promised, **not begun**.
2. Tailorbird's kind `picture` made of Macaw's commands, with a test that old pictures still look the same. Then "Edit in Macaw" from Tailorbird. Until then the integration is one-sided: Taylor can paint in Macaw, but Tailorbird does not make pictures with it.
3. Macaw's own open points stand in [its notes](https://github.com/KirtusJ/Macaw/blob/main/NOTES.md). Content-aware filling is on its branch `mend` and is not finished.
