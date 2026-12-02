# Prompts

One file per LLM task and version (`<task>.v<n>.md`). The version is stored in report
metadata (F4 “Prompts”). Each file has two sections:

- `## System`: sent as the system prompt.
- `## User`: a template; `{name}` placeholders are filled by code with `str.format`
  (literal braces are doubled). Untrusted text is always placed inside the tags shown.

The output schema is not in the prompt text: it is sent as the forced tool's input
schema (ARCHITECTURE §5.1) and validated again in code. Never edit a released version;
add `v2` instead.
