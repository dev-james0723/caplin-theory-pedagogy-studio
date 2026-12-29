from __future__ import annotations

import sys
import os
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock


SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from score_harmony import (  # noqa: E402
    PipelineError,
    convert_musescore,
    run_audiveris,
    validate_mxl_safety,
    validate_xml_safety,
)


class InputSafetyTests(unittest.TestCase):
    def test_rejects_custom_xml_entity(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evil.musicxml"
            path.write_text('<!DOCTYPE x [<!ENTITY secret SYSTEM "file:///etc/passwd">]><x/>')
            with self.assertRaises(PipelineError):
                validate_xml_safety(path)

    def test_rejects_late_xml_entity(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "late.musicxml"
            path.write_bytes(b" " * (3 * 1024 * 1024) + b'<!ENTITY x SYSTEM "file:///etc/passwd">')
            with self.assertRaises(PipelineError):
                validate_xml_safety(path)

    def test_rejects_external_system_doctype(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "doctype.musicxml"
            path.write_text(
                '<!DOCTYPE score-partwise SYSTEM "file:///tmp/evil.dtd"><score-partwise/>',
                encoding="utf-8",
            )
            with self.assertRaises(PipelineError):
                validate_xml_safety(path)

    def test_rejects_utf16_xml_before_parser(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "utf16.musicxml"
            path.write_text('<!ENTITY x "boom"><score-partwise/>', encoding="utf-16")
            with self.assertRaises(PipelineError):
                validate_xml_safety(path)

    def test_rejects_bomless_utf16_entity_bypass(self) -> None:
        payload = '<?xml version="1.0"?><!DOCTYPE score-partwise [<!ENTITY x "Injected">]><score-partwise>&x;</score-partwise>'
        with tempfile.TemporaryDirectory() as temp:
            for encoding in ("utf-16-le", "utf-16-be"):
                path = Path(temp) / f"bomless-{encoding}.musicxml"
                path.write_bytes(payload.encode(encoding))
                with self.subTest(encoding=encoding):
                    with self.assertRaises(PipelineError):
                        validate_xml_safety(path)

    def test_rejects_mxl_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evil.mxl"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../outside.musicxml", "<score-partwise/>")
            with self.assertRaises(PipelineError):
                validate_mxl_safety(path)

    def test_rejects_encrypted_mxl_member(self) -> None:
        info = zipfile.ZipInfo("score.musicxml")
        info.flag_bits |= 0x1
        fake_archive = mock.MagicMock()
        fake_archive.__enter__.return_value = fake_archive
        fake_archive.infolist.return_value = [info]
        with mock.patch("score_harmony.zipfile.is_zipfile", return_value=True):
            with mock.patch("score_harmony.zipfile.ZipFile", return_value=fake_archive):
                with self.assertRaisesRegex(PipelineError, "encrypted"):
                    validate_mxl_safety(Path("encrypted.mxl"))

    def test_rejects_late_entity_in_large_mxl_member(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "late.mxl"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr(
                    "score.musicxml",
                    b" " * (17 * 1024 * 1024) + b'<!ENTITY x SYSTEM "file:///etc/passwd">',
                )
            with self.assertRaises(PipelineError):
                validate_mxl_safety(path)

    def test_audiveris_timeout_handles_byte_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            omr = Path(temp) / "omr"
            exc = subprocess.TimeoutExpired(
                cmd=["Audiveris"], timeout=10, output=b"partial out", stderr=b"partial err"
            )
            with mock.patch("score_harmony.subprocess.run", side_effect=exc):
                with self.assertRaisesRegex(PipelineError, "exceeded"):
                    run_audiveris(Path(temp) / "score.pdf", omr, Path("/bin/false"), 10, [])
            log = (omr / "audiveris.log").read_text(encoding="utf-8")
            self.assertIn("partial out", log)
            self.assertIn("partial err", log)

    def test_audiveris_mac_batch_uses_child_only_headless_jvm(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            omr = Path(temp) / "omr"
            exc = subprocess.TimeoutExpired(cmd=["Audiveris"], timeout=10)
            with mock.patch("score_harmony.platform.system", return_value="Darwin"), \
                    mock.patch.dict(os.environ, {"JAVA_TOOL_OPTIONS": "-Xmx512m"}), \
                    mock.patch("score_harmony.subprocess.run", side_effect=exc) as run:
                with self.assertRaisesRegex(PipelineError, "exceeded"):
                    run_audiveris(Path(temp) / "score.pdf", omr, Path("/bin/false"), 10, [])
                self.assertEqual("-Xmx512m -Djava.awt.headless=true", run.call_args.kwargs["env"]["JAVA_TOOL_OPTIONS"])
                self.assertEqual("-Xmx512m", os.environ["JAVA_TOOL_OPTIONS"])

    def test_musescore_timeout_handles_byte_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            conversion = Path(temp) / "conversion"
            exc = subprocess.TimeoutExpired(
                cmd=["MuseScore"], timeout=10, output=b"partial out", stderr=b"partial err"
            )
            with mock.patch("score_harmony.subprocess.run", side_effect=exc):
                with self.assertRaisesRegex(PipelineError, "exceeded"):
                    convert_musescore(
                        Path(temp) / "score.mscz", conversion, Path("/bin/false"), 10
                    )
            self.assertIn(
                "partial out",
                (conversion / "musescore-conversion.log").read_text(encoding="utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
