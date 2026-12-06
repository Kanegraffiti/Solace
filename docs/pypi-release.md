# Solace release checklist

1. Review the package preview for Linux, macOS and Windows. Test Android
   packaging separately. Confirm the intended package version and that the
   release artifacts contain the MIT license.
2. In your signed-in [PyPI publishing settings](https://pypi.org/manage/account/publishing/),
   add a pending GitHub Trusted Publisher with these values:

   | Field | Value |
   | --- | --- |
   | PyPI project name | `kanegraffiti-solace` |
   | Owner | `Kanegraffiti` |
   | Repository | `Solace` |
   | Workflow name | `publish-pypi.yml` |
   | Environment name | `pypi` |

   Configure the repository's `pypi` GitHub environment to allow only `main`.
   No long-lived PyPI token should be put in chat, GitHub, or the repository.
3. Run **Publish Solace to PyPI** from `main` with **Publish to the public
   Python Package Index** left off to confirm the build and artifact checks
   without uploading. Turn it on only for the intended public release. A
   pull request cannot publish a package.
4. Verify the project page and run `pipx install kanegraffiti-solace` and
   `solace --version` in a fresh environment once upload succeeds.

The [PyPI documentation](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
explains how a pending publisher creates the project on first upload.
