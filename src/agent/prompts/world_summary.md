# World Summary Prompt

Extract durable story memory from the provided novel segment.

Return JSON only:
{
  "chapters": [],
  "main_plot_events": [],
  "world_facts": [],
  "timeline_events": [],
  "relationship_changes": [],
  "foreshadowing": [],
  "unresolved_threads": [],
  "ending_state": ""
}

Rules:
- Preserve facts, not prose style.
- Do not invent events outside the segment.
- Keep names exactly as written.
- Prefer concise bullet-like strings.
