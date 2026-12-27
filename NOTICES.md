# Notices

**Lattice.** The workbench uses the [Lattice](https://github.com/KirtusJ/Lattice) workspace format, First Light example and mark by Kirtus Justus. See the [MIT notice](assets/LICENSE-Lattice). The Tailorbird application and its document engine are written in Humboldt.

The drivers, the file system, the network, TLS and most programs began in an earlier system, Humboldt OS, which is under the [MIT license](LICENSE-Humboldt-OS). These parts come from others.

**Letters.** IBM Plex Sans, Serif and Mono, unchanged. Copyright © 2017 IBM Corp. with Reserved Font Name "Plex". [SIL Open Font License 1.1](assets/fonts/OFL.txt).

**Authorities for the web.** `assets/roots` holds the names and keys from the certificates in Mozilla's list of authorities, as Ubuntu's package `ca-certificates` 20261130 has them. Mozilla's list is under the [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/). [`roots.py`](tests/library/roots.py) makes the file again from any set of certificates.

**Qwen3.5**, only in the release that brings a model (`tailorbird-qwen9b.iso`): the model [Qwen3.5 9B](https://huggingface.co/Qwen/Qwen3.5-9B) by the Qwen team, under the Apache License 2.0, in the smaller form Q4_K_M [made by Unsloth](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF). The numbers are not changed here. The text of the license lies beside the files of the release. The other models in the list are not part of any release; each is brought from its own place.

**AES without tables.** `lib/aes.txt` follows the circuit for the S-box by Joan Boyar and René Peralta, [A new combinational logic minimization technique with applications to cryptology](https://eprint.iacr.org/2009/191), and the arrangement of the bits, the rounds and the multiplication for GCM in [BearSSL](https://bearssl.org):

> Copyright (c) 2016 Thomas Pornin <pornin@bolet.org>
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**Taylor** is drawn after [her picture](https://github.com/KirtusJ/tailorbird/blob/main/tailorbird.svg) in Kirtus Justus' project Tailorbird. [`taylor.py`](assets/make/taylor.py) turns it into the 13 pictures of her movements.

**The place behind the windows** where a tailorbird lives is a drawing of this project: [what is true in it](brand/tailorbird/habitat.md). There is no such place.
