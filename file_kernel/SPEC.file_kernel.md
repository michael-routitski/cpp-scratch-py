# File kernel specification

## Overview

`file_kernel` isolates POSIX filesystem operations used by compiler discovery and workspaces, startup input, mirror watching, persistence and export so other capabilities remain portable.

## Filesystem contract

`file_posix.py` supplies the current directory and PATH executable candidates with shell PATH precedence; resolves existing files/directories and output paths with `~` and relative-base handling; supplies file identity, inode, size and modification timestamps; and reads UTF-8 text or bounded bytes. It creates unique temporary run directories and writes the C++ source snapshot there. Expose overwrite writes for the two installation-local state files separately from no-overwrite export publication.

For publication, write a temporary file in the destination directory, close it and atomically link/publish it to the final name without overwriting existing data. Clean up temporary files on success or failure. Surface filesystem, decoding and path errors to the caller, which decides whether to show feedback or retain a previous state. Preserve user data when destinations are invalid or a name already exists.
