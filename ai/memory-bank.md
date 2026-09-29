## Project memory bank

- Keep project memory in the repository's declared memory-bank location, or
  `memory-bank/` at its root by default. Claude and Codex share these Markdown
  files. Keep each project's facts inside that project.
- When starting or resuming project work, read the existing core memory files.
  Follow links to specifications, tasks, ADRs and other details as needed.
  Respect repository instructions and verify stale claims against current code.
- If no memory bank exists, initialize it when the user asks to initialize memory
  bank. Do not create it in every repository just because global rules are loaded.
  Build it from inspected project facts and confirmed requirements; mark unknowns.
- Use the established core files, keeping each concise:
  - `projectbrief.md`: purpose, scope and requirements.
  - `productContext.md`: the problem solved and the role in the larger system.
  - `systemPatterns.md`: architecture, boundaries and integration patterns.
  - `techContext.md`: stack, setup, commands and technical constraints.
  - `activeContext.md`: current task, recent changes, blockers and next steps.
  - `progress.md`: completed work, remaining work, verification and known issues.
- After significant changes or direction changes, and before handing unfinished
  work to a new session, update the affected files when repository writes are
  authorized. On "update memory bank", review all core files and refresh those
  affected. Keep status factual: distinguish implemented, tested and proposed work.
- Link to canonical glossary entries, ADRs, specs, tasks and wayfinder maps instead
  of duplicating their contents. Memory-bank summaries must not replace them.
- Store durable facts and useful continuation context, not conversation transcripts,
  secrets, credentials or speculative conclusions. Keep transient logs out of it.
- For concurrent sessions, name each active task and update only its own status;
  preserve other sessions' entries. Merge existing notes before writing.
