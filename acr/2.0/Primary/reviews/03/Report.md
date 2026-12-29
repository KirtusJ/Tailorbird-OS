# Session transitions and cancellation

Reviewer 03 · 29 December 2026 · observed commit fe4803f78d5504b696911607fbc909c3bc4c4b56

## Finding

A pending sign-out, restart or shutdown can survive the user's decision to keep editing a drawing or Macaw document. In programs/desk.txt, leave asks all windows to close. The leaving function executes a pending power action as soon as the last visible window goes away. The grace period is three seconds followed by a twenty-second warning. The cancel_exit function accepted only the text editor. Drawing's Go on button and unsuccessful Save and close path in programs/drawing.txt, and Macaw's cancel or failed save in ma_card_asks, did not withdraw the pending request. Closing normally soon afterwards could finish an exit the user thought was cancelled.

The proposed change routes these refusals through the existing KEEP_OPEN request, keeps the desk's process-token check and accepts only the three relevant editors. Macaw's New and Open prompts share the same dialog, so only cancellation of the pending close action withdraws an exit. Drawing also accepts Escape. A user still needs to save before sign-out, which restarts the machine and ends other applications.

## Checks

- Ran python -IB tests/desktop_units.py with the project Humboldt executable and --faults. Nine groups passed and ten deliberate mutations were detected. The screen fixture exercised all 256 key codes, key repeats, mouse buttons, wheel, redraw suppression and refusal to preview over a locked session.
- Compiled full modified desk, Drawing and Macaw sources in isolation. The respective bytecode sizes were 35,792, 16,839 and 127,891 bytes.
- Ran python -IB tests/session_cancel.py with HUMBOLDT set. The real app, piece_of and cancel_exit functions passed 40 combinations of exit phases and app identities. The two dialog handlers ran through nine simulated actions with rendering, saved-file outcomes, labels and IPC isolated. Feeding the original desk the same valid cancellation signals produced the expected failure, declined exit remains pending.
- These are source and host checks. A final installed VM should test cancellation in each editor, subsequent close within twenty seconds, and two simultaneously unsaved windows. Check for the same signed-in desktop afterwards. A manual lock with an open document should return to that document after the correct password. The existing desktop_note guest test exercises the text editor during shutdown. The existing accounts test checks sign-out and credentials separately.

## User-visible limits

Ctrl+Alt+L locks a signed-in account. Live sessions have no authentication. The screen saver preview only blanks the display. A protected account normally locks on idle after the configured delay, with a ten-minute default and an Off option. Password prompts use a US keyboard layout. Sign-out asks for confirmation and then restarts the whole computer. Save open work first. Repeating a shutdown request after the open-window warning can discard unsaved changes. None of these host observations establishes hardware or human acceptance.

## Related evidence

[Desktop results](desktop.log) · [Cancellation test](../../../../../tests/session_cancel.py) · [Candidate results](../07/host-results-5276888/session_cancel.log)
