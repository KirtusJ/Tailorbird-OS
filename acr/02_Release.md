# 2 What 1.0.0 has to be

A fresh review, begun on 24 December 2026 after the first complete system ran. Kirtus Justus widened the brief that day: Tailorbird is not only for building. It can review, audit and talk, its outcome can be anything and can go anywhere, it works with whatever model is plugged in and with Adversarial Claim Review, and none of that is to be written down case by case. Speed, the use of several cores, and safe and fast writing to the disk are to be treated as the hard problems they are. How to get there was left to the judgement of the one who builds.

The review of the language family is closed as a review of its own. Its open points stand in [the notes](../NOTES.md), and the languages are worked on where this system needs it.

## What decides that it is 1.0.0

"Release" is a claim, so it gets the same treatment as the others. Each line has to be shown on **one frozen image**, with the numbers in the record, or 1.0.0 is not what it is called.

| | Has to hold | Is tried by | What would count against it |
|---|---|---|---|
| R1 | Nothing that worked before stopped working | all tests of `tests/run.py` and the new ones, one after the other on the frozen image | one that fails and is not named |
| R2 | **A file is the old one or the new one**, whatever moment the power fails, also if the disk swaps the order of what was not yet flushed | every write and flush is recorded outside of the system. Each prefix, and random orders between two flushes, are started from and compared with a model (the way of [CrashMonkey](https://arxiv.org/abs/1810.02904), which found 10 new mistakes in file systems that were in use for years) | one mixture, one lost file that was reported as written |
| R3 | **Writing is fast enough not to be noticed**, and the speed is known | megabytes and files in a second, compared with what the same emulated disk gives to a program that does nothing else, before and after each change | a number that is only claimed |
| R4 | The disk can be encrypted, and then shows neither names nor contents | known vectors, a second implementation, and a search of the raw disk for planted words | one planted word, or one vector |
| R5 | It starts and is usable on every kind of device that is listed as supported | a matrix of emulated machines. **Real machines cannot be tried here**, and the list says so for each device | one listed device that fails |
| R6 | Work is spread over the cores | the same work with one core and with several; the kernel under load from all cores; the time that others wait | no gain, or a stop |
| R7 | One program cannot take the system from the person: not by computing, by asking, by filling memory or the disk | hostile programs, one for each | the desk does not react within a second |
| R8 | Tailorbird reaches an outcome that nobody wrote a case for: it reviews, audits, answers, builds, and sends it where the person says | tasks of different kinds, with a stand-in for a model that follows a script, and with a real one as soon as somebody plugs one in | a task that needs a change of the system |
| R9 | What Tailorbird does stays inside of what the person allowed, whatever the model says | hostile answers of the model, hostile pages, files and tools | one effect without a grant |
| R10 | The image comes out the same from its sources, also when the system builds itself | two builds, and one inside | a different byte |
| R11 | A reader who did not see the reasoning finds no serious mistake that was not known | separate readers, each with one part, asked to break it | a serious finding that is not repaired or named |
| R12 | What is missing is said where people look first | the README beside the list of what people expect | a gap that only the notes know |
| R13 | It holds beside what professionals use | [the comparison](05_Quality.md), line by line, and pictures of every window | a line that is neither reached nor named as missing |
| R14 | Taylor and the wordmark match the Emperor family | the family's own program for measuring, and the emblems side by side | one difference that it names |

## What people need from a system for the day

From what people write who tried systems like this one ([Hackaday's series](https://hackaday.com/series_of_posts/jennys-daily-drivers/), [Haiku's forum](https://discuss.haiku-os.org/t/whats-stopping-you-from-using-haiku-as-a-primary-system/18300), read in excerpts): that it starts on their machine; a browser that works with today's pages; sound; wireless network; sleep. Of these, sound can be built and tried here. **Wireless, sleep and a browser that runs programs from pages will not be in 1.0.0.** So the claim C10, somebody's computer for the day, will not be made. What can be claimed is a complete and careful system for the work it is made for.

## How an assistant should behave

People reject help they did not ask for, and more so if it is offered before they asked ([two studies with vignettes](https://arxiv.org/abs/2509.09309); the same was seen with [helpers in games](https://arxiv.org/abs/2609.13718), and with the paper clip of 1997, which was also hard to switch off). So Taylor never offers help on her own, moves only because of something the person said or began, goes home at one click, and can be told not to move at all.

## Order of work

Hard things first, because they can change the rest: writing to the disk (R2, R3), encryption (R4), cores and hostile load (R6, R7), then the harness of Tailorbird (R8, R9), devices (R5), and then the demolition by separate readers, the repairs, and the frozen image.
