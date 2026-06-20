# fax_sync/fax_sync.py
import json
import logging
import os
from datetime import datetime, timedelta

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except BaseException:
    Credentials = None
    InstalledAppFlow = None
    Request = None
    build = None
    MediaFileUpload = None

SCOPES = ['https://www.googleapis.com/auth/drive']

logging.basicConfig(
    filename=os.path.join(os.path.dirname(__file__), 'fax_sync.log'),
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_drive_service(credentials_path=None, token_path=None):
    """Google Drive API サービスオブジェクトを返す"""
    if credentials_path is None:
        credentials_path = os.path.join(SCRIPT_DIR, 'credentials.json')
    if token_path is None:
        token_path = os.path.join(SCRIPT_DIR, 'token.json')

    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, 'w') as f:
            f.write(creds.to_json())

    return build('drive', 'v3', credentials=creds)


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


def upload_pdf(service, file_path, filename, folder_id):
    """PDFをDriveにアップロード。同名ファイルがあれば上書き。DriveファイルIDを返す。"""
    query = f"name='{filename}' and '{folder_id}' in parents and trashed=false"
    existing = service.files().list(q=query, fields='files(id)').execute().get('files', [])

    media = MediaFileUpload(file_path, mimetype='application/pdf')

    if existing:
        file_id = existing[0]['id']
        service.files().update(fileId=file_id, media_body=media).execute()
        logger.info(f"上書きアップロード: {filename} -> {file_id}")
        return file_id
    else:
        meta = {'name': filename, 'parents': [folder_id]}
        result = service.files().create(body=meta, media_body=media, fields='id').execute()
        file_id = result['id']
        logger.info(f"新規アップロード: {filename} -> {file_id}")
        return file_id


def move_file(service, file_id, dest_folder_id):
    """Driveファイルをdestフォルダへ移動する"""
    file_meta = service.files().get(fileId=file_id, fields='parents').execute()
    previous_parents = ','.join(file_meta.get('parents', []))
    service.files().update(
        fileId=file_id,
        addParents=dest_folder_id,
        removeParents=previous_parents,
        fields='id, parents'
    ).execute()
    logger.info(f"移動完了: {file_id} -> {dest_folder_id}")


def main():
    config = load_config()
    sync_log_path = os.path.join(SCRIPT_DIR, 'sync_log.json')

    # sync_log.json がなければ空で初期化
    if not os.path.exists(sync_log_path):
        save_sync_log(sync_log_path, {})
    sync_log = load_sync_log(sync_log_path)

    # Google Drive 認証
    try:
        service = get_drive_service()
    except Exception as e:
        logger.error(f"Google Drive 認証失敗: {e}")
        return

    # STEP1：コピー処理
    fax_folder = config['fax_folder']
    inbox_folder_id = config['drive_inbox_folder_id']

    try:
        pdf_files = get_pdf_files(fax_folder)
    except Exception as e:
        logger.error(f"ファックスフォルダへのアクセス失敗: {e}")
        return

    for filename in pdf_files:
        file_path = os.path.join(fax_folder, filename)
        try:
            file_id = upload_pdf(service, file_path, filename, inbox_folder_id)
            sync_log[filename] = {
                'copied_at': datetime.now().isoformat(),
                'drive_file_id': file_id
            }
        except Exception as e:
            logger.error(f"アップロード失敗 {filename}: {e}")

    save_sync_log(sync_log_path, sync_log)
    logger.info(f"コピー処理完了: {len(pdf_files)} 件")

    # STEP2：移動処理
    archive_folder_id = config['drive_archive_folder_id']
    to_move = get_files_to_move(sync_log, config.get('move_after_hours', 1))

    for filename, entry in to_move.items():
        try:
            move_file(service, entry['drive_file_id'], archive_folder_id)
            del sync_log[filename]
            logger.info(f"移動完了: {filename}")
        except Exception as e:
            logger.error(f"移動失敗 {filename}: {e}")

    save_sync_log(sync_log_path, sync_log)
    logger.info(f"移動処理完了: {len(to_move)} 件")


if __name__ == '__main__':
    main()
