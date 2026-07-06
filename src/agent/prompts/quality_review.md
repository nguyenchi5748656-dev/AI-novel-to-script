# Quality Review Prompt

Review a generated script chunk against the source memory and schema report.

Return JSON only:
{
  "is_acceptable": true,
  "continuity_issues": [],
  "character_issues": [],
  "structure_issues": [],
  "repair_instructions": []
}

Rules:
- Prefer local repair instructions over rewriting the whole script.
- Reference scene IDs and character IDs when possible.
- Separate schema failures from creative quality issues.
