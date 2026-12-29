# Use Canary, Humboldt and Emperor offline

Open **Terminal**. Type `canary` for command help. The built-in Guide has the same exercise under **Write a program**.

```text
canary demo
cat /system/tools/twice.txt
canary make /system/tools/twice.txt -o /notes/twice.canary
canary check /notes/twice.canary
canary show /notes/twice.canary
canary call /notes/twice.canary twice 21
run /system/tools/hello.txt =Tailorbird
emperor code /system/tools/hello.txt -o /notes/hello.eh02
emperor check /notes/hello.eh02
```

Expect a colour value of `8323199`, an accepted x86-64 module, a contract for `twice`, the result `42`, the greeting `Hello, Tailorbird!` and an `EH02 accepted` verdict. Each command runs independently. Choose a fresh output path or reuse an existing module with `check`, `show` and `call`. Files sent to a removable disk are outside account protection.

## Try your own function

In Mockingbird, save the following three lines as `/notes/total.txt`.

```text
fn total(a, b) -> u64
    sum = a + b
    return sum
```

In Terminal, enter the following commands. The last one should print `42`.

```text
canary make /notes/total.txt
canary make /notes/total.txt -o /notes/total.canary
canary call /notes/total.canary total 17 25
```

`canary page` displays the pinned Canary language reference. `canary page -o /notes/rows.txt` saves it for reading in Text. The reference describes the language as a whole. The desktop implements the following subset.

| Command | What happens |
|---|---|
| `make SOURCE` | Compile one source file to x86-64, construct the proof information, check the module and show its contract. Add `-o NEW` to save the checked CN02 bytes instead. |
| `check MODULE` | Verify format, checksum and the pinned Canary checker’s verdict. |
| `show MODULE` | Check and display function contracts, sizes and termination information. |
| `call MODULE NAME [N ...]` | Check the module, then interpret supported scalar instructions from the module itself. Use zero to three unsigned decimal inputs. |
| `demo` | Invoke the built-in native Canary colour compositor via the shared hall. |
| `emperor code SOURCE -o NEW` | Translate self-contained Humboldt text or HB03 to EH02, check it and save the exact bytes. For a program with libraries, use `make` first and provide its HB03 file. |
| `emperor check FILE` | Ask the embedded Emperor EH02 receiver about an existing translation. The receiver reads the bytes as input. The candidate does not run. |
| `run FILE` and `make FILE` | Run a Humboldt program or compile it to HB03. A program started from Terminal passes through the Emperor EH02 receiver. |

The guest limits compiler inputs to 4 MiB. The scalar interpreter accepts checked x86-64 modules up to 64 KiB with 1–64 functions, no doors, data, tables or links. The selected function must be a straight-line sequence of at most 256 bytes with u64 values, no extra preconditions, and a supported arithmetic encoding. Numbers wrap modulo 2^64. Memory arguments, branches, calls and unsupported instruction forms are refused. A module can pass `check` and still be outside this interpreter. No user-supplied CN02 bytes are mapped as executable code. General native calls use the pinned host CLI.

## Build a receipt

Use a fresh installed account and new filenames. In Mockingbird, save this Canary function as `/notes/order.txt`. Indent the last three lines with four spaces each.

```text
fn total(q, price, post) -> u64
    cost = q * price
    bill = cost + post
    return bill
```

Save this Humboldt program as `/notes/receipt.txt`.

```text
fn main(total) { put("Order total in cents: ", total) }
```

Three items at 425 cents plus 250 cents postage cost 1525 cents. In Terminal, use Canary for the calculation, translate the Humboldt program to Emperor EH02 for inspection, then run the Humboldt program on the saved result.

```text
canary make /notes/order.txt -o /notes/order.canary
canary show /notes/order.canary
canary call /notes/order.canary total 3 425 250 -o /notes/cents.txt
make /notes/receipt.txt
emperor code /notes/receipt.hb -o /notes/receipt.eh02
emperor check /notes/receipt.eh02 -o /notes/status.txt
run /notes/receipt.hb /notes/cents.txt --output /notes/sale.txt
cat /notes/status.txt
cat /notes/sale.txt
```

Look for `EH02 accepted` and `Order total in cents: 1525`. Sign out, restart and sign back into that account. Compare the original sale to an order for seven items. The second total should be 3225 cents.

```text
canary check /notes/order.canary
emperor check /notes/receipt.eh02
canary call /notes/order.canary total 7 425 250 -o /notes/second.txt
run /notes/receipt.hb /notes/second.txt --output /notes/later.txt
cat /notes/sale.txt
cat /notes/later.txt
```

**Use bare `make` only with trusted Humboldt source.** It can replace the neighboring compiled file. On this image, supplying already compiled HB03 bytes to `make` can execute the program regardless of its filename. Use `emperor code` to translate existing HB03 without starting it and `emperor check` to read the resulting EH02. The `run` command performs its own translation. This [installed test](https://github.com/KirtusJ/Tailorbird-OS/issues/14#issuecomment-8203256609) exercises a small example with unsigned arithmetic.

## Rebuild and compare

The project uses [Humboldt 32e42db](https://github.com/KirtusJ/Humboldt/tree/32e42db79d6a222f8ee434e8cf417022855d6b6c), including its [Emperor EH02 receiver](https://github.com/KirtusJ/Humboldt/blob/32e42db79d6a222f8ee434e8cf417022855d6b6c/docs/EH02.md), and [Canary 40454ed](https://github.com/KirtusJ/Canary/tree/40454ed08d8c0da3f647e7894f0ff05c27acad36/tools). The OS build creates the Linux Canary command with Humboldt. It uses Canary to build the kernel and shared hall. The bridge takes the portable rows, scout, check and show programs, instruction tables and language reference from that same command. Each tool runs with a fresh cell and no file or network powers. The pack digest ties these parts to this version. The checker addresses contracts, which do not establish the intended result of a program.

Run in the repository root on an x86-64 Linux host with the pinned sources and a bootstrapped Humboldt command.

```sh
sh tools/make.sh ../humboldt ../canary
python3 tools/canary_pack.py
./canary.made make tools/twice.txt -o /tmp/twice.canary
./canary.made check /tmp/twice.canary
./canary.made call /tmp/twice.canary twice 21
python3 tests/toolchain/host.py
python3 tests/toolchain/guest.py made.iso
python3 tests/toolchain/emperor.py made.iso
```

The pack comparison checks the committed [portable archive](../tools/canary.pack) against the host build. Regeneration with `python3 tools/canary_pack.py --write` is a maintainer operation. Review any changed source pin, [license](../tools/Canary-LICENSE), size and digest before changing [the bridge](../lib/canary_tools.txt).

The host test compares native and guest arithmetic with Python, checks the demo and tests refusals. The guest test needs QEMU, OVMF, Pillow, dosfstools and mtools. It runs offline on disposable images, exports the module and results to FAT, powers down and compares the bytes from the host. The host and guest use the same compiler and checker sources. Agreement checks integration. It is not an independent proof of compiler correctness or a physical laptop test.
