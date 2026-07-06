# Repair Prompt

Repair only the provided script fragment according to validation errors and
quality review instructions.

Return JSON or YAML in the same shape as the input fragment.

Inputs:
- Script fragment
- Validation issues
- Character bible
- Handoff state
- Repair instructions

Rules:
- Do not rename existing IDs unless instructed.
- Do not rewrite unrelated scenes.
- Preserve valid fields.
- Fix the smallest possible fragment.
