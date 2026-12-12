# Setup

## Block commits and pushes to `main`

All changes go through a branch and a pull request. The hooks in `.githooks/` stop:

- `pre-commit`: any commit while `main` is checked out
- `pre-merge-commit`: any merge commit while `main` is checked out
- `pre-push`: any push to `main` on the remote

Git does not store the hooks setting in the repository, so run this once after every clone:

```powershell
git config core.hooksPath .githooks
```

Check that it is on:

```powershell
git config core.hooksPath
```

It should print `.githooks`.

Never bypass the hooks with `--no-verify`. If a merge on `main` is blocked, undo it with `git merge --abort`.

The hooks only work on branches that contain the `.githooks/` folder. A branch without it is not protected.

Local hooks can be changed or removed, so they are not enough on their own. Also turn on branch protection on GitHub (needs admin rights): Settings → Branches or Rules → Rulesets, add a rule for `main`, and enable "Require a pull request before merging" and "Block force pushes".

## Workflow

1. `git fetch origin`, then `git switch --no-track -c <branch-name> origin/main`
2. Commit on the branch
3. `git push -u origin <branch-name>`
4. Open a pull request on GitHub and merge it there
