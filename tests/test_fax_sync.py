# tests/test_fax_sync.py
import json
import os
import sys
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, mock_open

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fax_sync'))

import fax_sync


def test_load_config():
    """config.json が正しく読み込めること"""
    pass


def test_load_sync_log_empty():
    """sync_log.json が空のとき空dictを返すこと"""
    pass


def test_save_sync_log():
    """sync_log.json が正しく書き込まれること"""
    pass


def test_get_pdf_files():
    """フォルダからPDFファイル一覧が取得できること"""
    pass


def test_get_files_to_move():
    """1時間以上経過したエントリが抽出されること"""
    pass


def test_get_files_to_move_not_yet():
    """1時間未満のエントリは抽出されないこと"""
    pass
