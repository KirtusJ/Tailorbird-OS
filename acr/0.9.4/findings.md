# What an outside review found, and what became of it in 0.9.4

On 25 December 2026 Kirtus Justus passed on a review of all branches by somebody outside the project ("Deep Security & Systems Audit", about 90 findings). **All credit for the findings on this page is theirs, unless a line says otherwise.** The checks, the repairs and the tests are by Claude, in a session of its own.

Each finding was compared with the code. "Main" is `f33bc2f`, which is 0.9.3. "Round 2" is `618898c`.

| Word | What it means |
|---|---|
| **run** | A test shows it on 0.9.3. The same test passes on 0.9.4 |
| **read** | The code says so. No test makes it happen |
| **partly** | Some of it is right, and the line says which part |
| **no** | The code does not do this, or it does no harm |
| **not checked** | Nobody here could decide it |

**Repaired** has a check in the code. **Open** is known and stays as it is in 0.9.4.

**Which branch.** Of the files that were repaired, `kernel/begin.txt`, `memory.txt`, `rooms.txt`, `stalls.txt`, and in `programs/` `net`, `files`, `fat`, `disk`, `usb`, `card`, `models`, `maker`, `builder` and `console`, are the same bytes on both branches. So each finding there is true for round 2 as well. `gate.s`, `weigh`, `desk`, `screen` and `http` differ in other places than the ones named here. Round 2 has none of these repairs until this branch is merged into it.

**What our own reviews had seen before.** K-09 (round 2 has the repair), the missing order of the publishing steps (CI-02), the open doors for DHCP and DNS (NW-04, NW-05, in the notes as gaps), and the equal numbers of partitions (ST-09, in the notes). Everything else marked *run* or *read* is new. Two sentences in our own records were wrong because of it: "83 ways, none open" was true for those 83 ways only, claims C4 and C7 did not hold for 0.9.3, and K-01 would have opened C3 and C5 as well.

## Kernel, gate, hall

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| K-01 | An answer of the kernel can be written outside of the memory of whoever asked, into pages that all programs share | **run**, in the kernel's test bench: 9 of 14 places wrong. A program in a stall could have changed the functions that every other program calls | Repaired. `room()` and `page()` have both ends. `tests/kernel/heap.py`, a new kind of question in `model.py`, planted faults in `faults.py` |
| K-02 | The same way takes shared tables of pages and never gives them back | **run**, with K-01 | Repaired with K-01 |
| K-03 | A stall can fill the journal until older entries are written over | **run** | Repaired: a stall is refused before the journal is full of its entries |
| K-04 | Computers with x2APIC: other cores fault at their start, and a long number of the first core is cut | **partly**: true where the firmware leaves x2APIC on. The emulator does not start that way | Repaired from the handbooks. Only a real computer can show it |
| K-05 | Protection against guesses of the processor: nothing on AMD, a term of a stall left out, `VERW` too early, one set of tables | **partly**. AMD and the term: read. `VERW` and separate tables: a choice, now written down | The first two repaired, the others open |
| K-06 | Code for a new program is not counted, and a sheet is lost after a failure | **read**. The loss: right. What is not counted is at most 16 MiB for a short time | The loss repaired |
| K-07 | A narrow place that ends in `/` becomes wide again | **run** | Repaired |
| K-08 | A program with the right to devices can reach the controller of interrupts and the firmware | **run**, in the test bench. Only the drivers have that right, never a stall. No IOMMU is used: right | The two places are refused. IOMMU open |
| K-09 | Names of parts and an answer share scratch space | **read**, only on main | Repaired, as on round 2 |
| K-10 | An old number of a program that ended can fetch the end of a newer one | **run** | Repaired |
| K-11 | Memory that was lent for writing stays writable when it is lent again for reading | **read**. The same program had the right before | Open |
| K-12 | Lines about grants of an earlier stall can be read by the next one with the same number | **run** | Repaired |
| K-13 | A stall is opened again without a line in the journal | **partly**. Only the owner can do it | Open |
| K-14 | A program with the right to logs holds everybody up while the serial line is slow | **read**. Only where a serial line exists | Open, in the notes |
| K-15 | Two drawing functions can turn for a very long time with a false height | **read**. The program that asks only stops itself | Open |
| K-16, CR-01 | Random numbers of the processor are believed without a try, and a clock takes their place in silence | **read** | Repaired: tried at the start and at each use. Without them the system says so, and does not go on the network |
| K-17 | Six smaller things around the start | **partly**. No fault that a test shows | Open |

