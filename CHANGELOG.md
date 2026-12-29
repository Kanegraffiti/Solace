# Changelog

## 0.1.2

- Added offline Python recipes for cleaning CSVs, inspecting workbooks, previewing
  file renames, writing unit tests, ordering tasks, and checking the interpreter.
- Added small Python coding previews: generate a starter, suggest a body for a
  supported empty function, or check a script for syntax and mutable defaults.
  These commands do not edit or execute the user's script and do not use a model.
- Added local journal search and recaps in `/assist`. Excel questions honor the
  assistant's local model policy.
- Added a confirmation step before launching the optional Parslet website
  handover check. Parslet and Termux Toolkit are separate installations.

Try `solace -c "/assist python clean a CSV"` after updating an existing
installation with `solace update`.
