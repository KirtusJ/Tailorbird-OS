# The words of the system

Asked for by Kirtus Justus on 25 December 2026: "generally prefer clarity over short text. If it's short but people can't read it without understanding exactly what you meant, it doesn't work. ... What seems simple to us now, might not make any sense to someone without context."

**The test for every text a person sees:** somebody who has never heard of this system, and does not work with computers, reads it once, alone, and can say what it means and what happens if they press it. If they cannot, it is wrong, however short, correct or pretty it is.

## Rules

1. **Say it completely.** *What* could not be saved, *why*, and *what now*. "It could not be saved" is not enough.
2. **A button is named by what it does:** a verb, and the thing if it is not plain from what stands around it. "Delete file", not "All right". The way out is always "Cancel".
3. **Use the words people know from other systems.** An unusual word for a usual thing costs everybody a moment, every time.
4. **No word from the workshop in a window:** no kernel, stall, token, port, process, protocol, unless the page is for people who look for exactly that. Then it is explained in the same place.
5. **When something goes wrong,** in this order: what happened, why, what to do. It is never the fault of the person, never only a code, and never a joke.
6. **Before something that cannot be undone,** say exactly what will be gone, and that it cannot be brought back. The button repeats the verb.
7. **Say who.** "The other side", "it" and "they" are read as riddles. Name the program, the file or the address, or say "you".
8. **One word for one thing,** everywhere. The list is below.
9. **Numbers with units, times with "ago" or a date.**
10. **Sentence case.** No full stop on buttons and headings, one after whole sentences.
11. **Taylor may be cheerful,** but what she says must pass the test as well. Where a safety decision is made, nobody is cheerful.
12. **Nothing is cut off.** The window gets larger, the text runs over more lines, or it is said better. Three dots at the end are for names of files only.

## One word for one thing

| We used to write | In windows, messages and the guide |
|---|---|
| the desk | the desktop |
| switch off, start again | Shut down, Restart |
| stall | test area (a closed one, that cannot reach your files or the internet) |
| the checkweighman | Safety check. In the guide, where there is room, also who the checkweighman was |
| let in, put in | install (a program), save (a file) |
| kits | templates |
| model | AI model |
| Kits, no model | Without an AI model (templates only) |
| the gallery | AI models |
| get it, bring | Download |
| a key of your own | your API key (a password you get from the company that runs the model) |
| tokens at most | Longest answer, in tokens (a token is about 3/4 of a word) |
| the journal | Activity log |
| rounds | check-ups |
| the other side | the website, the server, or its name |
| the disk did not take it | the disk is full, or cannot be written to |
| remove (a file), remove (a program) | Delete, Uninstall |
| go back, take it back | Undo, or "Go back to the version before" |
| Again, Keep (in the browser) | Reload, Bookmark |
| Look, Time, This machine | Appearance, Date and time, About this computer |
| System (the program) | Task Manager |

Names stay names: Tailorbird, Taylor, Mockingbird (text editor), Surfbird (web browser), Macaw (pictures), Thin Ice. In the list of programs each has a line that says what it is.

## What this stands on

- [ISO 24495-1:2023, Plain language](https://www.iplfederation.org/the-iso-plain-language-standard-part1): readers get what they need, find it, understand it, and can use it. The reader is the measure, not the writer
- [Microsoft, writing style for Windows apps](https://learn.microsoft.com/windows/apps/design/style/writing-style) and its [checklist for desktop programs](https://learn.microsoft.com/windows/win32/uxguide/top-violations): a label should say what a button does without anything else having to be read
- [Nielsen Norman Group, error messages](https://www.nngroup.com/articles/error-message-guidelines/) and their [scale for judging them](https://www.nngroup.com/articles/error-messages-scoring-rubric/): plain words, the exact problem, a way out, no blame

## How it is checked

1. `tests/windows.py` opens every window on several screens and finds text that is cut, text over text, and buttons that do nothing.
2. A reader who knows nothing about this system gets only pictures of the windows, and says for each text what it means and what they think happens. What they get wrong is a finding. (A model in that role is a weak judge, and people are the strong one. So far no person did it but Kirtus Justus.)
