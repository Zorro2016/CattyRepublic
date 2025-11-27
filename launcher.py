import sys
import os
import json
import requests
import zipfile
import shutil
import webbrowser
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QProgressBar,
                             QFrame, QMessageBox, QLineEdit, QFileDialog)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

class BlurredGlassFrame(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 15px;
            }
        """)

class ModernButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(45)
        self.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #667eea, stop:1 #764ba2);
                border: none;
                border-radius: 10px;
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #764ba2, stop:1 #667eea);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5a6fd8, stop:1 #6a4590);
            }
        """)

class ModernInput(QLineEdit):
    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setFixedHeight(45)
        self.setStyleSheet("""
            QLineEdit {
                background: rgba(255, 255, 255, 0.1);
                border: 2px solid rgba(255, 255, 255, 0.3);
                border-radius: 10px;
                color: white;
                font-size: 14px;
                padding: 0 15px;
            }
            QLineEdit:focus {
                border: 2px solid rgba(255, 255, 255, 0.6);
            }
        """)

class MinecraftLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.launcher_version = "1.7.0"
        # Инициализируем config до setup_ui
        self.config = {}
        self.setup_config()  # Сначала настраиваем конфиг
        self.setup_ui()      # Затем UI
        
    def setup_config(self):
        """Настройка конфигурации"""
        self.config_file = "launcher_config.json"
        self.default_config = {
            "game_directory": str(Path.home() / "CattyRepublic"),
            "username": "Player",
            "last_build_check": "",
            "github_repo": "ваш-username/ваш-репозиторий"  # Замените на ваш репозиторий
        }
        
        # Загрузка конфигурации
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
            except:
                self.config = self.default_config.copy()
        else:
            self.config = self.default_config.copy()
        
        self.save_config()
    
    def save_config(self):
        """Сохранение конфигурации"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=4)
        
    def setup_ui(self):
        self.setWindowTitle("Catty Republic Launcher")
        self.setFixedSize(900, 750)
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #667eea, stop:1 #764ba2);
            }
        """)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Основной layout
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.setSpacing(20)
        
        # Заголовок
        title = QLabel("CATTY REPUBLIC LAUNCHER")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 32px;
                font-weight: bold;
                font-family: 'Arial';
            }
        """)
        
        # Фрейм с эффектом стекла
        glass_frame = BlurredGlassFrame()
        frame_layout = QVBoxLayout(glass_frame)
        frame_layout.setContentsMargins(30, 30, 30, 30)
        frame_layout.setSpacing(20)
        
        # Поле для ввода ника
        nickname_layout = QHBoxLayout()
        nickname_label = QLabel("Ваш ник:")
        nickname_label.setStyleSheet("color: white; font-size: 14px; font-weight: bold;")
        nickname_label.setFixedWidth(80)
        
        self.nickname_input = ModernInput("Введите ваш никнейм")
        if "username" in self.config:
            self.nickname_input.setText(self.config["username"])
        
        self.save_nickname_btn = ModernButton("Сохранить ник")
        self.save_nickname_btn.setFixedWidth(120)
        self.save_nickname_btn.clicked.connect(self.save_username)
        
        nickname_layout.addWidget(nickname_label)
        nickname_layout.addWidget(self.nickname_input)
        nickname_layout.addWidget(self.save_nickname_btn)
        
        # Информация о пути установки
        path_layout = QHBoxLayout()
        self.path_label = QLabel(f"Путь: {self.config['game_directory']}")
        self.path_label.setStyleSheet("color: white; font-size: 12px;")
        self.path_label.setWordWrap(True)
        
        self.select_path_btn = ModernButton("Изменить путь")
        self.select_path_btn.setFixedWidth(120)
        self.select_path_btn.clicked.connect(self.select_installation_path)
        
        path_layout.addWidget(self.path_label, 1)
        path_layout.addWidget(self.select_path_btn)
        
        # Информация о статусе
        self.status_label = QLabel("Готов к работе")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
            }
        """)
        
        # Прогресс бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(20)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid rgba(255,255,255,0.3);
                border-radius: 10px;
                background: rgba(255,255,255,0.1);
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #667eea, stop:1 #764ba2);
                border-radius: 8px;
            }
        """)
        
        # Кнопки установки
        install_buttons_layout = QVBoxLayout()
        install_buttons_layout.setSpacing(10)
        
        install_label = QLabel("Установка сборки:")
        install_label.setStyleSheet("color: white; font-size: 14px; font-weight: bold;")
        
        self.auto_download_btn = ModernButton("🚀 АВТОМАТИЧЕСКОЕ СКАЧИВАНИЕ")
        self.auto_download_btn.clicked.connect(self.auto_download)
        
        self.manual_install_btn = ModernButton("📁 ВЫБРАТЬ СКАЧАННЫЙ ФАЙЛ")
        self.manual_install_btn.clicked.connect(self.manual_install)
        
        self.download_guide_btn = ModernButton("🌐 ОТКРЫТЬ GOOGLE DRIVE")
        self.download_guide_btn.clicked.connect(self.open_google_drive)
        
        install_buttons_layout.addWidget(install_label)
        install_buttons_layout.addWidget(self.auto_download_btn)
        install_buttons_layout.addWidget(self.manual_install_btn)
        install_buttons_layout.addWidget(self.download_guide_btn)
        
        # Кнопки запуска
        buttons_layout = QHBoxLayout()
        
        self.play_button = ModernButton("▶ ИГРАТЬ")
        self.play_button.clicked.connect(self.launch_game)
        
        self.settings_button = ModernButton("⚙ НАСТРОЙКИ")
        self.settings_button.clicked.connect(self.show_settings)
        
        buttons_layout.addWidget(self.play_button)
        buttons_layout.addWidget(self.settings_button)
        
        # Сборка интерфейса
        frame_layout.addLayout(nickname_layout)
        frame_layout.addLayout(path_layout)
        frame_layout.addWidget(self.status_label)
        frame_layout.addWidget(self.progress_bar)
        frame_layout.addLayout(install_buttons_layout)
        frame_layout.addLayout(buttons_layout)
        
        layout.addWidget(title)
        layout.addWidget(glass_frame)
        layout.addStretch()
        
        # Проверка наличия сборки при запуске
        QTimer.singleShot(1000, self.check_build_exists)
        # Проверка обновлений при запуске
        QTimer.singleShot(2000, self.check_for_updates)
    
    def check_build_exists(self):
        """Проверка наличия сборки"""
        bat_file = os.path.join(self.config["game_directory"], "PolyMC.bat")
        if os.path.exists(bat_file):
            self.status_label.setText("Сборка обнаружена - готов к запуску!")
        else:
            self.status_label.setText("Для установки выберите один из способов выше")
    
    def select_installation_path(self):
        """Выбор пути установки"""
        path = QFileDialog.getExistingDirectory(
            self, 
            "Выберите папку для установки",
            self.config["game_directory"]
        )
        
        if path:
            self.config["game_directory"] = path
            self.path_label.setText(f"Путь: {path}")
            self.save_config()
            self.status_label.setText("Путь установки изменен")
            self.check_build_exists()
    
    def save_username(self):
        """Сохранение имени пользователя"""
        username = self.nickname_input.text().strip()
        if not username:
            QMessageBox.warning(self, "Ошибка", "Введите никнейм!")
            return
        
        if len(username) < 3:
            QMessageBox.warning(self, "Ошибка", "Никнейм должен быть至少 3 символа!")
            return
        
        self.config["username"] = username
        self.save_config()
        
        # Обновление accounts.json
        self.update_accounts_json(username)
        
        self.status_label.setText("Никнейм сохранен!")
        QTimer.singleShot(2000, lambda: self.status_label.setText("Готов к работе"))
    
    def update_accounts_json(self, username):
        """Обновление файла accounts.json с указанным ником в правильной структуре"""
        try:
            accounts_path = os.path.join(self.config["game_directory"], "accounts.json")
            
            if os.path.exists(accounts_path):
                with open(accounts_path, 'r', encoding='utf-8') as f:
                    accounts_data = json.load(f)
                
                # Обновляем структуру согласно предоставленному примеру
                if "accounts" in accounts_data and len(accounts_data["accounts"]) > 0:
                    # Обновляем первый аккаунт в списке
                    account = accounts_data["accounts"][0]
                    
                    # Обновляем имя в профиле
                    if "profile" in account and "name" in account["profile"]:
                        account["profile"]["name"] = username
                    
                    # Обновляем userName в ygg.extra
                    if "ygg" in account and "extra" in account["ygg"] and "userName" in account["ygg"]["extra"]:
                        account["ygg"]["extra"]["userName"] = username
                    
                    with open(accounts_path, 'w', encoding='utf-8') as f:
                        json.dump(accounts_data, f, indent=4, ensure_ascii=False)
                    
                    self.status_label.setText(f"Ник {username} установлен в accounts.json")
                else:
                    self.status_label.setText("Нет аккаунтов в accounts.json")
            else:
                self.status_label.setText("Файл accounts.json не найден")
                
        except Exception as e:
            error_msg = f"Не удалось обновить accounts.json: {str(e)}"
            print(error_msg)
            QMessageBox.warning(self, "Ошибка", error_msg)
    
    def check_for_updates(self):
        """Проверка обновлений сборки и лаунчера"""
        try:
            # Проверка обновления сборки
            self.check_build_update()
            
            # Проверка обновления лаунчера
            self.check_launcher_update()
                
        except Exception as e:
            print(f"Update check error: {e}")
    
    def check_build_update(self):
        """Проверка обновления сборки на Google Drive"""
        try:
            # Получаем информацию о файле на Google Drive
            file_id = "15qSLMLx5FaDiv3mpJ8VJmBrPnRC59rKd"
            URL = "https://drive.google.com/uc?export=download&id=" + file_id
            
            # Отправляем HEAD запрос для получения информации о файле
            response = requests.head(URL, allow_redirects=True)
            
            if response.status_code == 200:
                # Получаем дату последнего изменения
                last_modified = response.headers.get('last-modified')
                
                if last_modified:
                    # Сравниваем с последней проверкой
                    if last_modified != self.config.get("last_build_check"):
                        self.config["last_build_check"] = last_modified
                        self.save_config()
                        
                        # Показываем уведомление о новой версии
                        QMessageBox.information(self, "Обновление сборки", 
                                              "Доступна новая версия сборки! Рекомендуется обновить.")
            
        except Exception as e:
            print(f"Build update check error: {e}")
    
    def check_launcher_update(self):
        """Проверка обновления лаунчера на GitHub"""
        try:
            repo = self.config.get("github_repo")
            if not repo:
                return
                
            # Получаем информацию о последнем релизе
            url = f"https://api.github.com/repos/{repo}/releases/latest"
            response = requests.get(url)
            
            if response.status_code == 200:
                release_data = response.json()
                latest_version = release_data["tag_name"]
                
                # Сравниваем версии
                if self.compare_versions(latest_version, self.launcher_version) > 0:
                    reply = QMessageBox.question(self, "Обновление лаунчера", 
                                               f"Доступна новая версия лаунчера: {latest_version}\n\nОбновить сейчас?",
                                               QMessageBox.Yes | QMessageBox.No)
                    
                    if reply == QMessageBox.Yes:
                        self.update_launcher(release_data)
            
        except Exception as e:
            print(f"Launcher update check error: {e}")
    
    def compare_versions(self, v1, v2):
        """Сравнение версий"""
        v1_parts = [int(x) for x in v1.split('.')]
        v2_parts = [int(x) for x in v2.split('.')]
        
        # Дополняем версии нулями до одинаковой длины
        max_len = max(len(v1_parts), len(v2_parts))
        v1_parts.extend([0] * (max_len - len(v1_parts)))
        v2_parts.extend([0] * (max_len - len(v2_parts)))
        
        # Сравниваем по частям
        for i in range(max_len):
            if v1_parts[i] > v2_parts[i]:
                return 1
            elif v1_parts[i] < v2_parts[i]:
                return -1
        
        return 0
    
    def update_launcher(self, release_data):
        """Обновление лаунчера"""
        try:
            # Ищем asset с лаунчером
            assets = release_data.get("assets", [])
            launcher_asset = None
            
            for asset in assets:
                if asset["name"].lower().endswith(('.exe', '.zip')):
                    launcher_asset = asset
                    break
            
            if not launcher_asset:
                QMessageBox.warning(self, "Ошибка", "Не найден файл лаунчера в релизе")
                return
            
            # Скачиваем новый лаунчер
            download_url = launcher_asset["browser_download_url"]
            temp_launcher = "launcher_new.exe"
            
            self.status_label.setText("Скачивание новой версии лаунчера...")
            response = requests.get(download_url, stream=True)
            total_size = int(response.headers.get('content-length', 0))
            
            with open(temp_launcher, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size:
                            progress = int((downloaded / total_size) * 100)
                            self.progress_bar.setValue(progress)
            
            # Создаем скрипт для обновления
            self.create_update_script(temp_launcher)
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить лаунчер: {e}")
    
    def create_update_script(self, new_launcher):
        """Создание скрипта для обновления лаунчера"""
        # Определяем текущий исполняемый файл
        current_exe = sys.executable
        if not current_exe.endswith('.exe'):
            current_exe = "launcher.exe"  # Fallback
            
        # Создаем bat-скрипт для обновления
        batch_script = f"""
