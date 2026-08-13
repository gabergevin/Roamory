from __future__ import annotations

import argparse
import threading,sys
from pathlib import Path

from .database import InventoryDatabase
from .runtime import SingleInstance, app_paths, backup_database, configure_logging, ensure_app_paths, install_exception_logging
from .web import create_server

class DesktopApi:
    def choose_photo_folder(self):
        import webview
        local_pictures=Path.home()/"Pictures";initial=local_pictures if local_pictures.is_dir() else Path.home()
        result=webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG,directory=str(initial),allow_multiple=False)
        if not result:return None
        return str(result[0] if isinstance(result,(list,tuple)) else result)


def launch(database: Path | None = None, data_root: Path | None = None) -> int:
    paths = app_paths(data_root); ensure_app_paths(paths); logger = configure_logging(paths); install_exception_logging(logger)
    database = (database or paths.database).resolve()
    with SingleInstance(paths.lock):
        backup = backup_database(database, paths.backups)
        if backup: logger.info("database backup created path=%s", backup)
        migration = InventoryDatabase(database); migration.close()
        bundle=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parents[2])); candidates=[bundle/"exiftool"/"exiftool.exe",Path(__file__).resolve().parents[2]/"tools"/"exiftool"/"exiftool-13.59_64"/"exiftool.exe"]
        exiftool=next((candidate for candidate in candidates if candidate.is_file()),None);logger.info("metadata engine=%s",exiftool or "filesystem fallback")
        server = create_server(database, paths.cache, port=0, exiftool=exiftool)
        thread = threading.Thread(target=server.serve_forever, name="phototrips-local-server", daemon=True); thread.start()
        url = f"http://127.0.0.1:{server.server_port}/"; logger.info("desktop session started url=%s database=%s", url, database)
        try:
            try: import webview
            except ImportError as error: raise RuntimeError("Desktop support is not installed. Install PhotoTrips with the 'desktop' extra.") from error
            webview.create_window("Roamory — Your memories, mapped.", url=url, js_api=DesktopApi(), width=1280, height=820, min_size=(960, 640), background_color="#F3F6F8", text_select=False)
            webview.start(gui="edgechromium", private_mode=True, storage_path=str(paths.cache.parent / "webview"), debug=False)
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=5); logger.info("desktop session stopped")
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(prog="phototrips-desktop");parser.add_argument("--database",type=Path);parser.add_argument("--data-root",type=Path)
    args=parser.parse_args(argv)
    try:return launch(args.database,args.data_root)
    except (RuntimeError,OSError) as error:
        paths=app_paths(args.data_root);logger=configure_logging(paths);logger.error("startup failed: %s",error)
        return 2
