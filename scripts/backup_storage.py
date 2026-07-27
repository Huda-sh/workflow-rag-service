import os
import sys
import zipfile
import logging
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("backup")

def create_backup():
    """
    Creates a zip archive of qdrant_storage, metadata database, and storage/documents
    into storage/backups/backup_<timestamp>.zip.
    """
    storage_dir = os.path.abspath(settings.STORAGE_DIR)
    qdrant_dir = os.path.abspath(settings.QDRANT_PATH)
    backups_dir = os.path.join(storage_dir, "backups")
    os.makedirs(backups_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_name = f"backup_{timestamp}.zip"
    zip_path = os.path.join(backups_dir, zip_name)

    logger.info("Starting system backup to '%s'...", zip_path)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        # 1. Backup Qdrant storage directory
        if os.path.exists(qdrant_dir):
            for root, _, files in os.walk(qdrant_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, os.path.dirname(qdrant_dir))
                    zipf.write(file_path, arcname)

        # 2. Backup storage directory (documents & documents.db)
        if os.path.exists(storage_dir):
            for root, _, files in os.walk(storage_dir):
                if "backups" in root:
                    continue
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, os.path.dirname(storage_dir))
                    zipf.write(file_path, arcname)

    zip_size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    logger.info("Backup created successfully: %s (%.2f MB)", zip_path, zip_size_mb)
    return zip_path

if __name__ == "__main__":
    create_backup()
