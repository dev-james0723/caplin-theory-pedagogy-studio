import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install_sources as installer


class InstallerTests(unittest.TestCase):
    def test_verified_manifest_has_all_required_packages(self):
        manifest = installer.verify_manifest()
        self.assertEqual(manifest['studio_version'], '1.1.0')
        self.assertEqual({e.get('package') for e in manifest['files']} - {None}, set(installer.DESTINATIONS))

    def test_guide_install_is_idempotent_and_preserves_local_edits(self):
        manifest = installer.verify_manifest()
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            kw={'framework':home/'framework','interpreter':home/'python','assignment':home/'assignment','local_font':None}
            first=installer.install_package(manifest,'guide',home,**kw)
            self.assertEqual(first['status'],'installed_sources')
            path=Path(first['path'])/'index.html'
            self.assertTrue(path.is_file())
            self.assertEqual(installer.install_package(manifest,'guide',home,**kw)['status'],'already_matches')
            path.write_text('recipient edit')
            self.assertEqual(installer.install_package(manifest,'guide',home,**kw)['status'],'blocked_existing_installation')
            self.assertEqual(path.read_text(),'recipient edit')

    def test_open_guide_dispatches_real_local_file_url(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            with patch('sys.argv',['install_sources.py','--install','--only','guide','--open-guide','--home',td]), patch.object(installer.webbrowser,'open',return_value=True) as display:
                self.assertEqual(installer.main(),0)
                path=home/installer.DESTINATIONS['guide']/'index.html'
                display.assert_called_once_with(path.resolve().as_uri(),new=2)
                self.assertTrue(path.is_file())

    def test_open_guide_can_start_in_traditional_chinese(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            argv=['install_sources.py','--install','--only','guide','--open-guide','--guide-language','zh-Hant-HK','--home',td]
            with patch('sys.argv',argv), patch.object(installer.webbrowser,'open',return_value=True) as display:
                self.assertEqual(installer.main(),0)
                path=home/installer.DESTINATIONS['guide']/'index.html'
                display.assert_called_once_with(path.resolve().as_uri()+'?lang=zh-Hant-HK',new=2)
                self.assertTrue((path.parent/'zh-hant.html').is_file())

    def test_unverified_font_is_rejected_without_download(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'font.ttf'; path.write_bytes(b'invalid')
            with self.assertRaises(ValueError): installer.checked_font(path)


if __name__=='__main__':
    unittest.main()
