# Packages (Claude 1 builds the installer; this is what a package looks like)

A folder `store/NAME/` with `package.json` and its files:

    { "index": 1, "name": "git", "title": "Git", "version": "0.1.0", "kind": "command",
      "about": "one line for the list", "rights": "files net", "memory": 256,
      "program": "git.txt", "icon": "git.icon",
      "files": [ { "path": "git.txt", "size": 1234, "sha256": "...", "from": "" } ] }

- `kind`: `command` (used in the terminal by its name, gets its words) or `app` (a window, in the list of programs).
- `rights`: words of `assets/apps.txt`. Ask for as little as possible: a person is shown them before installing.
- `program` is Humboldt text. It is compiled on the computer where it is installed, against the libraries in `/system/lib`. Libraries of its own lie beside it in the package, and are listed in `files`.
- `from`: an https address if a file does not lie in the package itself (for instance a WAD of 28 MB from its maker). `size` and `sha256` are compared before anything is installed.
- `icon`: 1000 × 1000 paths as in `assets/icons/*.icon`.
