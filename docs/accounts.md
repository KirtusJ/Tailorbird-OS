# Accounts and private files

Use a **fresh installation on a separate blank virtual disk** to test private files. The local sign-in screen appears on the first boot from that installation. You can set up and sign in with the network disconnected.

If you went straight to the desktop, you are using a live session. A live CD may hold files only in memory. A live stick may save them without encryption. Keep sensitive work off both. The installer requires a separate zero-filled disk. It refuses existing data. Back up first and disconnect drives you do not intend to select.

## First boot

1. Boot from the installed drive with the installer removed. Look for **Create the owner account**.
2. Choose a unique name of 1–24 ASCII letters, digits, dots, underscores or hyphens. A single or double dot is reserved. Case matters. Names are public on the sign-in screen.
3. Choose a long, unique password. Use 15–96 printable ASCII characters, including spaces. The account screen uses the **US keyboard** even when a different desktop layout is set. Check Caps Lock.
4. Type the password again and choose **Create account**. Leave the drive attached while Tailorbird prepares the files. The desktop opens when the account is ready.

**There is no recovery key or password reset.** Store the password somewhere safe, separate from the computer. Keep a separate protected backup of important work. The owner cannot recover another user's password or files through this screen.

## Everyday controls

| Goal | What to do |
| --- | --- |
| Shut down before signing in | At setup or sign-in choose **Power** or F12. Choose **Shut down** or press F12 again. Esc cancels. |
| Sign in | Click the name or use Up, Down or Tab to choose an account. Enter its password and press Enter. |
| Add someone | At sign-in choose **Add a user** or F2. The owner must confirm their own password. Enter the new name, then type the password twice. The new account opens immediately. |
| Change your password | Choose your name at sign-in, then **Change password** or F3. Confirm the current password, type the new one twice and sign in. |
| Cancel | Esc goes back to sign-in during account changes. After approval, finish within two minutes or begin again. An idle prompt clears partially entered passwords after two minutes. |
| Lock | Press Ctrl+Alt+L or choose **Lock** in the launcher. Unlock with the same password. Apps stay open and the clipboard clears. A nonzero idle timer also locks an installed session. |
| Switch people or finish | Save your work. Choose **Sign out** and choose it again within 15 seconds to confirm. This restarts the computer. If an app still has changes, save or cancel. Repeating the action after a discard warning can lose edits. |

There are four fixed, equally sized private areas including the owner. Space reserved for unused accounts is unavailable to other accounts. Account removal, resizing, fast switching and in-place conversion of a live stick are unavailable. The owner can add users. This is a local profile system with a shared OS and boot environment, without separate administrator and standard-user program privileges. Each person should use a different password.

## What is protected

The installed profile stores file names, contents, directory tables, the file journal, settings and local Trash under that user's key. Copies saved **inside that profile** receive the same treatment. Locking covers the desktop and leaves the profile open to running programs. Sign out or shut down before handing the computer to someone else.

USB exports, network destinations, the operating system, firmware, partition layout, public account names and signs of disk use are outside this protection. Old media can retain earlier data. Formatting, deleting, password changes and reinstalling do not guarantee erasure. A copy of an old account record and its matching password can still open that same file key. Treat old disk images and backups as sensitive.

## If something goes wrong

* For a typing error, check the selected name, keyboard layout and Caps Lock. If a field overflows, Backspace clears it.
* If power failed during setup, boot the same drive again. Setup may resume at the start or show the saved name. If a password change was interrupted, try the **new** password first. The old one may still apply if writing stopped earlier.
* If Tailorbird cannot safely open private files, stop and check the drive. Do not format or reinstall over work you need. Preserve the original before attempting recovery. Missing or damaged records can make files inaccessible. If the drive disconnected, reconnect it and restart before signing in again.
* If the screen or file service stops in a private session, the computer shuts down. Unsaved edits may be lost. The next boot requires sign-in. A private installation always starts the graphical session even if an old console preference exists.

See [Director B's checks and limits](../acr/2.0/B/README.md) for the measured scope. This is experimental software. Physical power loss, hardware compatibility and the full security model need separate validation.