## Checkweighman, desk, models

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| SB-01 | A new line inside a name adds permissions that nobody gave | **run**, `tests/allowed.py`: 11,374 questions against a second reading | Repaired |
| SB-02 | A yes to the names in a folder is a yes to what the files hold | **run**, a new conversation | Repaired |
| SB-03 | A stall asks for a file in a way that opens it outside of the stall | **read** | Repaired |
| SB-04 | A file name with spaces adds rights to the order that runs it | **read** | Repaired |
| SB-05, NW-02 | A yes for so many bytes is good a thousand times | **run**, a new conversation: more than was said is asked again | Repaired in the question: it says "each time", and a larger one asks anew. The sum has one limit for the whole work, 64 MiB. **Open:** counting the sum for each yes |
| SB-06 | The use of a partner's tool goes on when the journal is full | **partly**. It was asked and written down, but not stopped | Repaired. It is still a line in the journal and not a grant of the kernel |
| SB-07 | `/./` and `//` get around the guard for the root folder | **run** | Repaired |
| SB-08 | "All" to a question about the network gives all files | **run**, a new conversation | Repaired |
| SB-09 | Four ways to stop the checkweighman | **read** | Repaired |
| SB-10 | A stall has programs tried outside of its stall, with much memory and without an end | **partly**. What runs there has no rights to files, network, or windows. The time and the memory: right | 512 MiB, three minutes, and an end when nobody waits. The trial still runs outside |
| SB-11 | A script can be called like a library, and later scripts take it for that | **read** | Repaired |
| SB-12 | "Open a file" also gives the right to change it | **read**. It was meant that way, but the window did not say so | The window says it |
| SB-13 | A key typed without windows comes back in an error and stays in the log | **read** | Repaired |
| SB-14 | A program that may write all files can send the keys of models elsewhere | **read**. No stall can. On round 2 a program from the Shop could | Open. It matters before the Shop |
| SB-15 | A name that stands twice in JSON is read differently by others | **read** | Open |
| SB-16 | A text can pretend to be a second turn in the question to the critic | **read** | Repaired |
| SB-17 | Words of an answer are not counted when who asked has ended | **read** | Repaired |
| SB-18 | A name from outside can lead into the network at home | **run**, `tests/net_doors.py` | Repaired for work in stalls, and for names that mean "near" |
| SB-19 | Five smaller things | **partly**: 3 and 4 right, 1 only without windows, 2 low, 5 known | 3 and 4 repaired, the others open |

## Network

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| NW-01 | A point at the end of a name gets around every `deny`. A rule for `web` fits nothing. `allow NAME` fails under `deny *` | **run**, all three | Repaired, the example in the guide too |
| NW-03 | Whoever is let in at a closed door reaches the next program with the same place | **run**: "somebody who said I came to 7001" | Repaired |
| NW-04 | Answers about names are not compared with the question | **run** | Repaired. DNS without encryption stays what it is |
| NW-05 | Answers about addresses are believed from anybody, at any time | **run** for DHCP, **read** for ARP | DHCP repaired. ARP open: whoever sits in the same network can still pretend |
| NW-06 | TCP takes some fields from packets outside of its window, and has few places | **read** | Open |
| NW-07 | A device that lies about its numbers stops the driver for cards or USB | **read** | Repaired for the numbers named |
| NW-08 | Loading goes from https to http, and what was posted is posted elsewhere | **read** | Repaired. A header that says it is longer than the file: **run**, repaired. Cookies: open |
| NW-09 | Small liberties in reading HTTP and addresses | **read** | Open |
| CR-02 | Roots are taken without their own limits, and nothing is asked about certificates that were taken back | **read**, known | Open |
| CR-03, CR-04 | The clock is believed, and some forms of certificates that rules forbid are taken | **read**. Two samples from it were followed, not each line | Open |
| CR-05 | Secret steps that take different time, and eight small deviations in TLS | **not checked** line by line | Open |

