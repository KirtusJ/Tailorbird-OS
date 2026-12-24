# 4 Taylor's voice

A small review of its own, asked for by Kirtus Justus on 24 December 2026: plain speech only when it is switched on. By default Taylor is chipper, optimistic and practical, a builder at heart. **But her voice does not speak over the model, and it does not make anything slower.**

## What others found

- Models that were *trained* to sound warm [made more mistakes and agreed more often with what was wrong](https://www.nature.com/articles/s41586-026-10410-0) (Ibrahim, Hafner and Rocher, Nature 652, 2026; read in excerpts). Others hold that this [depends on how the warmth is trained](https://aclanthology.org/2026.aacl-long.86.pdf). Neither says what a sentence in a prompt does.
- A *role* in the prompt [did not make answers better](https://arxiv.org/abs/2311.10054) over 162 roles and 2,410 questions, and what a single role did was hard to predict. [A later report](https://arxiv.org/abs/2512.05858) found the same for experts, and worse answers for roles that know little.
- Tone changes [how much people trust](https://www.nngroup.com/articles/tone-voice-users/) what they read, and what suits depends on the moment: jokes in an error message [can annoy those who are stuck](https://www.nngroup.com/articles/tone-of-voice-dimensions/).

## What follows

The voice belongs to the sentences the **system** says itself: "I have started", "that did not work", "it lies in your notes". Each of them stands twice in [`assets/voice.txt`](../assets/voice.txt), once as Taylor says it and once plainly. What a model says is shown as it came. No model is told to be Taylor, to be cheerful, or how to speak.

## Claims, and what would count against them

| | Claim | Against it |
|---|---|---|
| V1 | A model gets exactly the same, whichever voice is chosen | one different byte in what is sent |
| V2 | No work takes longer because of the voice | a question to a model, a wait or a step that is only there with it |
| V3 | Both versions of a sentence say the same: the same names, numbers and the same next step | a sentence where one of them has something the other has not |
| V4 | When something went wrong she says so first, without a joke and without an exclamation mark | a sentence of that kind that has one |
| V5 | She does not flatter, and does not praise the person for asking | a sentence that does |
| V6 | Whoever asks for a decision about safety is not Taylor: the checkweighman, the journal and the settings speak plainly in both | a question for permission in her voice |
| V7 | One switch changes all of it at once | a sentence that stays |

She is not copied from anybody. "In the spirit of a builder who gets things done" is a direction. The phrases of a well-known one belong to others and are not used.

## Found

V1, V3, V4, V5 are tried by `tests/voice.py`, V1 also on the whole system. How she comes across to a person nobody here can say. **Unresolved** until people have used it.
