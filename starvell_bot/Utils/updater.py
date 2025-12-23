import requests
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("StarVellBot.updater")

class Updater:
    
    def __init__(self, current_version: str, update_url: str = None):
        self.current_version = current_version
        self.update_url = update_url or "https://api.github.com/repos/abuzedr/"
        self.latest_version = None
        self.update_available = False
    
    def check_for_updates(self) -> bool:
        try:
            response = requests.get(self.update_url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            self.latest_version = data.get("tag_name", "").lstrip("v")
            
            if self.compare_versions(self.current_version, self.latest_version) < 0:
                self.update_available = True
                logger.info(f"Доступно обновление: {self.latest_version}")
                return True
            else:
                self.update_available = False
                logger.info("Установлена последняя версия")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка проверки обновлений: {e}")
            return False
    
    def compare_versions(self, version1: str, version2: str) -> int:
        def version_tuple(version):
            return tuple(map(int, version.split('.')))
        
        try:
            v1 = version_tuple(version1)
            v2 = version_tuple(version2)
            
            if v1 < v2:
                return -1
            elif v1 > v2:
                return 1
            else:
                return 0
        except ValueError:
            return 0
    
    def get_update_info(self) -> Optional[Dict[str, Any]]:
        if not self.update_available:
            return None
        
        try:
            response = requests.get(self.update_url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return {
                "version": self.latest_version,
                "name": data.get("name", ""),
                "body": data.get("body", ""),
                "published_at": data.get("published_at", ""),
                "download_url": data.get("zipball_url", "")
            }
        except Exception as e:
            logger.error(f"Ошибка получения информации об обновлении: {e}")
            return None
    
    def download_update(self, download_path: str = "update.zip") -> bool:
        try:
            update_info = self.get_update_info()
            if not update_info:
                return False
            
            download_url = update_info["download_url"]
            response = requests.get(download_url, timeout=30)
            response.raise_for_status()
            
            with open(download_path, "wb") as f:
                f.write(response.content)
            
            logger.info(f"Обновление скачано: {download_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка скачивания обновления: {e}")
            return False
    
    def install_update(self, update_path: str = "update.zip") -> bool:
        try:
            import zipfile
            import shutil
            import os
            backup_dir = "backup"
            if os.path.exists(backup_dir):
                shutil.rmtree(backup_dir)
            shutil.copytree(".", backup_dir, ignore=shutil.ignore_patterns("backup", "logs", "__pycache__"))
            
            with zipfile.ZipFile(update_path, 'r') as zip_ref:
                zip_ref.extractall("temp_update")
            
            for root, dirs, files in os.walk("temp_update"):
                for file in files:
                    src = os.path.join(root, file)
                    dst = src.replace("temp_update/", "")
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
            
            shutil.rmtree("temp_update")
            os.remove(update_path)
            
            logger.info("Обновление установлено")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки обновления: {e}")
            return False
