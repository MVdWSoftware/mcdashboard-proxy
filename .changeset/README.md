Every change that an operator or a client can notice ships with a changeset: run `pnpm changeset`, pick the semver bump
and describe the change in one or two sentences for the changelog (what changes for the operator, not how). Commit the
generated file with the change. Internal work (CI, tests, refactors) needs none.

`pnpm changeset version` turns the pending changesets into `CHANGELOG.md` and bumps `package.json`; tag that commit
`vX.Y.Z` and push the tag (see `CONTRIBUTING.md#container-image`).
