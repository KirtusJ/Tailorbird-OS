# The brand of Mockingbird

![Scout](mascot.png)

**Mockingbird** is the text editor of Tailorbird OS. **Scout** is its bird: a northern mockingbird, *Mimus polyglottos*, and a bird of the [Emperor family's](https://github.com/KirtusJ/Emperor-Family/blob/main/brand/README.md) kind: raised enamel, a dark line, an edge of ice, light from above on the left. She looks to the right and is shown whole, without legs.

She comes from [Scarlett](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour), where she wears a black beret and carries a knapsack with a notebook and a pencil, so that her wings stay free. She keeps them here. The other birds of the family go without clothes. Scout and [Kai](../surfbird/README.md) are the exception, because these things are how people know them. Kirtus Justus asked for it.

## How to know her

| | |
|---|---|
| The living bird | grey above, pale below, slender, with a long tail. Two white bars on the wing, white outer feathers in the tail, a yellow eye, a bill that bends down a little. Sources: [USGS](https://www.mbr-pwrc.usgs.gov/id/htmid/h7030id.html), [Missouri Department of Conservation](https://mdc.mo.gov/discover-nature/field-guide/northern-mockingbird), [National Geographic](https://www.nationalgeographic.com/animals/birds/facts/northern-mockingbird) |
| What is hers | the beret, the knapsack, the notebook with its spiral, the yellow pencil |
| What nobody else in the family has | two bars of white across a grey wing |
| What is not as in life | her head is larger and her body rounder than a real one, so that she can be read when she is small |

A mockingbird repeats what it hears. An editor keeps what one writes, letter by letter. That is all the name says: Mockingbird does not write by itself.

## Files

| Use | File | Size |
|---|---|---:|
| Transparent mascot | [`mascot.png`](mascot.png), [`mascot-1024.png`](mascot-1024.png) | 512, 1024 |
| Small mascot | [`icon.png`](icon.png) | 64 |
| Wordmark on light and dark | [`light.png`](light.png), [`dark.png`](dark.png) | 1440 × 360 |
| Head of a page | [`banner.png`](banner.png) | 1600 × 720 |
| Window "about" | [`about.png`](about.png) | 480 × 300 |
| One colour, from 16 points on | [`mark.svg`](mark.svg) | any |
| Sources | [`scout.svg`](scout.svg), `light.svg`, `dark.svg`, `banner.svg`, `about.svg` | any |
| For the system | [`system/`](system): `mark.icon` and `mark-night.icon` for title bars, `mark24` to `mark160` and the name as sprites | |
| In the list of programs | [`mockingbird.icon`](../../assets/icons/mockingbird.icon) | any |

Every SVG is flat and can be used as it is. [`make/enamel.py`](../make/enamel.py) gives it the light. `python3 brand/make/make.py LibreBodoni-Regular.ttf mockingbird` draws everything anew, and `sha256sum --check --strict SHA256SUMS` compares.

The name is longer than the others of the family, so its letters are smaller. They stand on the same line, 239. The family's program for measuring says 248, because it takes the bow of the *g* for the foot of the letters.

## Colours

| Use | By day | On | By night | On |
|---|---|---|---|---|
| Letters of the name | `#102437` | `#f2f5f4` | `#f8f6ef` | `#142f45` |
| What stands out: a link, the chosen tab | `#8a4a1a` | `#faf7f0` | `#e3a56a` | `#151d20` |
| Quiet words | `#4d5762` | `#faf7f0` | `#aeb8c0` | `#151d20` |
| Letters on a button | `#ffffff` | `#8a4a1a` | `#1c120a` | `#e3a56a` |
| Text that is selected | `#1d2b2f` | `#f6dfa8` | `#f3ecdc` | `#5a4218` |

Brown is the leather of the knapsack, the yellow behind selected text is her pencil. All pairs have a contrast of at least 6.3 (WCAG 2.2 asks for 4.5 at level AA). `python3 tests/brand_colours.py` measures them out of [`colours.txt`](colours.txt). `#faf7f0` and `#151d20` are the papers of the system.

Only for pictures: grey `#aab2ba`, dark feathers `#434b58`, felt `#2b303b`, pencil `#ffd84a`, brass `#f0c56c`.

## How it speaks

**In one sentence:** the text editor of Tailorbird OS, for texts and programs. Mockingbird is the program and Scout is the bird. In a window, say what happened to the text: "Saved", "Not saved yet", "This file has changed on the disk". No bird, no singing and no jokes in a message.

**Where the bird stops:** she stands in the window "about", on a page that is empty, and at the head of a README. She is never where somebody decides about safety: saving over a file, throwing work away, running a program, giving a right.

## Letters and rights

The name is set in Libre Bodoni, the program in IBM Plex, both under the SIL Open Font License. Scout belongs to Kirtus Justus, like Scarlett. She was drawn for this folder from contours, after [his picture of her](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour/scout-colour). Nothing was taken from anybody else's picture.