## Disks, sticks, cards

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| ST-01 | A place on a disk near the largest number passes the check | **run**, `tests/odd_places.py`. No program in the image asks for one | Repaired |
| ST-02 | NVMe: memory that begins inside a page goes to a wrong place | **run**, the same test. The file system never asks that way | Repaired |
| ST-03 | USB sticks: a short or failed transfer counts as good | **read** | Repaired. The full way back after a broken transfer: open |
| ST-04 | After a small file grows, old bytes of others can be read behind its end | **run**, `tests/shelf_alone.py`: 3,192 bytes | Repaired |
| ST-05 | Renaming in a full folder damages the list of files | **run** | Repaired |
| ST-06 | A write in pieces ends where a folder stands by now | **run**, the same test | Repaired |
| ST-07 | A long name on a stick stops the part for sticks | **run**, `tests/bad_stick.py` | Repaired |
| ST-08 | A folder that contains itself stops it as well | **run** | Repaired |
| ST-09 | All images have the same partition number, and an empty kind of number is taken as right | **partly**. The kind: read. The same number: known | The kind is checked, and more than one own disk means `boot` refuses. **Open:** a number of its own for each stick |
| ST-10 | Disks with sectors of 4,096 bytes do not work | **read** | They are now left alone and named, instead of read wrongly. Not supported |
| ST-11, ST-12 | NVMe and AHCI: limits and waiting times of the device are ignored | **read** | Most repaired. AHCI: the order of steps in a new start, and taking over from the firmware, are open |
| ST-13 | A changed card is not noticed while everything is made safe | **read**. The emulator gives the reason twice, so its test passes before and after | Repaired. Only a real reader can show it |
| ST-14 | USB disks above 2 TiB: the list of partitions is written into the middle | **read** | Repaired: such a disk is not used |
| ST-15 | Growing goes on after a write that failed, and believes a damaged list | **read** | Repaired. The second list at the end of the disk is still not read |
| ST-16 | A stall gets around its room for files by renaming | **read** | Repaired |
| ST-17 | A damaged shelf stops the part for files, or is taken for another one | **read** | Repaired in part. A disk that fails once when it returns is not tried again: open |
| ST-18 | Files that were deleted come back on sticks, and moving some folders damages the stick | **run** | Repaired |
| ST-19 | The start partitions of other systems can be written to | **run** | They can only be read now. Room and time of `boot`: open |
| ST-20 to 22 | Devices are switched on while they are measured, and five more | **partly** | The first, the queue without room, and the buffer of others: repaired. The rest open |

## Models on this computer, and files of pictures and letters

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| LM-01, LM-02 | A damaged model file, or a false message, stops the lamp | **read** in part | Open. Models come with a checksum |
| LM-03 | A processor with AVX2 and without FMA stops it | **read** | Open. Hardly any such processor exists |
| BP-01 to 03 | Damaged pictures and packed pages stop the program that shows them, or take much memory | **run**, `tests/library/compare.py`: 849 small files | Repaired for PNG, JPEG and gzip. Whoever stops is only the program that reads them |
| BP-04 | Damaged letters stop Macaw or a program | **read**. The system only reads its own letters | Open |

## Window system and Shop

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| SH-01 | The list of the Shop has no signature | **read**. True: the only trust is the address on GitHub | Not in 0.9.4. A decision for Kirtus Justus, before round 2 goes out |
| SH-02 | Programs of the Shop run without a stall | **read**. True: the library `shop` on the branch `round-2` starts them with `begin` alone | The same |
| SH-03 | A version called `files` takes the place of a person's files | **read**. True: `is_plain` lets it through | To repair in round 2 |
| SH-04 | Four ways to lose a program or its older version | **not checked** each | To check in round 2 |
| SH-05 | A window over everything, and too many waiting | **partly**. No stall can do it. Programs of the system could | Repaired on main. Sizes of letters and screens: round 2 only |

## Making and publishing

| | What | Verdict | In 0.9.4 |
|---|---|---|---|
| CI-01 | A failed conversation does not stop the release | **read**. True | Repaired |
| CI-02 | Publishing does not wait for the tests | **read**. True, and in our own plan | Repaired |
| CI-03 | Rights and versions of what GitHub runs | **read** | Rights are narrow now. `actions/checkout` is still named by its version, not by its commit |

## Found here on the way

| | What | Found by | State |
|---|---|---|---|
| T1 | A yes to the folder `/` became a yes to everything, in the first draft of the repair of SB-02 | Claude, with `tests/allowed.py` | Never released |
| T2 | Drawing closed, and the computer was switched off, without a question about unsaved work | Claude, audit of main | Repaired: `tests/leaving.py`, 4 of its lines wrong on 0.9.3 |
| T3 | Downloads end at 130 MB, a disk with an older Tailorbird is changed, a card changed quickly gets what was meant for another | Claude, [issue 10](https://github.com/KirtusJ/Tailorbird-OS/issues/10) | Repaired |

## What an emulator cannot say

Whether x2APIC starts all cores, whether AMD forgets guesses, real NVMe and AHCI disks, sticks and card readers that answer late or falsely, disks with sectors of 4,096 bytes, USB disks above 2 TiB, the partitions of a real Windows next to it, and every network card. For these there are repairs from the handbooks, and no proof.
