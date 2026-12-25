# 3 Findings

Everything that was found wrong with the system since it first ran as a whole, who found it, and what became of it. A finding counts as confirmed when it was seen to happen **here**, with a test of our own, before anything was repaired. The test stays.

Who: **R1** is a review that Kirtus Justus passed on as [issue 1](https://github.com/KirtusJ/Tailorbird-OS/issues/1) on 24 December 2026, made on commit `7dbe6b2` with a system built from its sources on Windows. **R2** is a second set of notes from the same source, given on the same day. Of R2 there were only notes: no code of it was seen, and none was taken over. **R3** is [issue 2](https://github.com/KirtusJ/Tailorbird-OS/issues/2): somebody used the system for an hour, with a model behind it, and made five things with it. The things and the pictures were looked at here as data. **C1** is Claude 1, who built the system, so what C1 found is a self-check.

"Serious" means: something gets out of its bounds, or something the person was told is not true.

| | What was wrong | Who | Seen here | Repaired, and what keeps it so |
|---|---|---|---|---|
| F1 | **Serious. A program in a stall could write into `/secret`**: over the keys for models, over the token of MCP. A name was judged where a file came from and not where it went. Ordinary programs could do it too | R1 | yes: tries 19, 20, 21, 100, 101 of `tests/hostile.sh` got out | The check stands in `whole`, through which every name of a question goes. The same tries |
| F2 | **Serious. Any program with a window could have the desk run a file in the terminal**, which may do far more than the calculator | R1 | by reading. The try for it (106) stopped the desk first, which is F3 | Only programs whose line in `assets/apps.txt` says `runs`, and those that manage the system. Try 106 |
| F3 | The same question with a wrong kind of value stopped the desk. It was started again, but its windows were gone | C1 | yes, try 106 as it was first written | Try 115. `tests/hostile.sh` fails if any part of the system stops |
| F4 | A firewall rule that ended with the bytes 13 and 10, as Windows writes them, was not understood and had no effect | R1 | yes: 1,233 of 12,000 answers wrong once the judge writes such lines | 13 stands between words like a space. `tests/wall.py` |
| F5 | After a name was looked up, the rule for the address behind it was not asked for a ping | R1 | by reading | `resolved` in `programs/net.txt`. **No test yet** |
| F6 | What had just been installed could not be opened by name until somebody had opened the menu | R1 | by reading | The desk looks again before it says no. `tests/programs` has none; the way in lines cannot show it. Seen by eye: "open it" right after installing |
| F7 | A checkout on Windows changes the ends of lines, and then the kernel is refused | R1 | not here, there is no Windows | `.gitattributes` |
| F8 | A line in the window of the checkweighman was cut off, and a window of fixed size stood beside the middle of its half | R1 | in the pictures of R1 | Shorter, and in the middle. Seen by eye |
| F9 | `tests/hostile.sh` read only the last 3,000 letters of the log. With more tries than before it would have been content with the last ones | C1 | yes: 50 tries counted of 80 | The program says how many there were, and the test compares |
| F10 | **Serious. Behind the end of a file larger than 256 KiB lay bytes of whatever was read or written before**, which can be a key | R2 | yes: `tests/shelf` found them on the second disk | Zeros. The judge now looks behind the end of every file |
| F11 | Writing: two waits for the disk for each file, and one file at a time | C1 | 609 files in a second with four programs, no more than with one | Everybody who waits is served together, with one wait: 1,381. A changed folder is one record now, so all of it moves or nothing |
| F12 | First version of F11: a file written and replaced in the same go could take everything promised with it that was in the same go | C1 | yes, `tests/shelf` found it after it was made to cut the power more often | Whoever touches such a file ends the go first |
| F13 | **One program in a stall could take all sheets of memory there are**, at no cost to itself, and then nobody could open a window | R2 | yes: 15 of 15 windows refused | The kernel counts: 1,024 for one program, 128 for one in a stall, and stalls leave half. Model, three planted faults, and `tests/greedy.sh` |
| F14 | One program could take all places for fonts, and others got another font in another size | R2 | yes | Stalls leave 13 of 31, and whoever comes too late gets the nearest size of the same font |
| F15 | **Four programs that open and close windows stopped the picture for everybody, for good.** The screen drew only when nobody asked it for anything | C1 | yes: nothing more happened after 7 minutes | It draws after 16 ms whatever else there is to do. The longest wait for a window is 112 ms under that load |
| F16 | **The same load kept the desk from answering anybody.** It worked through its events until there were none, and the kernel gives out signs before questions, so there was never a question | C1 | yes | 32 events in one go; in the kernel a question follows a sign if somebody asks. Model and planted fault |
| F17 | What the system itself asked stood in line behind everything that stalls asked: 2.3 s for the desk | C1 | yes | Who works in a stall lets the system go first, up to eight times in a row. 0.37 s in the worst case now |
| F18 | A stall could fill the table of all files with empty ones, and write past the eighth of the disk that is to stay free | R2 | by reading | A quarter of the table and an eighth of the disk stay free, counted with what is being written |
| F19 | A program in a stall could push away messages of the desk with its own | R2 | by reading | It cannot replace one that is still to be read |
| F20 | **"It compiles" was said of a script that did not compile where it went.** An example in `/programs` had the name of a library and was taken instead of it | R3 | yes, by reading and from the picture | The example has another name, and the checkweighman compares with the place where a script goes |
| F21 | What a builder says about his work was cut off without a sign of it | R3 | in the pictures | "..." at the end. "Read the text" shows the rest |

| F22 | What a stall was allowed to send was compared with the number of the other computer, although it had been allowed by its name. So nothing could have been sent | C1 | by reading | The network remembers what a stall called the other side. `tests/talk.py`, the network |
| F23 | The word budget of a model was charged with the longest answer there could be: used up after six questions | C1 | yes, in `tests/talk.py` | What was really written counts, by the server that sees it. The kernel still counts before, as a second limit |
| F24 | A table that ends with an empty line was refused | C1 | yes, `tests/talk.py` | Empty lines at the end are no rows |

| F25 | **A damaged file of settings kept the desk from starting**, and with it the whole system: it was read behind its end | C1, by a wrong file in a test | yes: `tests/damaged_settings.py`, 16 systems with nine damaged files each, none wrong since | The desk stops reading there |
| F26 | The journal got the same refusal every three seconds, from the system's own MCP server, which asks whether its door may open. Whatever mattered was lost among them | C1, by looking at the page | by eye | The same refusal is noted once in ten minutes |
| F27 | The close button of a new window was red, though nobody pointed at it: windows get the numbers of closed ones | C1, by looking | by eye | It is forgotten when a window closes |
| F28 | Nine pairs of colours had too little contrast for text | C1, `tests/contrast.py` | yes | Darker and lighter greys |
| F29 | Something that was replaced or removed could not be had back | C1, by [the comparison](05_Quality.md) | yes, `tests/talk.py`, back and back app | It is kept first |
| F30 | **A man in the middle without a key could cut a page short, and it counted as whole.** Three ways: a goodbye in the open, one changed bit, a cut line | Claude 2 (issue 3) | yes: `tests/outside/bad_servers.py`, 56 servers, 0 wrong. Run again by C1 after the merge | An answer that did not come to its end is none |
| F31 | **What a CA may sign was not looked at**, nor what a certificate is for, nor what is critical and unknown. 1,100 of 9,799 chains of x509-limbo were wrongly taken | Claude 2 | yes: `tests/outside/chains.py`. 19 are left, each explained in [the findings](claude-2/02_Findings.md) | `lib/trust.txt` |
| F32 | Signatures in more than one form were taken: 168 of Wycheproof's 7,803 | Claude 2 | yes: `tests/outside/vectors.py`, 0 now, run again by C1 with a fresh copy | One form only |
| F33 | **An application that crashed at once was offered with "running for two seconds without a fault".** The trial never heard how it ended | another Claude session (pull request 5) | yes: seen here on the system as it was, then `tests/talk.py`, a trial that fails | The trial asks to be told, and the fault goes back for repair |
| F34 | **After an NVMe disk was too slow once, "written" and "made safe" were said of things that were not.** The late answer was taken for the one to the next order | the same | yes, `tests/slow_disk.py` | The device begins anew after an order that was given up |
| F35 | A server that answers the same message twice damaged the queues of the kernel, and programs that had nothing to do with it never ran again | the same | yes, `tests/twice.sh`: nobody of five came to an end before, all do now | Whoever still stands in the line gets no answer. In the model too |
| F36 | A program of 31 bytes or less was taken for the name of one | the same | yes | With machine code beside it, it is a program |
| F37 | **A write that was refused could reach an AHCI or virtio disk later, with whatever the buffer held by then.** The other session named the gap, and here foreign numbers were found in the place | named in pull request 5, shown and repaired by C1 | yes, `tests/slow_disk.py` | Both begin anew like NVMe. For AHCI the disk behind the port is reset as well |
| F38 | After an order that failed, the port of an AHCI disk was not started again, as its specification asks. One bad place could have made a whole disk useless | C1, by reading | the emulator is more patient than the paper: `tests/bad_sector.py` passed before as well | The same beginning anew |
| F39 | For USB sticks "made safe" was always said, also when the stick had not answered | C1, by reading | no, the emulated stick never failed at it | Only if it worked, or if the stick says that it does not know the order |
| F40 | `read` without a desk showed nothing at all of a file with more than 64 KiB, and did not say so | C1, `tests/talk.py`, the journal | yes, with 387 KB | In pieces that end where a line ends |
| F41 | A line for people in the list of servers was shown as a server, and Tailorbird was told of it. Each new server would have added one more | C1, by looking at the window | yes, tools of others | Lines with # are none |
| F42 | In the window that asks, long lines of a change and long values for a tool were cut off at the edge. A person could have said yes to something they did not see | C1, by looking | by eye | They go on in the next line |
| F43 | A key could be read on the screen while it was typed | C1, by looking | by eye | Dots |
| F44 | The disk server had four places for the memory it shares. A fifth program that asked took away the place of the file system | C1, by reading, when the model on this computer needed more of them | by reading | 16 places, and only a program that has ended loses its own |
| F45 | A message "this process ended" was matched by number. Numbers are given again, so it could hit a new process that had nothing to do with it: a download was reported as stopped while it ran | C1, `tests/gallery.py` | that test | Who really ended is looked up by its whole token (`lives` in `lib/os.txt`), in all servers. It may explain the one connection named below that failed; that was not shown |
| F46 | A connection whose program had ended stayed until the other side closed it. 64 of them, and the computer could make no new one | C1, `tests/again.sh`: 1,136 of 1,200 failed | the same test, 0 of 1,200 now | The oldest without an owner gives way, and each has 60 seconds at most |
| F47 | The part that brings models compared an answer in words with a number, and stopped instead of saying "not enough room" | C1, `tests/gallery.py` | that test | Repaired there and in the model server |
| F48 | The guide in the system described the older one, and its second page was empty | C1, by looking, before the release | by eye | Written anew: the system, Tailorbird, and writing programs |
| F49 | The builder put a kernel into the image without looking whether its checksum fits. With one byte changed it went in | the third session, [issue 7](https://github.com/KirtusJ/Tailorbird-OS/issues/7) | a changed byte, seen here as well | The sum is computed. The checker itself runs when the module is made, not in the builder |
| F50 | A kernel function that may never end was built in without a word. One of those would stop the machine | the same | a planted loop: refused now | `kernel/make.sh` and `hall/make.sh` refuse it |
| F51 | The gate waited for the interrupt controller without a limit, and `layout.txt` did not say that two of its doors need not come back | the same, by reading | by reading. The start without x2APIC runs | A limit, and the sentence |
| F52 | A small model names what a thing is ("list") and not its kind of file ("text"). The answer was thrown away and asked for again, a minute and a half for nothing | C1, the first conversation with Qwen 9B in the system | `talk.py`, "a kind called ..." | 13 such words count as text, two as a table. Seen again with Qwen 9B itself: "a shopping list ..." came to the question whether it may go in, after 81 seconds |
| F53 | The page for a model on this computer says that it cannot look anything up. Asked what a canary in a coal mine is, Qwen 9B once answered, and once only said that it is not sure | C1, the second conversation with it | by reading the answers | **Open.** `assets/lamp.txt` should say that it may answer from what it knows |
| F54 | On a new clone `tests/gallery.py` stopped, because a folder was missing there. It had only run where the folder was | GitHub's machines | by running it there | The test makes it |

**Not confirmed:** in the file with what Taylor should remember (R3) a sentence is scrambled, as if the mark for typing had jumped. A sentence of 270 letters, typed here with the pointer over the field, arrived as it was. A click in the middle of typing does what is seen there, and is no fault.

What R3 shows, as somebody else's observation and not ours: the way of Anthropic with a model behind it, a table, a picture, a script, an application of 644 lines, a repair after a mistake the compiler found, and a change of something that was there. None of it was watched here.

From before: what was found while the system was first put together stands in [the notes](../NOTES.md#mistakes-of-mine-that-others-should-know-of).

## The judges themselves

A test that has never failed says little. What was planted, and whether it was noticed:

| Judge | Planted | Noticed |
|---|---|---|
| `tests/shelf` | contents not compared after a power cut; blocks free at once; answers before it is safe (two ways); no chain between records; everything believed that the disk holds; reading before writing is done; "done" although the disk refused; going on after a refusal; bytes behind the end | 10 of 10. "Going on after a refusal" with one of two starting numbers only |
| `tests/wall.py` | 13 not understood | yes |
| `tests/hostile.sh` | the system as it was: F1 and F3 | yes |
| `tests/kernel/model.py` | 31 faults in copies of the kernel | 31, once each is tried with several beginnings. With one beginning and 60,000 events six were missed |
| `tests/course.py` | 12 mistakes in what is done next | 12 |
| `tests/answer.py` | 7 mistakes in how an answer is read | 7. One only after answers with more than eight tools were added |
| `tests/slow_disk.py` | the drivers as they were: F34, F37 | yes, NVMe, AHCI and virtio each |
| `tests/journal_check.py` | one changed letter, one missing entry | both |
| `tests/greedy.sh` | the system as it was: F13, F15, F16 | yes |

What `tests/shelf` cannot find: anything between the files and the real disk, that is the drivers. It plays the disk itself. F34 and F37 lay exactly there, until `tests/slow_disk.py` and `tests/bad_sector.py` came.

The first conversation of `tests/lamp_talk.py` with Qwen 9B ran to its time limit although the answer had long been there: the test did not know what the end looks like. It does now.

A judge can be wrong as well: `tests/talk.py` read the log file of the emulator, in which a letter stands twice when the line was full for a moment. It looked like a damaged journal. Four readings of the same file, damaged in other places each time, and the line itself without damage, showed whose fault it was. It reads the line now.

Not explained: one connection to a server for tools failed with "there is no answer from its address", once in about 55, and in none of 800 tries after that.
