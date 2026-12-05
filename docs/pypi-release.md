# PyPI first release checklist

- Confirm the distribution name `kanegraffiti-solace`; the command stays `solace`.
  The PyPI project `solace` is unrelated.
- Confirm distribution rights and choose a repository license before the public release.
  Packaging does not grant an open source license.
- Run the Package preview workflow and check the published artifact candidates.
  Check physical Termux separately. The preview workflow cannot publish.
- Set up a release workflow gated by a GitHub environment and connect it to a
  [pending PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
  This keeps long-lived publishing tokens out of chat and the repo.
- After the package is published, verify `pipx install kanegraffiti-solace`
  and `solace --version` in a fresh environment. Check the public project metadata.
