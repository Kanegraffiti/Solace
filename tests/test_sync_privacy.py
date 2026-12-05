import copy
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from cryptography.fernet import Fernet

from solace import sync


def sample_config(tmp_path):
    return {
        "paths": {name: str(tmp_path / name) for name in ("root", "cache", "journal")},
        "sync": {"restore_point": True, "dry_run": False},
    }


def test_archives_exclude_recovery_files_for_all_backends(tmp_path, monkeypatch):
    config = sample_config(tmp_path)
    cipher = Fernet(Fernet.generate_key())
    source = Path(config["paths"]["journal"]) / "entries.json"
    source.parent.mkdir()
    payload = b'[{"content":"synthetic private entry"}]'
    source.write_bytes(payload)
    config["sync"]["webdav"] = {"password": "synthetic credential"}

    def mock_upload(_config, archive, **_kwargs):
        return sync.SyncResult(archive, "mock")

    monkeypatch.setattr(sync, "_sync_s3", mock_upload)
    monkeypatch.setattr(sync, "_sync_webdav", mock_upload)
    for backend in ("local", "s3", "webdav"):
        result = sync.perform_sync(config, backend=backend, cipher=cipher)
        with ZipFile(result.archive) as archive:
            assert set(archive.namelist()) == {"journal.enc", "metadata.json"}
            metadata = json.loads(archive.read("metadata.json"))
            assert "source" not in metadata
            assert cipher.decrypt(archive.read("journal.enc")) == payload


def test_restore_uses_matching_configuration_and_preserves_nonempty_journal(tmp_path, reload_modules):
    settings = reload_modules["solace.configuration"]
    config = sample_config(tmp_path)
    cipher = settings.get_cipher(config)
    source = Path(config["paths"]["journal"]) / "entries.json"
    source.parent.mkdir(exist_ok=True)
    original = [{"content": cipher.encrypt(b"recover me").decode(), "encrypted": True}]
    source.write_text(json.dumps(original), encoding="utf-8")
    archive = sync.package_journal(config, cipher=cipher)

    recovery_config = copy.deepcopy(config)
    recovery_config["paths"]["journal"] = str(tmp_path / "recovered")
    recovery_cipher = settings.get_cipher(recovery_config)
    target = Path(recovery_config["paths"]["journal"]) / "entries.json"

    with pytest.raises(ValueError, match="Cannot decrypt"):
        sync.restore_journal(archive, recovery_config, cipher=Fernet(Fernet.generate_key()))
    assert not target.exists()

    sync.restore_journal(archive, recovery_config, cipher=recovery_cipher)
    restored = json.loads(target.read_text(encoding="utf-8"))
    assert recovery_cipher.decrypt(restored[0]["content"].encode()) == b"recover me"

    target.write_text('[{"content":"existing data"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="not empty"):
        sync.restore_journal(archive, recovery_config, cipher=recovery_cipher)
    assert json.loads(target.read_text(encoding="utf-8")) == [{"content": "existing data"}]


def test_restore_ignores_legacy_recovery_members(tmp_path):
    config = sample_config(tmp_path)
    cipher = Fernet(Fernet.generate_key())
    archive = tmp_path / "old backup.zip"
    with ZipFile(archive, "w") as bundle:
        bundle.writestr("journal.enc", cipher.encrypt(b'[{"content":"legacy entry"}]'))
        bundle.writestr("entries.json", "unused")
        bundle.writestr("config.json", "unused")
    sync.restore_journal(archive, config, cipher=cipher)
    target = Path(config["paths"]["journal"]) / "entries.json"
    assert json.loads(target.read_text(encoding="utf-8")) == [{"content": "legacy entry"}]
    assert not (target.parent / "config.json").exists()
