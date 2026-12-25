# Git for Tailorbird OS

Keeps every version of the files in a folder, and lets several people work on them, for example on GitHub. It is a program for the terminal, and comes from the shop:

    shop install git
    git clone https://github.com/KirtusJ/Humboldt
    git help

Repositories have the same form as everywhere else. A folder can go to another computer on a USB stick, the well-known [git](https://git-scm.com) goes on with it there, and the other way round.

| | |
|---|---|
| Here | `init` `clone` `status` `add` `commit` `log` `show` `diff` `branch` `switch` `checkout` `restore` `reset` `merge` `fetch` `pull` `push` `remote` `tag` `rm` `mv` `config` `gc` `fsck` `reflog` `ls-remote` `ls-files` `rev-parse` |
| Servers | `https://` and `http://`. Fetching needs version 2 of git's protocol, which GitHub, GitLab, Codeberg and any git since 2018 speak |
| Not here | SSH, submodules, Git LFS, `rebase`, `cherry-pick`, `stash`, `blame`, hooks, `.gitattributes`, signatures, repositories with SHA-256 or with parts left out (partial clone, reftable, alternates, worktrees). It says so where it matters, and changes nothing then |

**What is different here**

- This system has no mark that a file is a program, and no links. The marks of files stay in the repository as others made them, new files get none, and a link is a small text file that says where it leads. `git status` does not call any of that a change.
- Nothing that is in no commit is lost without a word. Where a command would overwrite such work, nothing happens, and the files are named. `restore`, `reset --hard`, `checkout -f`, `rm -f` and `push --force` are there to throw something away, and do it. Files that git does not know are not overwritten by any of them.
- A power cut leaves a sound repository. At worst a command has done half of the files in the folder, and the same command given again does the rest; a merge that was cut off is ended with `git commit`.
- A password or access token is asked for, sent to that one server, and kept nowhere. An address with a password in it is refused, because it would lie in the repository.
- Objects are written as single files at first, and the system has places for 32,768 files in all. When there are about a thousand, `gc` runs by itself and makes them one. It never throws anything away.
- A file larger than about 200 MB does not fit into the memory this program gets.

## How it is made

Humboldt, in `src/`. Everything but `system.txt` knows nothing about the system: files, network, time and questions go through functions that begin with `p_` (see the beginning of `base.txt`). `sh make.sh HUMBOLDT` puts the texts together into `git.txt`, and `tools/shop.txt` enters it into the list of the shop. The checksum SHA-1 is in Canary ([`hall/git.txt`](../../hall/git.txt)); packing and unpacking use what Macaw brought into the hall.

## How it is tried

`python3 tests/git.py` runs the same program on Linux beside the real git. Two folders go through the same random commands, one with each, with the same clock. The name of a commit is a checksum of everything in it, so any difference shows. The same with a server between two people, with servers that break off, lie or want a password, with a power cut after every single write, and with planted mistakes. `tests/git_vm.py` does it inside the system. What was tried last, and what was found, is in the report of the round.
