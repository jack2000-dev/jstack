### Worktree cleanup

This deletes local state with no code review to catch a slip, so the gates below are the review.

1. **List what exists.** Record `df -h /`, then `git worktree list --porcelain`. Take paths only from that output, never typed by hand.
2. **Classify each one.** For every worktree, collect:
   - uncommitted work: `git -C <path> status --porcelain`
   - commits that exist nowhere else: `git -C <path> log --oneline HEAD --not --remotes`
   - merged or not: `gh pr list --head <branch> --state all --json number,state`
   - in use: an agent, editor, or server running in it, or a session from the last few days
   - size: `du -sh <path>`
3. **Decide.** Merged, clean, pushed, and not in use: remove. Uncommitted edits, unpushed commits, or in use: show them and ask. Untracked scratch files may go, but name them.
4. **Remove** with `git worktree remove <path>`. Use `--force` only for one the user approved. Finish with `git worktree prune`. Branches survive.
5. **Other space,** if more is needed: package caches and build output the user has not asked to keep.

**Reply:** space before and after, what was removed, and one line for each one kept.
