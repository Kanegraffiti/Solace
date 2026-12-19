# Generate the Solace handbook

This branch publishes the static files in `/docs` through GitHub Pages. The Markdown in the Solace default branch is canonical. To refresh this branch, use a separate checkout of Solace main, run `python -m pip install "markdown-it-py[linkify]==4.4.0"` in a virtual environment, then run `python build.py /path/to/solace-main`, `cp docs.css docs/style.css` and `cp mark.svg docs/`. Review the output before committing.
