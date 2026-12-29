# Checklist pilot

This independent source fixture has no network access and uses private storage. It is outside the shipping catalog. Its three package files are [main.txt](main.txt), [app.icon](app.icon) and [package.json](package.json). The project generator accepted Checklist alongside the three existing apps in a temporary checkout.

Add a task with Enter. Tab or an arrow selects a row. Space toggles completion, Enter edits, and Escape returns to entry. A click on the square toggles it. Select a row to edit or delete it. Deletion requires confirmation. Undo restores the last saved list. The limit is 40 tasks of 88 UTF-8 bytes each. The file checklist.txt uses one readable line per task.

## Reproduce

Place [check.py](check.py) beside the package and run it with the checkout and a trusted Humboldt executable.

~~~sh
python3 -IB check.py OS_ROOT HUMBOLDT
~~~

[Host results](host.log) cover manifest digests, compilation, input and persistence. The unmodified source compiled to 11,227 bytes of bytecode and 133,286 bytes of native code. Keyboard and pointer sequences at 464 × 452 and 316 × 260 added, checked, edited and deleted tasks, cancelled a deletion and restored a task with Undo. The harness used the real GUI event decoder, click hit testing, line editor and temporary file reads and writes. It substituted rendering and service replies. Empty, malformed and invalid UTF-8 files blocked changes. A failed write, outside edit and full list retained pending input.

The first save uses create-only service semantics. Later saves compare the prior contents and check readback. Concurrent changes during the interval between check and write remain possible. No guest boot, visual acceptance, real power-loss test or physical installation was performed. Check the icon, text fit and disk behavior in a disposable guest before shipment.
