# Git Release Privacy

Check whether a name, handle, email address or project word from your own private list has got into a Git history, the staged files, a build folder or a ZIP. The report shows which line of your list matched and a short ID, never the text it found.

You need Python 3.10 or newer and Git.

```sh
git clone https://github.com/dexedrne/git-release-privacy.git
mkdir -p ~/.local/bin
cp git-release-privacy/git-release-privacy ~/.local/bin/
```

`~/.local/bin` has to be on your PATH.

Put your words into a text file outside the repository, one per line, and keep it private. Upper and lower case don't matter. Then run this in the checkout you want to publish:

```sh
git-release-privacy --terms ~/private-words.txt index           # staged files
git-release-privacy --terms ~/private-words.txt history         # everything HEAD can reach
git-release-privacy --terms ~/private-words.txt history --all   # all other branches and tags too
git-release-privacy --terms ~/private-words.txt artifact dist/  # a folder, a file or a ZIP
```

Exit 0 means no match, 1 means a match, 2 means something could not be checked, for example a shallow clone, a submodule or an encrypted ZIP. Publish only on 0.

It finds the words on your list and nothing else. It doesn't look for passwords, can't read text in pictures and opens no archives except ZIP. [docs/details.md](docs/details.md) lists what each check covers and where it stops.

For a quick look without a list, `scripts/check-no-secrets.sh` in [pocket-tools](https://github.com/dexedrne/pocket-tools) greps the files of one checkout for typical patterns such as keys, email addresses and home folders. It doesn't read the history.

Tests: `python3 -B -m unittest -v`. They use temporary repositories and made-up words.

MIT, see [LICENSE](LICENSE).
