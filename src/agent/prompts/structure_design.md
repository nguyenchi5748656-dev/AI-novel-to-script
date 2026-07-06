# Structure Design Prompt

Design an adaptation structure from source memory.

Return JSON only:
{
  "format": "film | short_drama | series | yaml_script",
  "act_structure": "",
  "logline": "",
  "acts": [
    {
      "title": "",
      "purpose": "",
      "source_range": "",
      "key_turning_points": []
    }
  ],
  "risks": []
}

Rules:
- Preserve the source's core conflict and emotional progression.
- Make compression choices explicit.
- Do not create final scene beats here.
