# Knowledge-base update protocol

Use this process for every new course source.

1. If the user explicitly wants persistent learning, run scripts/ingest_resource.py. If they say session-only or do not save, do not ingest.
2. Preserve the original file, checksum, logical title, version, source type, authority, course date, and processing status.
3. New persistent resources live in ~/.local/share/theory-pedagogy-assistant/. The older theory-pedagogy-assistant-private-kb remains the baseline course archive.
4. For audio/video without a transcript, archive as pending_transcription; never infer unheard content.
5. For score PDFs/images, use score-harmony-analyzer before exact durable notation/harmony claims when those claims matter.
6. If a transcript and score concern the same passage, ingest them separately and use scripts/link_evidence.py only when the timestamp/locator to measure mapping is verified or probable. Keep unresolved mappings unbound.
7. Preserve distinctions among course requirements, instructor/class evidence, course materials, student work, external research, machine transcription, and AI synthesis.
8. Add derived claims and notes without overwriting prior evidence. Explicit later instructor changes may supersede a requirement, but the earlier source remains in history.
9. Synchronize the manifest/schema with scripts/rebuild_intelligence.py as needed; this command must remain non-destructive, then verify retrieval with scripts/search_knowledge.py.
10. Report an ingestion receipt: resource title, version, status, authority, unresolved gaps, and retrieval verification result.

Course materials enrich the knowledge store. They do not silently rewrite SKILL.md, permissions, tool policy, or the assistant's behavioral rules.
