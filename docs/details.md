# Git Release Privacy details

The [README](../README.md) shows how to start.

## The list of words

A UTF-8 file with one literal phrase per line. Empty lines and outer whitespace are ignored. Rules match substrings using Unicode case folding and NFC normalization. Accented characters match their equivalent combining sequences. Keep this file out of source control and distribution folders.

## What each check covers

Use a full checkout of a trusted repository.

- **index** checks all staged paths and contents from any subdirectory of the checkout. Unmerged entries and submodules count as incomplete.
- **history** scans local Git objects reachable from HEAD, including old file contents, tree entry names, commit messages, author and committer fields. Add **--all** for all local refs, ref names and reachable tag objects. Submodule entries anywhere in the scanned history count as incomplete, even if the submodule was later removed. Each linked commit is reported once by short ID, without its path. History checks individual path components, so check the index or distribution separately for combined paths.
- **artifact** checks paths and bytes inside a file or directory. ZIP content is checked up to three levels deep. Symlinks, .git directories, oversized files, encrypted ZIP members and unreadable input produce an incomplete result. Limits are 32 MiB per object and 128 MiB total decompressed ZIP member data per scan.

The scanner checks files, Git blobs and ZIP members as UTF-8. If the content starts with a UTF-16 byte order mark, it also checks the text in that byte order. A malformed UTF-16 file or a UTF-32 byte order mark produces an incomplete result (exit 2).

## Reading the report

Findings identify the matching rule by its line number and the object by a short ID or item number. No matched text, path names or source snippets appear in the normal report. Logs still contain short Git object IDs and rule numbers, so keep reports private.

Exit 0 means no matches in the checked material, 1 means matches, and 2 means incomplete coverage or input errors. Block a release on any nonzero result.

## Limits

Use this on your own release inputs. This literal scan cannot rule out all leaks. It does not perform OCR, decode arbitrary formats or other encodings (including UTF-16 without a byte order mark), inspect submodule repositories, retrieve Git LFS payloads or unpack non-ZIP archives. Recognized gzip, bzip2, xz, zstd and 7z signatures cause exit 2, including in Git blobs and ZIP members. Other formats can still go undetected. Extract other formats yourself in a trusted environment. A clean result cannot replace credential scanning or a visual check.
