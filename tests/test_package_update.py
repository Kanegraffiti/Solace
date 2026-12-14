import json
import os
from unittest import TestCase
from unittest.mock import Mock, patch

from solace import entry, package_update

NAME = "kanegraffiti-solace"


class PackageUpdateTests(TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.prefix = self.root / "venvs" / NAME
        self.site = self.prefix / "lib" / "site-packages"
        self.site.mkdir(parents=True)
        self.dist = Mock()
        self.dist.locate_file.return_value = self.site
        self.dist.read_text.return_value = None
        for target, value in [
            ("sys.prefix", str(self.prefix)),
            ("sys.base_prefix", str(self.root)),
            ("sys.executable", str(self.prefix / "bin" / "python")),
            ("sysconfig.get_path", Mock(return_value=str(self.site))),
            ("distribution", Mock(return_value=self.dist)),
        ]:
            patcher = patch("solace.package_update." + target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_pip_updates_only_current_interpreter(self):
        with patch.dict(os.environ, {"PIP_TARGET": "/wrong", "PIP_CONFIG_FILE": "/wrong/config"}):
            command, env = package_update.upgrade_command(NAME)
        self.assertEqual(command[:5], [str(self.prefix / "bin" / "python"), "-m", "pip", "install", "--upgrade"])
        self.assertEqual(command[-1], NAME)
        self.assertNotIn("PIP_TARGET", env)
        self.assertEqual(env["PIP_CONFIG_FILE"], os.devnull)

    def test_pipx_uses_home_of_current_install(self):
        metadata = self.prefix / "pipx_metadata.json"
        metadata.write_text(json.dumps({"main_package": {"package": NAME}}))
        with patch("solace.package_update.shutil.which", return_value="/path/pipx"):
            command, env = package_update.upgrade_command(NAME)
        self.assertEqual(command, ["/path/pipx", "upgrade", NAME])
        self.assertEqual(env["PIPX_HOME"], str(self.root))

    def test_refuses_shared_or_direct_installs(self):
        self.dist.locate_file.return_value = self.root
        with self.assertRaisesRegex(package_update.PackageUpdateError, "outside"):
            package_update.upgrade_command(NAME)
        self.dist.locate_file.return_value = self.site
        self.dist.read_text.return_value = '{"dir_info": {"editable": true}}'
        with self.assertRaisesRegex(package_update.PackageUpdateError, "original source"):
            package_update.upgrade_command(NAME)

    def test_refuses_system_python(self):
        with patch("solace.package_update.sys.base_prefix", str(self.prefix)):
            with self.assertRaisesRegex(package_update.PackageUpdateError, "Not in an isolated"):
                package_update.upgrade_command(NAME)

    def test_cli_returns_updater_status(self):
        with patch("solace.entry.sys.argv", ["solace", "update"]):
            with patch("solace.package_update.subprocess.run", return_value=Mock(returncode=7)) as run:
                self.assertEqual(entry.main(), 7)
                run.assert_called_once()
