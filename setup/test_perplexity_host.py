#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import perplexity_host as host


class PerplexityHostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="perplexity-studio-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plugin = self.root / host.PLUGIN_PATH
        self.plugin.mkdir(parents=True)
        (self.plugin / "plugin.json").write_text(json.dumps({
            "name": host.PLUGIN_NAME,
            "version": "1.1.1",
            "description": "Studio portable plugin",
        }), encoding="utf-8")
        for name in ("setup", "caplin-studio"):
            skill = self.plugin / "skills" / name / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(f'---\nname: {name}\ndescription: "A Studio workflow."\n---\n\n# Skill\n', encoding="utf-8")

    @patch.object(host.shutil, "which", return_value=None)
    def test_missing_cli_still_reports_exact_manual_import(self, _):
        result = host.inspect_perplexity(self.root)
        self.assertEqual(result["status"], "manual_handoff_required")
        self.assertEqual(result["plugin_version"], "1.1.1")
        self.assertEqual(result["release_plugin_folder_url"], f"{host.REPOSITORY_URL}/tree/v1.1.1/{host.PLUGIN_PATH}")
        self.assertEqual(result["plugin_folder_url"], f"{host.REPOSITORY_URL}/tree/main/{host.PLUGIN_PATH}")
        self.assertEqual(result["publication_status"], "not_checked")
        self.assertFalse(result["account_imported"])
        self.assertFalse(result["cli_available"])
        self.assertTrue(result["package"]["uncompressed_bytes"] > 0)
        self.assertEqual(set(result["package"]["skill_names"]), {"setup", "caplin-studio"})

    @patch.object(host.shutil, "which", return_value="/path/to/perplexity")
    @patch.object(host.subprocess, "run")
    def test_cli_probe_is_version_and_help_only(self, run, _):
        run.side_effect = [subprocess.CompletedProcess([], 0, "perplexity 1.2.3\n", ""),
                           subprocess.CompletedProcess([], 0, "--device DEVICE (here, cloud, or another)", "")]
        result = host.inspect_perplexity(self.root)
        self.assertTrue(result["cli_available"])
        self.assertEqual(result["cli"]["version"], "1.2.3")
        self.assertTrue(result["cli"]["device_flag_verified"])
        self.assertEqual([call.args[0] for call in run.call_args_list],
                         [["/path/to/perplexity", "--version"], ["/path/to/perplexity", "computer", "--help"]])
        self.assertTrue(all(call.kwargs["stdin"] == subprocess.DEVNULL for call in run.call_args_list))
        self.assertFalse(result["account_imported"])

    @patch.object(host.shutil, "which", return_value="/path/to/perplexity")
    @patch.object(host.subprocess, "run", side_effect=subprocess.TimeoutExpired("perplexity", 5))
    def test_cli_probe_timeout_is_not_claimed_ready(self, _, __):
        result = host.inspect_perplexity(self.root)
        self.assertEqual(result["status"], "manual_handoff_required")
        self.assertEqual(result["cli"]["probe_status"], "probe_unavailable")
        self.assertFalse(result["cli"]["device_flag_verified"])

    @patch.object(host.shutil, "which")
    def test_reject_cloud_and_remote_device_before_cli_or_zip(self, which):
        for device in ("cloud", "Mac mini", "device-123"):
            with self.subTest(device=device):
                archive = self.root / f"{device}.zip"
                result = host.install_perplexity(self.root, device=device, approved=True, zip_path=archive)
                self.assertEqual(result["status"], "blocked_local_device_required")
                self.assertIsNone(result["local_session_command"])
                self.assertFalse(archive.exists())
        which.assert_not_called()

    @patch.object(host.platform, "system", return_value="Windows")
    @patch.object(host.platform, "machine", return_value="AMD64")
    @patch.object(host.shutil, "which", return_value=None)
    def test_local_device_selection_and_supported_windows_receipt(self, *_):
        result = host.inspect_perplexity(self.root, device="here")
        self.assertTrue(result["platform"]["cli_platform_supported"])
        self.assertEqual(result["local_session_command"], ["perplexity", "computer", "--device", "here", "-C", str(self.root.resolve())])
        self.assertFalse(result["account_imported"])

    @patch.object(host.shutil, "which", return_value=None)
    def test_version_comes_from_actual_manifest(self, _):
        p = self.plugin / "plugin.json"
        data = json.loads(p.read_text()); data["version"] = "3.2.7"
        p.write_text(json.dumps(data))
        result = host.inspect_perplexity(self.root)
        self.assertEqual(result["plugin_version"], "3.2.7")
        self.assertIn("/tree/v3.2.7/", result["release_plugin_folder_url"])

    @patch.object(host.shutil, "which", return_value=None)
    def test_archive_needs_opt_in_and_keeps_account_import_manual(self, _):
        archive = self.root / "studio.zip"
        before = host.install_perplexity(self.root, zip_path=archive)
        self.assertEqual(before["archive"]["status"], "approval_required")
        self.assertFalse(archive.exists())
        result = host.install_perplexity(self.root, approved=True, zip_path=archive)
        self.assertEqual(result["status"], "manual_handoff_required")
        self.assertFalse(result["account_imported"])
        self.assertEqual(result["archive"]["status"], "verified_created")
        self.assertEqual(result["archive"]["sha256"], hashlib.sha256(archive.read_bytes()).hexdigest())
        with zipfile.ZipFile(archive) as contents:
            self.assertEqual(set(contents.namelist()), {"plugin.json", "skills/setup/SKILL.md", "skills/caplin-studio/SKILL.md"})
            self.assertIsNone(contents.testzip())
            self.assertEqual(json.loads(contents.read("plugin.json"))["version"], "1.1.1")

    @patch.object(host.shutil, "which", return_value=None)
    def test_archive_does_not_overwrite_existing_output_or_source(self, _):
        archive = self.root / "studio.zip"
        archive.write_text("sentinel")
        result = host.install_perplexity(self.root, approved=True, zip_path=archive)
        self.assertEqual(result["archive"]["status"], "blocked")
        self.assertEqual(archive.read_text(), "sentinel")
        nested = self.plugin / "studio.zip"
        result = host.install_perplexity(self.root, approved=True, zip_path=nested)
        self.assertEqual(result["archive"]["status"], "blocked")
        self.assertFalse(nested.exists())
        wrong_suffix = self.root / "studio.txt"
        result = host.install_perplexity(self.root, approved=True, zip_path=wrong_suffix)
        self.assertEqual(result["archive"]["status"], "blocked")
        self.assertFalse(wrong_suffix.exists())

    @patch.object(host.shutil, "which")
    def test_invalid_package_refuses_to_probe_or_upload(self, which):
        p = self.plugin / "plugin.json"
        p.write_text('{"name":"unrelated", "version":"1.1.1"}')
        result = host.inspect_perplexity(self.root)
        self.assertEqual(result["status"], "blocked_package_invalid")
        which.assert_not_called()

    @patch.object(host.shutil, "which", return_value=None)
    def test_size_file_and_skill_limits_fail_closed(self, _):
        with patch.object(host, "MAX_BYTES", 1):
            self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")
        with patch.object(host, "MAX_FILES", 2):
            self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")
        with patch.object(host, "MAX_SKILLS", 1):
            self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")

    @patch.object(host.shutil, "which", return_value=None)
    def test_unexpected_connector_and_nested_skill_are_rejected(self, _):
        connector = self.plugin / "mcp.json"
        connector.write_text("{}")
        self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")
        connector.unlink()
        nested = self.plugin / "skills/setup/references/other/SKILL.md"
        nested.parent.mkdir(parents=True)
        nested.write_text("---\nname: other\ndescription: Other.\n---\n")
        self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")

    @patch.object(host.shutil, "which", return_value=None)
    def test_symlink_is_rejected_without_following_private_path(self, _):
        private = self.root / "private.txt"
        private.write_text("local fixture")
        link = self.plugin / "unrelated.txt"
        try:
            link.symlink_to(private)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable on this platform")
        self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")
        self.assertEqual(private.read_text(), "local fixture")

    @patch.object(host.shutil, "which", return_value=None)
    def test_unexpected_scalar_frontmatter_is_rejected(self, _):
        skill = self.plugin / "skills" / "setup" / "SKILL.md"
        for value in ("null", "true", ">", "|"):
            with self.subTest(value=value):
                skill.write_text(f"---\nname: setup\ndescription: {value}\n---\n")
                self.assertEqual(host.inspect_perplexity(self.root)["status"], "blocked_package_invalid")

    def test_archive_child_does_not_read_through_external_directory(self):
        private = self.root / "outside"
        private.mkdir()
        (private / "file.txt").write_text("local fixture")
        link = self.plugin / "linked"
        try:
            link.symlink_to(private, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable on this platform")
        with self.assertRaises(ValueError):
            host._child(self.plugin, "linked/file.txt")

    @patch.object(host.shutil, "which", return_value=None)
    def test_actual_portable_package_is_within_current_perplexity_limits(self, _):
        result = host.inspect_perplexity(host.REPO)
        self.assertEqual(result["status"], "manual_handoff_required", result)
        self.assertEqual(result["package"]["status"], "structurally_verified")
        self.assertLessEqual(result["package"]["file_count"], host.MAX_FILES)
        self.assertLessEqual(result["package"]["uncompressed_bytes"], host.MAX_BYTES)
        self.assertIn("setup", result["package"]["skill_names"])
        self.assertIn("caplin-studio", result["package"]["skill_names"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
