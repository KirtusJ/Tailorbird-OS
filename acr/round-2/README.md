# Second review: the whole system, from the beginning

Opened on 25 December 2026, 07:45 UTC, before any code of this round. The [first one](../README.md) is closed as it stands and is not continued here. Its findings count as history, not as support.

| | |
|---|---|
| Subject | Tailorbird OS after `a967496` (0.9.2), and what this round makes of it. The state before is kept as the branch `baseline/0.9.2`. Each stage gets such a branch, so that a stage that fails can be given up |
| Asked by | Kirtus Justus, 25 December 2026: "Take a step back first, and start a fresh adversarial claim review, for a completely fresh scope, no tunnel vision" |
| Who | Claude 1, who also builds. **That makes it a self-check.** Findings of others are named as theirs |
| Profile | FULL for the whole. Expected at the end: PARTIAL in extent, because there is no real computer here |
| Method | [our summary](../rulebook.md) of Adversarial Claim Review 1.0 by Kirtus Justus |

## The question

Not "does it do what we wrote down?", as the first time, but: **a person puts the stick into a laptop on an ordinary day. What do they try, and where does it let them down?** The first review never asked that, and it shows. On its first evening with a person, the system said that there was no room on an 8 GB disk, called itself by the name of another one, cut a sentence off at the edge of its own window, and offered a list of models of which none could be fetched.

## Claims

Each says what would count against it. "Seen" means by a test that can fail, or by a person.

| | Claim | It is wrong if |
|---|---|---|
| P1 | Nothing is written to a disk that the person did not mean | any byte changes on another disk, or on a stick that was swapped, in any order of plugging in and out |
| P2 | What the system says about itself is true, and it says it by its own name | a text names Humboldt OS as this system, a number is not the measured one, a sentence promises what does not happen |
| P3 | Everything that looks as if it can be pressed does something, or says why not | a test that presses every place in every window finds one that changes nothing |
| P4 | It looks right on every screen from 800 × 600 to 3840 × 2160 | a text is cut, a button cannot be reached, a window does not fit, or letters are too small to read |
| P5 | A stick that is plugged in can be seen, opened, written, and taken out without loss | one of the four does not work with FAT32 or exFAT, or a file written before "you can take it out" is damaged |
| P6 | Work that takes long uses all cores and never holds up the hand | a drag, a zoom or a scroll stays behind the pointer by more than two pictures while something else calculates |
| P7 | A program can be installed, taken away, and set back to what was before; what arrives is what was named | a wrong sum is installed, half a program remains after a power cut, or taking back does not bring the old state |
| P8 | `git` works with real servers: clone, status, diff, commit, log, branch, pull, push | the real `git` finds the repository damaged, or sees other contents or another history |
| P9 | Surfbird opens pages that need JavaScript | on the list of pages chosen **before** the engine is finished, what a person came for is not there |
| P10 | Wi-Fi works on the computer that was named, an HP EliteBook 840 G7 | it does not connect to an ordinary WPA2 network there. **Nobody here has that computer.** Without a person who tries it, this stays UNRESOLVED, whatever is built |
| P11 | The system can be installed on a disk and starts from it without the stick | it does not start, or another disk was touched |
| P12 | It looks like the work of people who mean it | a person says no. A model is no judge of that |
| P13 | Somebody without any context understands every text at once: what it means and what happens if they press it | a reader who gets only the picture of the window says something else. The rules are in [brand/words.md](../../brand/words.md) (added on 25 December, after Kirtus Justus said that short texts here cannot be read without knowing what was meant) |
| P14 | The brand shows the bird where it lives, and what is said about bird and place is true | a plant, a landscape or a fact in it does not belong to the range of the common tailorbird |

## The strongest case for the other side

Written first, to be answered and not to be forgotten.

1. **"This is a toy that will never be a daily computer."** Mostly right today. A browser engine took the Ladybird project six years and many people to an alpha. One session will not make that. So P9 is about a list of pages and not about "the web", and the system has to say so where people read it.
2. **"Wi-Fi without a card is fiction."** The driver of OpenBSD for this card has 11,000 lines and years of trying behind it. A driver that nobody ran is a guess with good grammar. What can be judged here: the protocol, against `hostapd`, the program that real access points run. What cannot: the card.
3. **"You judge yourself."** Yes. Two other sessions found 16 faults in 0.9.2 after I had closed the first review, among them two that write to a wrong disk. The answer is not a better opinion of my own work but judges from outside: `git`, `hostapd`, Chromium and test262, `fsck`, and other readers.
4. **"More features make it worse."** A real danger. That is why data safety, truth and dead buttons come before anything new, and why each stage has a baseline.
5. **"One person with one wish: a list of twelve is tunnel vision with twelve tunnels."** What is not on the list and matters: sound, printing, sleep, several people, accessibility, languages, updates. They stay named in the README as missing.

## The order

1. Data safety: the reviews by others, a swapped stick, `boot`, room on a disk that grew
2. Truth: names, numbers, texts that are cut, buttons that do nothing, screens of every size
3. Sticks
4. Cores and speed
5. Brands: Mockingbird, Surfbird, Macaw
6. Installing: programs, `git`, the system itself
7. JavaScript
8. Wi-Fi
9. Everything again, on frozen bytes, and the findings

What was found stands in [findings.md](findings.md).
