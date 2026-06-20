# fax_sync/fax_sync.py
import json
import logging
import os
from datetime import datetime, timedelta

logging.basicConfig(
    filename=os.path.join(os.path.dirname(__file__), 'fax_sync.log'),
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load_config(path=None):
    if path is None:
        path = os.path.join(SCRIPT_DIR, 'config.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_sync_log(path=None):
    if path is None:
        path = os.path.join(SCRIPT_DIR, 'sync_log.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_sync_log(path, log):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def get_pdf_files(folder_path):
    """フォルダ内のPDFファイル名一覧を返す"""
    files = os.listdir(folder_path)
    return [f for f in files if f.lower().endswith('.pdf')]


def get_files_to_move(sync_log, move_after_hours=1):
    """sync_log の中で move_after_hours 時間以上経過したエントリを返す"""
    threshold = datetime.now() - timedelta(hours=move_after_hours)
    return {
        filename: entry
        for filename, entry in sync_log.items()
        if datetime.fromisoformat(entry['copied_at']) <= threshold
    }
