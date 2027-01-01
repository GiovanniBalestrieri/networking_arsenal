# Contributing

![Branching model: features merge into develop, releases go to main](assets/branching.svg)

## Branches

| Branch | Purpose | Starts from | Merges into |
|---|---|---|---|
| `main` | Stable releases, each with a version tag | | |
| `develop` | Rolling development | `main` | |
| `feature/<name>` | One change | `develop` | `develop` |
| `release/<version>` | Pre-releases and final fixes | `develop` | `main` and `develop` |
| `hotfix/<version>` | Urgent fix to a stable release | `main` | `main` and `develop` |

Use merge commits. Keep `feature/*`, `release/*` and `hotfix/*` branches after
the merge; do not squash or delete them.

## Make a change

```bash
git switch develop && git pull
git switch -c feature/my-change
# edit, then:
make lint test
git commit -am "Describe the change"
git push -u origin feature/my-change
gh pr create --base develop
```

Add a test for new behaviour and update the README when usage changes. Keep real
addresses, names and passwords out of commits. [AGENTS.md](AGENTS.md) lists the
code rules, for people and coding agents.

## License of contributions

By contributing, you agree to license your work under the GNU GPL version 3 or
later, with the attribution term in [NOTICE](NOTICE). You keep your copyright.
Start each new script with the SPDX and copyright lines used in the others.

## Add a lecture

Put it in `courses/level-N/` or `security/level-N/` and link it from the level's
README. Follow the structure of the existing levels: diagram, lecture, commands,
exercises with answers, checklist. Draw diagrams as SVG files in `assets/`.

## Publish a release

Versions follow [Semantic Versioning](https://semver.org). GitHub Actions
publishes each tag after the checks pass. A tag with a hyphen becomes a
pre-release.

1. Create the release branch and tag a pre-release:

   ```bash
   git switch -c release/1.2.0 develop
   git tag -a v1.2.0-rc.1 -m "v1.2.0-rc.1"
   git push -u origin release/1.2.0 v1.2.0-rc.1
   ```

2. Test it. Commit fixes on the release branch and tag `-rc.2` if needed.
3. Merge into `main` through a pull request, then tag the stable version:

   ```bash
   gh pr create --base main --head release/1.2.0
   # after the merge:
   git switch main && git pull
   git tag -a v1.2.0 -m "v1.2.0"
   git push origin v1.2.0
   ```

4. Merge the release branch back into `develop`.
