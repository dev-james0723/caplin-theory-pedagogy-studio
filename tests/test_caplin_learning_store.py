import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"

def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

class LearningStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store"
        self.source_dir = Path(self.tmp.name) / "input"
        self.source_dir.mkdir()
        self.notes = self.source_dir / "lecture.md"
        self.notes.write_text("Professor: a cadence requires contextual closure.\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()
    def test_exact_duplicate_is_idempotent(self):
        learning = load_module("learning_store", "learning_store.py")
        first = learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        second = learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        self.assertEqual(first["resource_id"], second["resource_id"])
        records = list(learning.load_manifest(self.store))
        self.assertEqual(1, len(records))

    def test_changed_content_creates_new_version(self):
        learning = load_module("learning_store_v", "learning_store.py")
        first = learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        self.notes.write_text("Professor: cadence depends on formal context and syntax.\n", encoding="utf-8")
        second = learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        self.assertNotEqual(first["resource_id"], second["resource_id"])
        self.assertEqual(1, first["version"])
        self.assertEqual(2, second["version"])

    def test_audio_without_transcript_is_pending_and_not_searchable(self):
        learning = load_module("learning_store_audio", "learning_store.py")
        audio = self.source_dir / "class.m4a"
        audio.write_bytes(b"fake-audio")
        receipt = learning.ingest_resource(audio, "Class audio", "lecture-recording", "instructor", store_root=self.store)
        self.assertEqual("pending_transcription", receipt["status"])
        self.assertEqual([], list(learning.iter_learned_passages(self.store)))
    def test_learned_text_is_searchable_in_fresh_search_process(self):
        learning = load_module("learning_store_search", "learning_store.py")
        learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        search = load_module("search_knowledge", "search_knowledge.py")
        results = search.rank("contextual closure", learned_store=self.store)
        self.assertTrue(any("Lecture 1" in item.heading for item in results))

    def test_instructor_material_ranks_above_student_answer(self):
        learning = load_module("learning_store_authority", "learning_store.py")
        student = self.source_dir / "student.md"
        teacher = self.source_dir / "teacher.md"
        student.write_text("Cadence conflict keyword evidence. Student guess.\n", encoding="utf-8")
        teacher.write_text("Cadence conflict keyword evidence. Instructor correction.\n", encoding="utf-8")
        learning.ingest_resource(student, "A student answer", "assignment-answer", "student", store_root=self.store)
        learning.ingest_resource(teacher, "Z instructor feedback", "feedback", "instructor", store_root=self.store)
        search = load_module("search_knowledge_authority", "search_knowledge.py")
        results = search.rank("cadence conflict keyword evidence", learned_store=self.store)
        learned = [r for r in results if self.store in r.path.parents]
        self.assertTrue(learned[0].heading.startswith("Z instructor feedback"))

    def test_manifest_records_provenance(self):
        learning = load_module("learning_store_manifest", "learning_store.py")
        receipt = learning.ingest_resource(self.notes, "Lecture 1", "lecture", "instructor", store_root=self.store)
        manifest = self.store / "manifest.jsonl"
        row = json.loads(manifest.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(str(self.notes.resolve()), row["source_path"])
        self.assertEqual("instructor", row["authority"])
        self.assertEqual(receipt["sha256"], row["sha256"])
        self.assertEqual("ready", row["status"])

if __name__ == "__main__":
    unittest.main()
