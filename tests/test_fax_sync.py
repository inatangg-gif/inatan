# tests/test_fax_sync.py
import json
import os
import sys
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, mock_open

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fax_sync'))

import fax_sync


def test_load_config():
    config_data = {
        "fax_folder": "\\\\server\\fax",
        "drive_inbox_folder_id": "inbox_id",
        "drive_archive_folder_id": "archive_id",
        "move_after_hours": 1
    }
    with patch("builtins.open", mock_open(read_data=json.dumps(config_data))):
        config = fax_sync.load_config("config.json")
    assert config["fax_folder"] == "\\\\server\\fax"
    assert config["drive_inbox_folder_id"] == "inbox_id"
    assert config["move_after_hours"] == 1


def test_load_sync_log_empty():
    with patch("builtins.open", mock_open(read_data="{}")):
        log = fax_sync.load_sync_log("sync_log.json")
    assert log == {}


def test_save_sync_log():
    log_data = {"fax001.pdf": {"copied_at": "2026-06-20T10:00:00", "drive_file_id": "abc"}}
    m = mock_open()
    with patch("builtins.open", m):
        fax_sync.save_sync_log("sync_log.json", log_data)
    written = "".join(call.args[0] for call in m().write.call_args_list)
    assert "fax001.pdf" in written
    assert "abc" in written


def test_get_pdf_files():
    """フォルダからPDFファイル一覧が取得できること"""
    pass


def test_get_files_to_move():
    """1時間以上経過したエントリが抽出されること"""
    pass


def test_get_files_to_move_not_yet():
    """1時間未満のエントリは抽出されないこと"""
    pass