@echo off
chcp 65001 > nul
echo Обновление лаунчера...
timeout /t 3 /nobreak > nul
taskkill /f /im "{os.path.basename(current_exe)}" > nul 2>&1
move /Y "{new_launcher}" "{current_exe}"
start "" "{current_exe}"
del "%~f0"
"""
        
        with open("update_launcher.bat", "w", encoding='utf-8') as f:
            f.write(batch_script)
        
        # Запускаем скрипт обновления
        subprocess.Popen(["update_launcher.bat"], shell=True)
        QApplication.quit()
    
    def auto_download(self):
        """Попытка автоматического скачивания с разных источников"""
        try:
            self.status_label.setText("Попытка автоматического скачивания...")
            self.progress_bar.setValue(0)
            
            # Создаем директорию если не существует
            os.makedirs(self.config["game_directory"], exist_ok=True)
            
            temp_zip = os.path.join(self.config["game_directory"], "temp_build.zip")
            
            # Пробуем разные методы скачивания
            if self.download_from_google_drive_v2(temp_zip):
                self.install_from_zip(temp_zip)
            else:
                QMessageBox.information(self, "Информация", 
                                      "Автоматическое скачивание не сработало. Пожалуйста, используйте другие способы установки.")
                
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при автоматическом скачивании: {str(e)}")
            self.status_label.setText("Ошибка скачивания")
    
    def download_from_google_drive_v2(self, destination):
        """Улучшенное скачивание с Google Drive"""
        try:
            file_id = "15qSLMLx5FaDiv3mpJ8VJmBrPnRC59rKd"
            
            # Метод 1: Прямая ссылка с подтверждением
            URL = "https://docs.google.com/uc?export=download"
            session = requests.Session()
            
            response = session.get(URL, params={'id': file_id}, stream=True)
            token = self.get_confirm_token(response)
            
            if token:
                params = {'id': file_id, 'confirm': token}
                response = session.get(URL, params=params, stream=True)
            
            # Сохраняем файл
            self.save_response_content(response, destination)
            
            # Проверяем, является ли файл ZIP-архивом
            if self.is_zip_file(destination):
                return True
            else:
                os.remove(destination)
                return False
                
        except Exception as e:
            print(f"Google Drive v2 error: {e}")
            return False
    
    def get_confirm_token(self, response):
        """Получение токена подтверждения для Google Drive"""
        for key, value in response.cookies.items():
            if key.startswith('download_warning'):
                return value
        return None
    
    def save_response_content(self, response, destination):
        """Сохранение содержимого ответа с прогрессом"""
        CHUNK_SIZE = 32768
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(destination, 'wb') as f:
            downloaded = 0
            for chunk in response.iter_content(CHUNK_SIZE):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size:
                        progress = int((downloaded / total_size) * 100)
                        self.progress_bar.setValue(progress)
                        self.status_label.setText(f"Скачивание: {progress}%")
    
    def manual_install(self):
        """Ручная установка из выбранного ZIP-файла"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Выберите файл сборки (ZIP)",
                "",
                "ZIP Files (*.zip);;All Files (*)"
            )
            
            if not file_path:
                return
            
            self.status_label.setText("Проверка файла...")
            self.progress_bar.setValue(0)
            
            # Проверяем, что это ZIP-файл
            if not self.is_zip_file(file_path):
                QMessageBox.critical(self, "Ошибка", "Выбранный файл не является ZIP-архивом!")
                return
            
            # Создаем директорию если не существует
            os.makedirs(self.config["game_directory"], exist_ok=True)
            
            self.install_from_zip(file_path)
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при установке: {str(e)}")
            self.status_label.setText("Ошибка установки")
    
    def install_from_zip(self, zip_path):
        """Установка из ZIP-файла"""
        try:
            self.status_label.setText("Распаковка сборки...")
            self.extract_zip(zip_path, self.config["game_directory"])
            
            # Обновление ника после установки
            if "username" in self.config:
                self.update_accounts_json(self.config["username"])
            
            self.status_label.setText("Сборка успешно установлена!")
            self.progress_bar.setValue(100)
            
            QMessageBox.information(self, "Успех", "Сборка успешно установлена и настроена!")
            
        except Exception as e:
            raise Exception(f"Ошибка при установке из ZIP: {str(e)}")
    
    def open_google_drive(self):
        """Открытие Google Drive в браузере"""
        webbrowser.open("https://drive.google.com/file/d/15qSLMLx5FaDiv3mpJ8VJmBrPnRC59rKd/view?usp=sharing")
        
        instructions = (
            "Google Drive открыт в браузере.\n\n"
            "Инструкция:\n"
            "1. Нажмите 'Скачать' в Google Drive\n"
            "2. Дождитесь завершения скачивания\n"
            "3. Вернитесь в лаунчер и нажмите 'ВЫБРАТЬ СКАЧАННЫЙ ФАЙЛ'\n"
            "4. Выберите скачанный ZIP-файл\n\n"
            "После установки введите ваш никнейм и нажмите 'Сохранить ник'"
        )
        
        QMessageBox.information(self, "Инструкция по установке", instructions)
    
    def is_zip_file(self, filepath):
        """Проверка, является ли файл ZIP-архивом"""
        try:
            with open(filepath, 'rb') as f:
                return f.read(4) == b'PK\x03\x04'
        except:
            return False
    
    def extract_zip(self, zip_path, extract_to):
        """Распаковка ZIP-архива с прогрессом"""
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            file_list = zip_ref.namelist()
            for i, file in enumerate(file_list):
                try:
                    zip_ref.extract(file, extract_to)
                    progress = int((i / len(file_list)) * 100)
                    self.progress_bar.setValue(progress)
                    self.status_label.setText(f"Распаковка: {progress}%")
                except Exception as e:
                    print(f"Ошибка при распаковке {file}: {e}")
    
    def launch_game(self):
        """Запуск Minecraft через PolyMC.bat"""
        try:
            self.status_label.setText("Запуск игры...")
            
            # Путь к bat файлу
            bat_file = os.path.join(self.config["game_directory"], "PolyMC.bat")
            
            if os.path.exists(bat_file):
                import subprocess
                # Запускаем bat файл в директории игры
                subprocess.Popen([bat_file], cwd=self.config["game_directory"], shell=True)
                self.status_label.setText("Игра запускается...")
                
                # Возвращаем статус через 3 секунды
                QTimer.singleShot(3000, lambda: self.status_label.setText("Готов к работе"))
            else:
                QMessageBox.information(self, "Информация", 
                                      "Сборка не установлена. Выберите способ установки выше")
                self.status_label.setText("Сборка не найдена")
                
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось запустить игру: {str(e)}")
            self.status_label.setText("Ошибка запуска")
    
    def show_settings(self):
        """Показать настройки"""
        bat_file = os.path.join(self.config["game_directory"], "PolyMC.bat")
        build_exists = "Да" if os.path.exists(bat_file) else "Нет"
        
        info_text = (
            f"Версия лаунчера: {self.launcher_version}\n"
            f"Директория игры: {self.config['game_directory']}\n"
            f"Текущий ник: {self.config.get('username', 'Не установлен')}\n"
            f"Сборка установлена: {build_exists}\n"
            f"GitHub репозиторий: {self.config.get('github_repo', 'Не указан')}"
        )
        
        QMessageBox.information(self, "Настройки", info_text)

def main():
    app = QApplication(sys.argv)
    
    # Установка стиля приложения
    app.setStyle('Fusion')
    
    launcher = MinecraftLauncher()
    launcher.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()