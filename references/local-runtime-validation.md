# Installed local runtime validation

Installation revision: `2026-10-06.1`. Runtime provenance is in `../runtime.json`.

The default framework is an isolated clean checkout of the current merged Artifact Lab branch at `878dafad425256f601488bc0d467ad2241daa5d6`. The installed `scripts/artifact_lab.py` is the local adapter; shared notation, score reading and lecture mapping algorithms remain in that framework. An explicit `TUTOR_FRAMEWORK_ROOT` selects another runtime and doctor reports that override.

From the installed skill directory, run the smallest relevant local check:

    python3 -B tests/test_skill_contract.py -v
    python3 -B scripts/artifact_lab.py doctor
    python3 -B tests/test_artifact_lab_runtime.py ArtifactLabRuntimeTests.test_generate_and_read_exact_musicxml -v

The runtime test uses original synthetic teaching material in a temporary directory. It generates all three built-in contrasts, parses their persisted JSON/MusicXML, reads exact symbolic notes through the installed adapter, and checks inversion bass pitches and pedagogy provenance. It performs no engraving, OMR, AMT, external model calls or private-course ingestion.

Other named tests in that file cover missing runtime, partial failed lecture output, successful but unverified score conversion, and output overwrite refusal. Adapter mocks in those tests establish routing/review behavior only; they are not real OMR or audio acceptance.

Keep package-wide/full framework regression in the configured cloud CI. Reuse a successful CI run only when its tested tree matches the selected runtime. Mac checks use the direct local terminal when available; ORC `no effect was dispatched` is an execution-unavailable result, not a test result. Do not weaken or bypass terminal scheduler or cloud-build guards.

Optional engraving/PDF/SVG/MIDI/WAV and real lecture/OMR acceptance are separate from these symbolic/local adapter checks. Doctor availability is not proof that those paths processed a source successfully.
