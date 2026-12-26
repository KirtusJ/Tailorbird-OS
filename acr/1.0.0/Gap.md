# From the baseline to a 1.0.0 that people can rely on

Written on 25 December 2026, at the end of the session that made 1.0.0. By Claude 1, about its own work.

## Final disposition

**1.0.0 is a baseline for testing, and not a release to rely on.** Both images are made from commit `397a5bb`, and both passed what we could try in emulated computers. The review is **closed as incomplete**: [its claims](README.md#claims) held in what was tried, and the most important ones cannot be decided without real computers and people from outside.

| Who | Can use it for |
|---|---|
| Somebody who wants to test, on a computer whose disks hold nothing they need | yes, that is what it is for |
| Somebody who wants to read or judge the code | yes |
| Daily work, private files, keys for models that cost money | **no** |

## What has to happen before "experimental" can go

In this order. The first seven are conditions. Without them the label stays.

| | Gap | Done when | Who can do it |
|---|---|---|---|
| G1 | **It never ran on a real computer** | it starts from a stick on at least three different ones, and what works and what does not is written down for each: disk, network, keyboard, mouse, screen | a person. One evening with one computer is worth more than anything else here |
| G2 | **Nothing is encrypted, and there is no password.** Whoever has the stick has the files and the keys for models | files and names cannot be read from the raw disk, checked with known answers and a search for planted words. The desk can be locked | Claude, then a reader who did not write it |
| G3 | **Nobody outside has tried to break this version.** Such a reader found about 90 faults in 0.9.3, one of them serious | somebody from outside has read the kernel, `gate/gate.s`, `programs/weigh.txt` and `programs/net.txt` of the version to be released, and nothing serious is left | a person or a team that Kirtus Justus chooses |
| G4 | **Macaw, the editor for pictures, can lose work** (V9). It can say that a picture is saved when it is not, and after a crash another picture can come back | [its repairs](https://github.com/KirtusJ/Macaw/pull/3) are read, tried with the window test and brought into the system | Claude |
| G5 | **The build trusts the kernel it is given** ([issue 7](https://github.com/KirtusJ/Tailorbird-OS/issues/7)): it neither compares the checksum nor asks the checker again. Whoever builds from the sources with `tools/make.sh` makes and checks the kernel in the same step | `build.txt` refuses a kernel that was changed or that may never end | Claude |
| G6 | **15 repairs have no test** that would notice if they were gone. [The list](README.md#what-this-review-found) | each has one that fails without the repair | Claude |
| G7 | **Power cuts were tried with the file system alone**, and V7 is open: after two of them a change can appear that was never confirmed | the whole system is cut off at many moments, and V7 is repaired or shown to be harmless | Claude |

These are not conditions, but people will miss them:

| | Gap | State |
|---|---|---|
| G8 | Wi-Fi, trackpads of new laptops, sound, sleep, the state of the battery | Wi-Fi is begun: joining a network works against others' software on simulated radios. The driver for the card in an HP EliteBook 840 G7 (Intel AX201) is not written. The others are not begun |
| G9 | A web browser that runs the programs in pages | begun: the parts for styles and for reading programs work alone. Nothing of it runs in the system |
| G10 | Installing programs: a Shop, git, Freedoom from the browser | the Shop installs and removes in tests. **Its list is not signed, and its programs do not run in a stall.** Both have to change first |
| G11 | Files, storage and USB sticks in one clear window | on `round-2`: copying, moving and a trash agree with an independent model. The page about storage is missing |
| G12 | Windows at other screen sizes, and plain words everywhere | on `round-2`, begun. The check for cut and overlapping text has only seen three windows |
| G13 | A real model over the network | never tried here: nobody lent a key. Only stand-ins |
| G14 | Two sticks cannot be told apart, disks with sectors of 4,096 bytes do not work, `boot` was not tried beside a real Windows | open |

## What only Kirtus Justus can decide

1. **A license.** Without one, nobody outside may legally use or change what is new here.
2. **Who signs for the Shop**, and where that key lies. Before the Shop goes out.
3. **Who reads from outside** (G3).
4. **The background.** 1.0.0 shows a mine, as a tribute to coal workers. The new one on `round-2` leaves it out, because of [a mine disaster in India](https://www.downtoearth.org.in/mining/chinakuri-mine-explosion-what-happened-and-could-the-tragedy-have-been-prevented) in December 2026. It can come back at any time.
5. **Who may change `main`.** Today every session can.

## Not looked at in this session

The open issues and pull requests of the languages and of the family: Canary 9, 10 and 12 to 16, Humboldt 2 and 3, Emperor 1 to 5 and 7, Splendida 1 to 4. Nobody should take silence there for an answer.

## The first steps of the next session

1. Compare the published files of `v1.0.0` with the checksum in [the table of versions](../../CHANGES.md).
2. Bring the repairs of 1.0.0 into `round-2`, before anything else is built there. Nine files meet: `NOTES.md`, `system.txt`, `lib/disk.txt`, `lib/http.txt`, and in `programs/` `desk`, `disk`, `drawing`, `fat` and `settings`. `PLUGGED` there and `PLUG` here have the same number 7 in `lib/disk.txt` and say different things: keep `PLUG`, whose answer 4 means USB.
3. G4 to G7, because no person is needed for them. Then G2.
4. Only then the new things: storage page, Shop, and the branches below.

| Branch | What it has | State |
|---|---|---|
| `round-2` | windows at every size, new Settings, Files, trash, Shop, background | builds. Its own tests passed for the parts. Not tried as a whole since |
| `round-2-git` | git, written new, as a package | its helper reports that cloning, committing and pushing work in the system. Not reviewed |
| `round-2-page` | styles and layout for the browser | styles compared with Chrome. Layout unfinished |
| `round-2-js` | JavaScript | reads large programs, does not run them yet |
| `round-2-wifi` | joining a network, WPA2 | tried against hostapd on simulated radios. No driver for a card |
| `round-2-words` | texts for people without context | most windows done. Not merged |
| `round-2-doom` | a game that can play Freedoom | a beginning. **Before it ships, somebody has to check where each part comes from and under which license** |

The rules that all helpers got lie on `round-2` in `acr/round-2/briefs/`. What each was to do stands in the table above. The helpers are gone with this session. Nobody has reviewed their last state.
