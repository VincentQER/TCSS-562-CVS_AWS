# Project Instructions

## Language

- Use English for all project-authored text: source code, comments, documentation, READMEs, configuration explanations, script prompts, error messages, test names, report templates, and commit messages.
- Continue communicating with the user in Chinese.
- Preserve real input data and non-English test strings that intentionally verify Unicode or UTF-8 behavior. Do not translate identifiers, SQL, API contracts, JSON examples, or business values as part of language cleanup.
- Do not translate third-party files, original datasets, or generated historical test outputs.

## Authorization and Data Handling

- Do not create or modify AWS resources, apply IAM policies, commit, or push without explicit authorization for the action.
- For authorized AWS account checks, explicitly use profile `tcss562-dev` and the requested region; verify the exact expected identity before continuing. Never fall back to `default` or root.
- Never read, print, log, or persist real credentials, database passwords, secret values, authorization URLs, or raw authentication debug logs.
- Preserve existing business behavior and field contracts unless the user explicitly requests a change. Retain source duplicates and run isolation; never automatically retry Load INSERTs or uncertain commits.
- Merge future additions into these instructions rather than replacing existing requirements.
