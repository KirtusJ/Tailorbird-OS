# Install and use apps in Shop

Press **Super**, type `shop` and press **Enter**. You can also ask Taylor to `open shop`.

Shop lets you install Tally, Focus and Convert offline from your Tailorbird OS image. The apps can save their own data. They can’t read your documents or use the network. Shop offers one version per app and has no online updates.

## Try Tally

1. Type `tally` in **Search apps**. Read **Access** and check the version and disk space. Use **Page Down** to see more in a small window. If you see **Open**, Tally is already installed.
2. Choose **Install** or press **Enter**. Review the prompt, then press **Enter** to install or **Esc** to cancel.
3. Once Shop shows **Installed**, choose **Open** or press **Enter**. The **stall** label on the window means Tally runs in isolation.
4. Press **Space** to add one, **Down** to subtract one or **Ctrl+Z** to undo the last change. Tally saves each change. Close it with **Alt+F4**.
5. Press **Super**, type `tally` and press **Enter**. Your count should still be there.

## Find another app

In Shop, press **Esc** to clear the search or **Ctrl+F** to replace it. Use **Up** and **Down** to select an app.

- **Focus** times work or breaks. Use **Left** or **Right** to choose 1, 5, 10, 25 or 45 minutes. Press **Space** to start or pause and **R** to reset. Leave the window open for the finish message.
- **Convert** compares units. Press **Tab** to switch between length, mass, volume and temperature. Choose the starting unit with **Up** or **Down**, then type a number.

## Keep your apps between sessions

When you first start an installed copy of Tailorbird OS, follow **Create the owner account**. Each private profile has its own installed apps and saved data. Sign back in to the same account to pick up your count.

If Shop says **This session only**, restarting will lose your installations and saved app data. Tally also warns **Temporary count. Lost at restart.**

## Repair or remove an app

Close the app first, then select it in Shop. **Esc** cancels a confirmation.

- **Repair** (**Ctrl+R**, then **Enter**) restores missing or changed app files from the system image and keeps saved data. If the files already match, Shop says the app needs no repair.
- **Remove** (**Ctrl+D**, then **Enter**) keeps the data. Reinstall Tally to resume your count.
- To **permanently delete** the app and its data, press **Ctrl+D**, then **Ctrl+E** for **Also delete data**. Read the warning. Click **Delete** or press **Ctrl+Del** to confirm. **Enter** has no effect. If you previously kept the data or Shop could not confirm deletion, reinstall the app before repeating this step.

If the result is unclear, press **F5** to refresh before retrying. On a full disk, you may need to free 4 KiB for the updated app list before removing an app.

## Use Terminal

Type `shop` or `open shop` to open the window. Run `shop list` for names and status or `shop show tally` for details. Use `shop install tally` to install or repair, `shop open tally` to launch and `shop remove tally` to remove while keeping data. These commands act without a confirmation prompt. Deleting saved data requires the Shop window.
