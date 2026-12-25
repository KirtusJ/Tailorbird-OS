# The brand of Macaw

![Rodrick](mascot.png)

**Macaw** is the picture editor of Tailorbird OS, and has [a repository of its own](https://github.com/KirtusJ/Macaw). **Rodrick** is its bird: a scarlet macaw, *Ara macao*, and a bird of the [Emperor family's](https://github.com/KirtusJ/Emperor-Family/blob/main/brand/README.md) kind: raised enamel, a dark line, an edge of ice, light from above on the left. He looks to the right and is shown whole, without legs and without clothes.

This is his second picture. Macaw itself painted [the first one](https://github.com/KirtusJ/Macaw/tree/main/brand), with fewer and larger fields. This one was drawn with other tools, because Macaw is still early and Kirtus Justus asked for it. He is also the Rodrick of [Scarlett](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour), and has his sidelong look from there.

## How to know him

| | |
|---|---|
| The living bird | a bare pale face with fine lines of red feathers, an ivory upper bill over a dark lower one, a pale yellow eye, and three colours in one wing: red, yellow, blue |
| What nobody else in the family has | these three colours in this order. The same three feathers stand for the program |
| What gives him life | the feathers run around his head, and those of his nape stand off a little |
| What is not as in life | the yellow feathers of many scarlet macaws have green or blue ends. Here they are left out, so that the order of the colours can be read |

## Files

| Use | File | Size |
|---|---|---:|
| Transparent mascot | [`mascot.png`](mascot.png), [`mascot-1024.png`](mascot-1024.png) | 512, 1024 |
| Small mascot | [`icon.png`](icon.png) | 64 |
| In the window of the program | [`window.png`](window.png) | 200 |
| Wordmark on light and dark | [`light.png`](light.png), [`dark.png`](dark.png) | 1440 × 360 |
| Head of a page | [`banner.png`](banner.png) | 1600 × 720 |
| Window "about" | [`about.png`](about.png) | 480 × 300 |
| One colour, from 16 points on | [`mark.svg`](mark.svg) | any |
| Sources | [`rodrick.svg`](rodrick.svg), `light.svg`, `dark.svg`, `banner.svg`, `about.svg` | any |
| For the system | [`system/`](system): `mark.icon` and `mark-night.icon` for title bars, `mark24` to `mark160` and the name as sprites | |
| In the list of programs | [`macaw.icon`](../../assets/icons/macaw.icon) | any |

Every SVG is flat and can be used as it is. [`make/enamel.py`](../make/enamel.py) gives it the light. `python3 brand/make/make.py LibreBodoni-Regular.ttf macaw` draws everything anew, and `sha256sum --check --strict SHA256SUMS` compares.

## Colours

| Use | By day | On | By night | On |
|---|---|---|---|---|
| Letters of the name | `#102437` | `#f2f5f4` | `#f8f6ef` | `#142f45` |
| What stands out: a link, the chosen tool | `#b01a30` | `#faf7f0` | `#ff9384` | `#151d20` |
| Quiet words | `#1f58a8` | `#faf7f0` | `#86b9f5` | `#151d20` |
| Letters on a button | `#ffffff` | `#b01a30` | `#2a0a0c` | `#ff9384` |
| Text that is selected | `#1d2b2f` | `#fbe3a6` | `#fff2d2` | `#6b4a08` |

All pairs have a contrast of at least 6.4 (WCAG 2.2 asks for 4.5 at level AA). `python3 tests/brand_colours.py` measures them out of [`colours.txt`](colours.txt). `#faf7f0` and `#151d20` are the papers of the system. Around a picture that somebody works on, everything stays grey: colours beside it would change how it looks.

Only for pictures: red `#e13a37`, yellow `#f5b521`, blue `#2f7fe0`, ivory `#f8ecd0`. In a chart beside others he is red, `#d7263d`. Splendida's `#df3d30` is close to it, so where both stand together, take the blue for Macaw and write the name beside it.

## How it speaks

**In one sentence:** a picture editor in which everything is a line of text. Say in the same breath how far it is. Rodrick is the bird, Macaw is the program. Neither is Scarlett, who is a parrot of another kind and has a project of her own.

**Where the bird stops:** he stands where there is no picture yet, in the window "about" and at the head of a README. He is never where somebody decides about safety: throwing work away, sending a picture to a model, saving over a file.

## Letters and rights

The name is set in Libre Bodoni, the program in IBM Plex, both under the SIL Open Font License. Rodrick belongs to Kirtus Justus, like Scarlett. He was drawn for this folder from contours, after [his picture of him](https://github.com/KirtusJ/scarlett/tree/main/branding/library/colour/rodrick-colour). Nothing was taken from anybody else's picture.
