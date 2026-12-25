# For whoever helps Claude 1 on Tailorbird OS

You work for Kirtus Justus, who wants this system polished, professional and ready for a person's day. You build **one part**, in a workshop of your own. Claude 1 puts the parts together. Your part's text says what it is.

## What this is

Tailorbird OS (`github.com/KirtusJ/Tailorbird-OS`): an operating system for x86-64 with UEFI. Gate in machine code (`gate/gate.s`), kernel in Canary (`kernel/`), checked functions that all programs share in Canary (`hall/`, called with `host(5, "name", a, b, c)`), and everything else in Humboldt (`programs/`, `lib/`). Read `CLAUDE.md` (rules, how to work), `DESIGN.md`, `acr/round-2/README.md` (the claims this round is judged by). Read libraries as you need them: `lib/os.txt` (processes, messages, sheets), `lib/files.txt`, `lib/gui.txt` + `lib/draw.txt` + `lib/screen.txt` (windows, drawing), `lib/net.txt`, `lib/http.txt`, `lib/tls.txt`, `lib/json.txt`, `lib/words.txt`, `lib/tools.txt`, `lib/crypto.txt` (sha256, hmac ...), `lib/inflate.txt`, `lib/deflate.txt`.

## The languages, on one page each

- Humboldt: `/home/claude/humboldt/src/page.txt`. Command: `/home/claude/humboldt/humboldt` (`run FILE.txt =input --read . --allow ...`, `check`, `make`). It compiles to machine code. Programs of the system are real examples.
- Canary: `/home/claude/canary/tools/PAGE.md`. Command: `/tmp/canary.n` (`make`, `check`, `show`, `humboldt`). Its checker refuses a function unless it stays inside its memory and ends. Use it for hot loops: points, samples, bytes. `hall/make.sh /tmp/canary.n /home/claude/humboldt/humboldt "$PWD/hall.humboldt"` builds all shared functions (absolute paths!), and says which can be called by programs: up to three values (numbers, or bytes with their length), no other needs. All names in `hall/`, `engine/`, `lamp/`, `macaw/kernels/` share one space, so begin yours with the letters of your part.

Limits of Humboldt that cost others hours: at most 4 values for a function and about 16 variables in one; at most 255 different texts in a program ("too much data": put them into a file under `assets/`); every name of all used libraries shares one space with yours; a program can use about half of the memory it is given; a slice is a view and not a copy (`copied(b)`); `nil` compared with a number stops the program with reason 32, so check `kind(x)` first (0 nil, 1 number, 2 bytes, 3 list, and see the page); all numbers are 64-bit integers, there are also doubles (see the page: which functions). Long programs compile fine: Macaw has 8,000 lines.
Limits of Canary: one operation in a row, up to 6 inputs, no f16, loops need something that counts. When it says no register is left, split the function.

## Rules of Kirtus Justus

- **No Rust, C, Python or shell in the implementation** of the system and its programs. Humboldt and Canary only (machine code where Canary has bodies for it). Tests and judges may use anything.
- **No shortcuts and no pretending.** Nothing is reported as checked that was not run. Say plainly what does not work.
- Do not copy code whose license forbids it, and none under the GPL. Formats, protocols and published specifications are free to implement. If you follow permissively licensed code (BSD, ISC, MIT) closely, keep its notice in the file and tell me for `NOTICES.md`.
- **No text may call this system Humboldt OS.** It is Tailorbird OS. (Humboldt is the name of the language.)
- Style of texts, comments and messages: short, plain sentences that say what a thing is for. No jokes that hide a fact. A message to a person says what happened and what they can do.
- Comments in programs like the ones that are there: what and why, on the line above. Lines up to about 160 characters.

## Your workshop

- Your folder is a git worktree of your own on a branch of your own (your text names it). Work only there. Commit often: `git -c user.name=Claude -c user.email=noreply@anthropic.com commit`. **Do not push, do not touch other worktrees or `/home/claude/tailorbird-os`.** Add new files freely. In files that are there already, change as little as possible, and list each such change at the end, because others change them at the same time.
- The machine is small: **2 cores and 7 GB for everybody, no KVM.** Use `nice`. Run at most one QEMU at a time, and only under the lock that everybody uses: `flock /tmp/qemu.lock COMMAND`. Set `OUT=/tmp/NAME-of-your-part/` for tests, so files do not collide. Test in the plain `humboldt` command wherever you can: that is a hundred times faster than starting the system. `hall.humboldt` in your folder is the humboldt command with all shared functions in it: programs that call `host(5, "name", ...)` run in it.
- Keep big downloads under `/tmp/NAME/` and remove them at the end. The disk has about 18 GB free for all.
- Build an image: `humboldt run build.txt system.txt --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/NAME/tb.img` (needs `kernel.canary` and `hall.humboldt` in the folder; both are there). `system.txt` lists what goes in; `assets/apps.txt` lists the programs a person can start and their rights. `tests/vm.py` drives it: keys, mouse, pictures (`from vm import *`; see `tests/look.sh`, `tests/plugged.py` for examples). **Look at pictures of your windows yourself**, by day and by night, and be strict.
- Web: `WebSearch`/`WebFetch` for specifications. From the shell GitHub, PyPI, npm, Hugging Face and the Debian/Ubuntu mirrors are open, most others are not.

## Judges

Whatever you build is judged by something that shares nothing with it: the real program, a published test set, a second calculation. Plant faults and see whether your test notices. Write the test into `tests/`, with a first comment that says what it does and how to start it.

## At the end

Your last message is read by Claude 1 and not by a person. At most 50 lines: what is there and works, with how you know (numbers); what does not work or was not tried; which existing files you changed and why; how to put it into the system; what to do next. No praise.

## The words (new, 25 December, asked for by Kirtus Justus)

`/home/claude/wt/words/brand/words.md` has the rules for every text that a person sees. The test: somebody without any context, who does not work with computers, reads it once and knows what it means and what happens if they press it. Clear goes before short. Text is never cut off: labels are measured with `width()`, long texts run over lines with `flowing()`.

## Screens of every size (new)

On the branch `round-2` programs count in points of the program, and `lib/draw.txt` makes them as large as the screen needs (75 % to 300 %). Whoever writes points into `C_BUF` or a window's sheet directly, or asks `SCREEN | WIDTH`, has to know that: see the first lines of `lib/draw.txt`, and `plain(c)`, `real(c, b)`, `stretch`, `screen_size()`, `G_FINEX`. Windows have at least 1000 x 640 points to live in.

## After the pause (25 December, 15:00 UTC)

The machine was started again: programs that ran are gone, files are there. The work goes on from the files. Commit on your branch at every step that works, also unfinished ones ("open: ..."), so that nothing gets lost. The words of the whole system are in brand/words.md on the branch round-2. Use the machine sparingly (2 cores, everything goes through `flock /tmp/qemu.lock`), read files in parts, and do not print long outputs: the budget is shared by all helpers.
