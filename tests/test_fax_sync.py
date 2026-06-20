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
    files = ['fax001.pdf', 'fax002.pdf', 'notes.txt']
    with patch('os.listdir', return_value=files):
        result = fax_sync.get_pdf_files('\\\\server\\fax')
    assert result == ['fax001.pdf', 'fax002.pdf']


def test_get_files_to_move():
    now = datetime.now()
    log = {
        "fax001.pdf": {
            "copied_at": (now - timedelta(hours=2)).isoformat(),
            "drive_file_id": "id1"
        },
        "fax002.pdf": {
            "copied_at": (now - timedelta(minutes=30)).isoformat(),
            "drive_file_id": "id2"
        }
    }
    result = fax_sync.get_files_to_move(log, move_after_hours=1)
    assert "fax001.pdf" in result
    assert "fax002.pdf" not in result


def test_get_files_to_move_not_yet():
    now = datetime.now()
    log = {
        "fax001.pdf": {
            "copied_at": (now - timedelta(minutes=30)).isoformat(),
            "drive_file_id": "id1"
        }
    }
    result = fax_sync.get_files_to_move(log, move_after_hours=1)
    assert result == {}


def test_upload_pdf_new_file():
    """新規ファイルのアップロード：Drive上に同名ファイルがない場合"""
    mock_service = MagicMock()
    # 検索結果：同名ファイルなし
    mock_service.files().list().execute.return_value = {'files': []}
    # アップロード結果
    mock_service.files().create().execute.return_value = {'id': 'new_file_id'}

    with patch('fax_sync.MediaFileUpload'):
        file_id = fax_sync.upload_pdf(
            mock_service,
            file_path='\\\\server\\fax\\fax001.pdf',
            filename='fax001.pdf',
            folder_id='inbox_folder_id'
        )
    assert file_id == 'new_file_id'


def test_upload_pdf_overwrite():
    """既存ファイルの上書きアップロード"""
    mock_service = MagicMock()
    mock_service.files().list().execute.return_value = {
        'files': [{'id': 'existing_id'}]
    }
    mock_service.files().update().execute.return_value = {'id': 'existing_id'}

    with patch('fax_sync.MediaFileUpload'):
        file_id = fax_sync.upload_pdf(
            mock_service,
            file_path='\\\\server\\fax\\fax001.pdf',
            filename='fax001.pdf',
            folder_id='inbox_folder_id'
        )
    assert file_id == 'existing_id'


def test_move_file_to_folder():
    """ファイルを別フォルダへ移動"""
    mock_service = MagicMock()
    mock_service.files().get().execute.return_value = {'parents': ['inbox_folder_id']}
    mock_service.files().update().execute.return_value = {'id': 'file_id'}

    fax_sync.move_file(mock_service, 'file_id', 'archive_folder_id')

    mock_service.files().update.assert_called_with(
        fileId='file_id',
        addParents='archive_folder_id',
        removeParents='inbox_folder_id',
        fields='id, parents'
    )
