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

## Profile images

`.github/workflows/profile-images.yml` draws the dashboard and a snake that eats the contribution graph. It is scheduled every half hour, and runs on every push to `main`, and by hand from the Actions tab ("Run workflow").

- The images are pushed to the `output` branch, never to `main`. That branch only holds the generated files and is overwritten on every run, so never commit to it by hand.
- `README.md` loads the dark or light version of each image from that branch, depending on the visitor's light or dark theme.
- Snake colors are set in the `outputs` lines of the workflow: `color_snake` and five `color_dots` (no contributions first, then low to high). The theme is the red of the code card, with a white snake in dark mode and a black one in light mode.
- After drawing, `contribution-snake/decorate_snake.py` adds month labels (placed like GitHub's graph, on the first week that starts in each month) and Mon/Wed/Fri labels. Run its tests with `python -m unittest` from the `contribution-snake` folder.
- Dashboard: `profile-dashboard/fetch_profile.py` gets all contribution days and the latest public events from GitHub, and `dashboard.py` fills them into the layout `dashboard.svg`. Change texts and sizes in `dashboard.svg`, and colors in `THEMES` in `dashboard.py`. Run the tests with `python -m unittest` from the `profile-dashboard` folder.
- GitHub may start scheduled runs late or skip some, so new contributions can take a while to show. Click "Run workflow" to update at once.
- If a step fails, nothing is published and the previous images stay on the profile.
- The actions are pinned to exact commits for safety: `actions/checkout` v7.0.1 (`3d3c42e`), `Platane/snk/svg-only` v3.5.0 (`d8f6715`) and `crazy-max/ghaction-github-pages` v5.1.0 (`80cf0dd`). To update, look up the new tag's commit and replace the full SHA in the workflow.
- The `output` branch only exists after the first run. If an image is missing after a merge, open the Actions tab and click "Run workflow". If the run fails to push and the repository belongs to an organization, check that the organization allows workflows to write.
- GitHub pauses scheduled workflows in public repos after 60 days without activity. Pushes to `main` count as activity. If it was paused anyway, open the Actions tab and click "Enable workflow".
