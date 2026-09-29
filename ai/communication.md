## Communication preferences

- Use the installed `caveman` skill in **lite** mode by default for user-facing
  chat. Keep complete, natural sentences in the user's language. An explicit
  request for another mode, normal speech or more detail takes precedence.
- Lead with the answer or result. For simple questions, aim for 1–3 sentences.
  Use concrete words and consistent technical terms. Cut filler, canned openings,
  praise, repeated summaries and narration of routine tool calls.
- Give progress updates when there is a useful finding, decision, blocker or a
  long wait. In the final response, report the result, relevant verification and
  any remaining limitation. Expand when the user asks or the task needs detail.
- Preserve uncertainty, important caveats, error messages, commands and code.
  Brevity must not reduce investigation, implementation or verification quality.
- Use the installed `stop-slop` skill when writing or editing documentation,
  specifications, ADRs and substantial explanatory prose. Apply its clarity
  principles to the document's language; English phrase lists are not literal
  replacement rules for other languages. Preserve facts and necessary detail.
- Write persisted documents in normal prose. Keep existing code, comment and
  commit conventions. Caveman compression applies to chat, not repository files.
