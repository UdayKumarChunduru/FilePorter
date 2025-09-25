#!/usr/bin/env python3

import os
import sys
import tempfile
import urllib.request
import subprocess
import time
import math
from pathlib import Path
from itertools import chain
import json
import asyncio
import shutil
import re
import base64
import argparse
import configparser
import hashlib

def show_banner():
    banner = r"""
    ⟡─────────────────────────────────────────⟡  
    |          ▄▖▘▜     ▄▖    ▗               |
    |          ▙▖▌▐ █▌  ▙▌▛▌▛▘▜▘█▌▛▘          |
    |          ▌ ▌▐▖▙▖  ▌ ▙▌▌ ▐▖▙▖▌           |            
    ⟡─────────────────────────────────────────⟡
    |    File Uploader by Uday@fortecipher    |
    ⟡─────────────────────────────────────────⟡
    """
    print(banner)
    # print("Upload to: Telegram • GoFile • SourceForge • PixelDrain • Google Drive • OneDrive")
    print("─" * 100)

if sys.argv[0] == '-' or not os.path.exists(sys.argv[0]):
    temp_dir = tempfile.gettempdir()
    try:
        for f in os.listdir(temp_dir):
            if f.startswith('FilePorter') and f.endswith('.py'):
                try:
                    os.remove(os.path.join(temp_dir, f))
                except:
                    pass
    except:
        pass
    
    try:
        script_url = "https://raw.githubusercontent.com/UdayKumarChunduru/FilePorter/main/uploader.py"
        script_content = urllib.request.urlopen(script_url).read().decode('utf-8')
        script_file = os.path.join(temp_dir, f"FilePorter{time.strftime('%Y%m%d%H%M%S')}.py")
        
        with open(script_file, 'w') as f:
            f.write(script_content)
        os.chmod(script_file, 0o755)
        os.execl(sys.executable, sys.executable, script_file, *sys.argv[1:])
    except Exception as e:
        print(f"Failed to download script: {e}")
        if 'script_file' in locals() and os.path.exists(script_file):
            try:
                os.unlink(script_file)
            except:
                pass
        sys.exit(1)

def ensure_venv_and_dependencies():
    """Ensure we're running in a virtual environment with all dependencies"""
    in_venv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

    # Check if required python modules are available
    modules_needed = []
    try:
        import requests
    except ImportError:
        modules_needed.append('requests')
    try:
        from tqdm import tqdm
    except ImportError:
        modules_needed.append('tqdm')
    try:
        from requests_toolbelt import MultipartEncoder, MultipartEncoderMonitor
    except ImportError:
        modules_needed.append('requests_toolbelt')
    try:
        from telethon import TelegramClient
    except ImportError:
        modules_needed.append('telethon')

    if modules_needed or not in_venv:
        venv_path = Path.home() / '.venv'
        python_path = venv_path / 'bin' / 'python'
        if sys.platform == 'win32':
            python_path = venv_path / 'Scripts' / 'python.exe'

        if not venv_path.exists():
            print("Creating virtual environment...")
            try:
                subprocess.run([sys.executable, '-m', 'venv', str(venv_path)], check=True, capture_output=True)
            except subprocess.CalledProcessError:
                print("Failed to create virtual environment")
                return False

        if modules_needed:
            try:
                upgrade_result = subprocess.run([
                    str(python_path), '-m', 'pip', 'install', '--upgrade', 'pip'
                ], check=True, capture_output=True, text=True)
                if upgrade_result.returncode != 0:
                    print(f"Pip upgrade warning: {upgrade_result.stderr.strip()}")
                    
                result = subprocess.run([
                    str(python_path), '-m', 'pip', 'install', '-q'
                ] + modules_needed, check=True, capture_output=True, text=True)
                if result.returncode != 0:
                    print(f"Installation failed: {result.stderr.strip()}")
                    return False      
            except subprocess.CalledProcessError as e:
                print("Failed to install required packages")
                if e.stderr:
                    print(f"Error: {e.stderr.strip()}")
                return False

        os.execl(str(python_path), str(python_path), *sys.argv)
    return True

if not ensure_venv_and_dependencies():
    sys.exit(1)

import requests
from tqdm import tqdm
from requests_toolbelt import MultipartEncoder, MultipartEncoderMonitor
from telethon import TelegramClient

class UploadManager:
    USER_AGENT = "FilePorter/v1.0 (+https://github.com/UdayKumarChunduru/FilePorter)"
    
    def __init__(self, config=None):
        # Set default paths
        self.config_dir = Path.home() / '.config'
        
        # Determine config file path (command-line arg > env var > default)
        if config:
            self.config_file = Path(config)
        elif 'UPLOAD_MANAGER_CONFIG_PATH' in os.environ:
            self.config_file = Path(os.environ['UPLOAD_MANAGER_CONFIG_PATH'])
        else:
            self.config_file = self.config_dir / 'upload-manager.json'
        
        # Set other config paths with environment variable support
        self.rclone_config = Path(os.environ.get('RCLONE_CONFIG_PATH', self.config_dir / 'rclone' / 'rclone.conf'))
        self.tg_config = Path(os.environ.get('TELEGRAM_JSON_PATH', self.config_dir / 'telegram-upload.json'))
        self.tg_session = Path(os.environ.get('TELEGRAM_SESSION_PATH', self.config_dir / 'telegram-upload.session'))

        # Default values with environment variable support
        self.file_patterns = os.environ.get('FILE_PATTERNS', '*.zip,*.img').split(',')
        self.show_log_links = self.str_to_bool(os.environ.get('SHOW_LOG_LINKS', 'true'))
        
        self.tg_upload_limit = int(os.environ.get('TELEGRAM_UPLOAD_LIMIT', '2097152000'))
        self.tg_chat_id = os.environ.get('TELEGRAM_CHAT_ID', 'me')
        self.tg_bot_token = os.environ.get('TELEGRAM_BOT_TOKEN')
        self.telegram_hyperlink = self.str_to_bool(os.environ.get('TELEGRAM_HYPERLINK', 'true'))
        self.tg_upload = self.str_to_bool(os.environ.get('TELEGRAM_UPLOAD', 'true'))
        self.go_file_upload = self.str_to_bool(os.environ.get('GOFILE_UPLOAD', 'true'))
        self.sf_upload = self.str_to_bool(os.environ.get('SOURCEFORGE_UPLOAD', 'false'))
        self.pd_upload = self.str_to_bool(os.environ.get('PIXELDRAIN_UPLOAD', 'false'))
        self.gd_upload = self.str_to_bool(os.environ.get('GOOGLEDRIVE_UPLOAD', 'false'))
        self.od_upload = self.str_to_bool(os.environ.get('ONEDRIVE_UPLOAD', 'false'))
        
        # Retry defaults
        self.max_retries = int(os.environ.get('MAX_RETRIES', '3'))
        self.retry_delay = int(os.environ.get('RETRY_DELAY', '3'))
        self.retry_backoff = self.str_to_bool(os.environ.get('RETRY_BACKOFF', 'true'))

        # Service-specific settings
        self.gofile_account_token = os.environ.get('GOFILE_ACCESS_TOKEN')
        self.gofile_use_rclone = self.str_to_bool(os.environ.get('GOFILE_USE_RCLONE', 'false'))
        self.gofile_rclone_remote = os.environ.get('GOFILE_RCLONE_REMOTE')
        
        self.pd_api_key = os.environ.get('PIXELDRAIN_API_KEY')
        self.pd_use_rclone = self.str_to_bool(os.environ.get('PIXELDRAIN_USE_RCLONE', 'false'))
        self.pd_rclone_remote = os.environ.get('PIXELDRAIN_RCLONE_REMOTE')
        
        self.sf_username = os.environ.get('SOURCEFORGE_USERNAME')
        self.sf_project = os.environ.get('SOURCEFORGE_PROJECT')
        self.sf_password = os.environ.get('SOURCEFORGE_PASSWORD')
        self.sf_folder = os.environ.get('SOURCEFORGE_FOLDER', '')
        
        self.googledrive_rclone_remote = os.environ.get('GOOGLEDRIVE_RCLONE_REMOTE')
        self.onedrive_rclone_remote = os.environ.get('ONEDRIVE_RCLONE_REMOTE')

        # Load configs/mappings
        self.load_config()
        self.apply_env_vars()
        self.rclone_remotes = self.load_rclone_remotes()

        print(f"Config file: {self.config_file}")
        print(f"Telegram Upload Limit: {self.format_size(self.tg_upload_limit)}")
        print(f"Max Retries: {self.max_retries}")
        print(f"Retry Delay: {self.retry_delay} seconds")

    def with_retry(func):
        """Decorator to add retry logic to any upload function"""
        def wrapper(self, file_path, *args, **kwargs):
            service_info = {
                'upload_to_telegram': {
                    'flag': 'tg_upload',
                    'name': 'Telegram'
                },
                'upload_to_gofile': {
                    'flag': 'go_file_upload',
                    'name': 'GoFile'
                },
                'upload_to_pixeldrain': {
                    'flag': 'pd_upload', 
                    'name': 'PixelDrain'
                },
                'upload_to_sourceforge': {
                    'flag': 'sf_upload',
                    'name': 'SourceForge'
                },
                'upload_to_google_drive': {
                    'flag': 'gd_upload',
                    'name': 'Google Drive'
                },
                'upload_to_onedrive': {
                    'flag': 'od_upload',
                    'name': 'OneDrive'
                }
            }
        
            info = service_info.get(func.__name__, {'flag': None, 'name': func.__name__.replace('upload_to_', '').replace('_', ' ').title()})
            service_name = info['name']
            flag_name = info['flag']
            
            if flag_name is not None:
                if not getattr(self, flag_name, True):
                    print(f"{service_name} upload is disabled")
                    return None
        
            max_retries = self.max_retries
            base_retry_delay = self.retry_delay
        
            for attempt in range(max_retries):
                try:
                    if self.retry_backoff:
                        current_retry_delay = base_retry_delay * (2 ** attempt)
                    else:
                        current_retry_delay = base_retry_delay
                
                    if attempt > 0:
                        print(f"{service_name} retry attempt {attempt + 1}/{max_retries}...")
                
                    result = func(self, file_path, *args, **kwargs)
                    if result is not None:
                        return result
                
                    if attempt < max_retries - 1:
                        print(f"Retrying {service_name} in {current_retry_delay} seconds...")
                        time.sleep(current_retry_delay)
                        continue
                
                except (requests.exceptions.ConnectionError,
                        requests.exceptions.Timeout,
                        requests.exceptions.ChunkedEncodingError,
                        ConnectionResetError,
                        OSError) as e:
                    print(f"{service_name} network error on attempt {attempt + 1}: {e}")
                    if attempt < max_retries - 1:
                        print(f"Retrying {service_name} in {current_retry_delay} seconds...")
                        time.sleep(current_retry_delay)
                        continue
                    else:
                        print(f"All {max_retries} {service_name} attempts failed")
                        return None
                    
                except subprocess.CalledProcessError as e:
                    print(f"{service_name} process error on attempt {attempt + 1}: {e}")
                    if attempt < max_retries - 1:
                        print(f"Retrying {service_name} in {current_retry_delay} seconds...")
                        time.sleep(current_retry_delay)
                        continue
                    else:
                        print(f"All {max_retries} {service_name} attempts failed")
                        return None
                    
                except Exception as e:
                    print(f"{service_name} unexpected error on attempt {attempt + 1}: {e}")
                    return None
        
            return None
        return wrapper

    def load_rclone_remotes(self):
        """Load and parse rclone config to map remote names to their types"""
        remotes = {}

        if not self.rclone_config.exists():
            print("rclone config file not found")
            return remotes

        try:
            # Parse the rclone config file
            config = configparser.ConfigParser()
            config.read(self.rclone_config)

            for section in config.sections():
                if 'type' in config[section]:
                    remotes[section] = config[section]['type']

            print(f"Found rclone remotes: {', '.join([f'{k} ({v})' for k, v in remotes.items()])}")
            return remotes

        except Exception as e:
            print(f"Error parsing rclone config: {e}")
            return remotes

    def get_rclone_remote_name(self, remote_type):
        """Get the first remote name for a given type"""
        for remote_name, r_type in self.rclone_remotes.items():
            if r_type == remote_type:
                return remote_name
        return None

    def str_to_bool(self, value):
        """Convert string to boolean"""
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 'y')
        return bool(value)

    def log_link(self, message, link):
        """Print link only if show_log_links is enabled OR Telegram is not configured"""
        telegram_configured = self.tg_config.exists() and self.tg_session.exists()

        if self.show_log_links or not telegram_configured:
            print(f"{message}: {link}\n")
        else:
            print(f"{message}: [HIDDEN - links sent to Telegram]\n")

    def load_config(self):
        """Load configuration from config file"""
        if not self.config_file.exists():
            print(f"Config file not found: {self.config_file}")
            print("Using default settings")
            return

        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)

            # Load custom paths
            if 'RCLONE_CONFIG_PATH' in config:
                self.rclone_config = Path(config['RCLONE_CONFIG_PATH'])
                print(f"Loaded custom rclone config path: {self.rclone_config}")
            
            # Load file patterns
            if 'FILE_PATTERNS' in config:
                if isinstance(config['FILE_PATTERNS'], list):
                    self.file_patterns = config['FILE_PATTERNS']
                elif isinstance(config['FILE_PATTERNS'], str):
                    self.file_patterns = config['FILE_PATTERNS'].split(',')

            if 'SHOW_LOG_LINKS' in config:
                self.show_log_links = self.str_to_bool(config['SHOW_LOG_LINKS'])

            # Load service configurations
            if 'TELEGRAM' in config:
                tg_config = config['TELEGRAM']
                self.tg_upload = self.str_to_bool(tg_config.get('upload', self.tg_upload))
                self.tg_upload_limit = int(tg_config.get('upload_limit', self.tg_upload_limit))
                if 'json_path' in tg_config:
                    self.tg_config = Path(tg_config['json_path'])
                if 'session_path' in tg_config:
                    self.tg_session = Path(tg_config['session_path'])
                self.tg_chat_id = tg_config.get('chat_id', self.tg_chat_id)
                self.tg_bot_token = tg_config.get('bot_token', self.tg_bot_token)
                if 'hyperlink' in tg_config:
                    self.telegram_hyperlink = self.str_to_bool(tg_config.get('hyperlink', True))

            if 'GOFILE' in config:
                gofile_config = config['GOFILE']
                self.go_file_upload = self.str_to_bool(gofile_config.get('upload', self.go_file_upload))
                self.gofile_account_token = gofile_config.get('access_token', self.gofile_account_token)
                self.gofile_use_rclone = self.str_to_bool(gofile_config.get('use_rclone', self.gofile_use_rclone))
                self.gofile_rclone_remote = gofile_config.get('rclone_remote', self.gofile_rclone_remote)

            if 'PIXELDRAIN' in config:
                pd_config = config['PIXELDRAIN']
                self.pd_upload = self.str_to_bool(pd_config.get('upload', self.pd_upload))
                self.pd_api_key = pd_config.get('api_key', self.pd_api_key)
                self.pd_use_rclone = self.str_to_bool(pd_config.get('use_rclone', self.pd_use_rclone))
                self.pd_rclone_remote = pd_config.get('rclone_remote', self.pd_rclone_remote)

            if 'SOURCEFORGE' in config:
                sf_config = config['SOURCEFORGE']
                self.sf_upload = self.str_to_bool(sf_config.get('upload', self.sf_upload))
                self.sf_username = sf_config.get('username', self.sf_username)
                self.sf_project = sf_config.get('project', self.sf_project)
                self.sf_password = sf_config.get('password', self.sf_password)
                self.sf_folder = sf_config.get('folder', self.sf_folder)

            if 'GOOGLEDRIVE' in config:
                gd_config = config['GOOGLEDRIVE']
                self.gd_upload = self.str_to_bool(gd_config.get('upload', self.gd_upload))
                self.googledrive_rclone_remote = gd_config.get('rclone_remote', self.googledrive_rclone_remote)

            if 'ONEDRIVE' in config:
                od_config = config['ONEDRIVE']
                self.od_upload = self.str_to_bool(od_config.get('upload', self.od_upload))
                self.onedrive_rclone_remote = od_config.get('rclone_remote', self.onedrive_rclone_remote)

            # Load retry settings
            if 'RETRIES' in config:
                retry_config = config['RETRIES']
                self.max_retries = int(retry_config.get('max_retries', self.max_retries))
                self.retry_delay = int(retry_config.get('retry_delay', self.retry_delay))
                self.retry_backoff = self.str_to_bool(retry_config.get('retry_backoff', self.retry_backoff))

        except Exception as e:
            print(f"Error loading config file: {e}")

    def apply_env_vars(self):
        """Apply environment variables (override config file)"""
        # Custom path environment variables
        if 'RCLONE_CONFIG_PATH' in os.environ:
            self.rclone_config = Path(os.environ['RCLONE_CONFIG_PATH'])
        if 'TELEGRAM_JSON_PATH' in os.environ:
            self.tg_config = Path(os.environ['TELEGRAM_JSON_PATH'])
        if 'TELEGRAM_SESSION_PATH' in os.environ:
            self.tg_session = Path(os.environ['TELEGRAM_SESSION_PATH'])

        # Service toggles
        if 'TELEGRAM_UPLOAD_LIMIT' in os.environ:
            self.tg_upload_limit = int(os.environ['TELEGRAM_UPLOAD_LIMIT'])
        if 'TELEGRAM_CHAT_ID' in os.environ:
            self.tg_chat_id = os.environ['TELEGRAM_CHAT_ID']
        if 'TELEGRAM_BOT_TOKEN' in os.environ:
            self.tg_bot_token = os.environ['TELEGRAM_BOT_TOKEN']
        if 'TELEGRAM_HYPERLINK' in os.environ:
            self.telegram_hyperlink = self.str_to_bool(os.environ['TELEGRAM_HYPERLINK'])
            
        if 'TELEGRAM_UPLOAD' in os.environ:
            self.tg_upload = self.str_to_bool(os.environ['TELEGRAM_UPLOAD'])
        if 'GOFILE_UPLOAD' in os.environ:
            self.go_file_upload = self.str_to_bool(os.environ['GOFILE_UPLOAD'])
        if 'SOURCEFORGE_UPLOAD' in os.environ:
            self.sf_upload = self.str_to_bool(os.environ['SOURCEFORGE_UPLOAD'])
        if 'PIXELDRAIN_UPLOAD' in os.environ:
            self.pd_upload = self.str_to_bool(os.environ['PIXELDRAIN_UPLOAD'])
        if 'GOOGLEDRIVE_UPLOAD' in os.environ:
            self.gd_upload = self.str_to_bool(os.environ['GOOGLEDRIVE_UPLOAD'])
        if 'ONEDRIVE_UPLOAD' in os.environ:
            self.od_upload = self.str_to_bool(os.environ['ONEDRIVE_UPLOAD'])

        if 'FILE_PATTERNS' in os.environ:
            self.file_patterns = os.environ['FILE_PATTERNS'].split(',')

        if 'SHOW_LOG_LINKS' in os.environ:
            self.show_log_links = self.str_to_bool(os.environ['SHOW_LOG_LINKS'])

        # Retry settings
        if 'MAX_RETRIES' in os.environ:
            self.max_retries = int(os.environ['MAX_RETRIES'])
        if 'RETRY_DELAY' in os.environ:
            self.retry_delay = int(os.environ['RETRY_DELAY'])
        if 'RETRY_BACKOFF' in os.environ:
            self.retry_backoff = self.str_to_bool(os.environ['RETRY_BACKOFF'])

        # Service credentials
        if 'GOFILE_ACCESS_TOKEN' in os.environ:
            self.gofile_account_token = os.environ['GOFILE_ACCESS_TOKEN']
        if 'GOFILE_USE_RCLONE' in os.environ:
            self.gofile_use_rclone = self.str_to_bool(os.environ['GOFILE_USE_RCLONE'])
        if 'GOFILE_RCLONE_REMOTE' in os.environ:
            self.gofile_rclone_remote = os.environ['GOFILE_RCLONE_REMOTE']

        if 'PIXELDRAIN_API_KEY' in os.environ:
            self.pd_api_key = os.environ['PIXELDRAIN_API_KEY']
        if 'PIXELDRAIN_USE_RCLONE' in os.environ:
            self.pd_use_rclone = self.str_to_bool(os.environ['PIXELDRAIN_USE_RCLONE'])
        if 'PIXELDRAIN_RCLONE_REMOTE' in os.environ:
            self.pd_rclone_remote = os.environ['PIXELDRAIN_RCLONE_REMOTE']

        if 'SOURCEFORGE_USERNAME' in os.environ:
            self.sf_username = os.environ['SOURCEFORGE_USERNAME']
        if 'SOURCEFORGE_PROJECT' in os.environ:
            self.sf_project = os.environ['SOURCEFORGE_PROJECT']
        if 'SOURCEFORGE_PASSWORD' in os.environ:
            self.sf_password = os.environ['SOURCEFORGE_PASSWORD']
        if 'SOURCEFORGE_FOLDER' in os.environ:
            self.sf_folder = os.environ['SOURCEFORGE_FOLDER']

        if 'GOOGLEDRIVE_RCLONE_REMOTE' in os.environ:
            self.googledrive_rclone_remote = os.environ['GOOGLEDRIVE_RCLONE_REMOTE']
        if 'ONEDRIVE_RCLONE_REMOTE' in os.environ:
            self.onedrive_rclone_remote = os.environ['ONEDRIVE_RCLONE_REMOTE']

    def get_file_size(self, file_path):
        return os.path.getsize(file_path)

    def format_size(self, size_bytes):
        if size_bytes == 0:
            return "0B"
        size_name = ("B", "KB", "MB", "GB", "TB")
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_name[i]}"

    def format_hyperlink(self, text, url):
        """Format text as a hyperlink for Telegram Markdown"""
        return f"[{text}]({url})"

    def split_file(self, file_path, chunk_size=None):
        """Split a file into chunks of specified size"""
        if chunk_size is None:
            chunk_size = self.tg_upload_limit

        file_path = Path(file_path)
        part_num = 1
        chunk_files = []

        print(f"Splitting {file_path.name} into {self.format_size(chunk_size)} chunks...")
        try:
            with open(file_path, 'rb') as f:
                while True:
                    chunk_data = f.read(chunk_size)
                    if not chunk_data:
                        break

                    chunk_filename = f"{file_path.name}.part{part_num:03d}"
                    chunk_filepath = file_path.parent / chunk_filename

                    with open(chunk_filepath, 'wb') as chunk_file:
                        chunk_file.write(chunk_data)

                    chunk_files.append(chunk_filepath)
                    part_num += 1

            print(f"✔ Split into {len(chunk_files)} parts")
            return chunk_files

        except Exception as e:
            print(f"✘ Error splitting file: {e}")
            # Clean up any partial chunks
            for chunk_file in chunk_files:
                try:
                    os.remove(chunk_file)
                except:
                    pass
            return None

    def get_merge_instructions(self, original_filename, part_files):
        """Generate instructions for merging the split files"""
        instructions = f"\n📝 **Note:** __To reconstruct the original file__ '{original_filename}', "
        instructions += "\nuse one of these methods:\n\n"

        # Linux instructions
        instructions += "🐧 **Linux/Mac:**\n"
        instructions += f"```cat {' '.join([f.name for f in part_files])} > {original_filename}\n```\n"

        # Windows instructions
        instructions += "🗔 **Windows (Command Prompt):**\n"
        instructions += f"```copy /b {'+'.join([f.name for f in part_files])} {original_filename}\n```\n"

        # Android instructions (general)
        instructions += "</> **Android:** Use a file manager app that supports file joining/concatenation\n"

        # Verify instructions
        instructions += "\nAfter merging, verify the file integrity with:\n"
        instructions += f"```md5sum {original_filename}```\n# Compare with original MD5\n"
        return instructions

    def upload_with_rclone(self, file_path, remote_type, custom_remote_name=None):
        """Generic function to upload a file using rclone"""
        try:
            subprocess.run(['rclone', '--version'], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("✘ rclone is not installed. Please install rclone to use this upload method.")
            return None

        if not self.rclone_config.exists():
            print("rclone config not found. Cannot use rclone upload.")
            return None

        remote_name = None
        if custom_remote_name:
            if custom_remote_name in self.rclone_remotes:
                remote_name = custom_remote_name
                print(f"● Using custom rclone remote: {remote_name}")
            else:
                print(f"Custom remote '{custom_remote_name}' not found in rclone config")

        if not remote_name:
            remote_name = self.get_rclone_remote_name(remote_type)
            if remote_name:
                print(f"● Using rclone remote '{remote_name}' for type '{remote_type}'")

        if not remote_name:
            print(f"✘ No rclone remote found for type '{remote_type}'")
            return None
            
        print(f"Uploading {os.path.basename(file_path)} to {remote_name} ({remote_type}) using rclone...")
        try:
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)

            print(f"File size: {self.format_size(file_size)}")

            full_remote_path = f"{remote_name}:{file_name}"
            env = os.environ.copy()
            env['RCLONE_CONFIG'] = str(self.rclone_config)
            cmd = ['rclone', 'copyto', file_path, full_remote_path, '--progress', '--stats', '1s']
            process = subprocess.Popen(cmd, env=env)
            process.wait()

            if process.returncode == 0:
                link_result = subprocess.run(
                    ['rclone', 'link', full_remote_path], env=env,
                    capture_output=True, text=True
                )

                if link_result.returncode == 0:
                    download_url = link_result.stdout.strip()
                    self.log_link(f"✔ {remote_name} Upload Success", download_url)
                    return download_url
                else:
                    print(f"\n✔ {remote_name} Upload Success (but couldn't get shareable link)")
                    return f"Uploaded to {remote_name} but no link available"
            else:
                print(f"\n✘ {remote_name} upload failed")
                return None
        except Exception as e:
            print(f"\n✘ ERROR uploading to {remote_name}: {e}")
            return None
        
    @with_retry
    def upload_to_gofile(self, file_path):
        """Upload a file to GoFile.io using either API or rclone"""
        if hasattr(self, 'gofile_use_rclone') and self.gofile_use_rclone:
            custom_remote = getattr(self, 'gofile_rclone_remote', None)
            return self.upload_with_rclone(file_path, "gofile", custom_remote)

        session = requests.Session()
        try:
            print(f"● Uploading {os.path.basename(file_path)} to GoFile...")
            server_response = session.get('https://api.gofile.io/servers', timeout=30)
            server_data = server_response.json()
            if server_data['status'] != 'ok':
                print(f"✘ Failed to get GoFile server: {server_data}")
                return None

            server = server_data['data']['servers'][0]['name']
            print(f"Using GoFile server: {server}")

            file_size = os.path.getsize(file_path)
            file_name = os.path.basename(file_path)
            print(f"File size: {self.format_size(file_size)}")

            upload_timeout = (30, 120)
            with open(file_path, 'rb') as f:
                with tqdm(total=file_size, unit='B', unit_scale=True,
                        desc="GoFile Upload", ncols=80, mininterval=1.0) as pbar:

                    encoder = MultipartEncoder(
                        fields={'file': (file_name, f, 'application/octet-stream')}
                    )

                    monitor = MultipartEncoderMonitor(encoder, lambda monitor: pbar.update(monitor.bytes_read - pbar.n))

                    headers = {
                        'Content-Type': monitor.content_type,
                        'User-Agent': self.USER_AGENT
                    }

                    upload_response = session.post(
                        f'https://{server}.gofile.io/uploadFile',
                        data=monitor,
                        headers=headers,
                        timeout=upload_timeout
                    )

            try:
                upload_data = upload_response.json()
            except ValueError:
                print(f"✘ Invalid JSON response: {upload_response.text}")
                return None

            if upload_data['status'] == 'ok':
                link = upload_data['data']['downloadPage']
                self.log_link("✔ GoFile Upload Success", link)
                return link
            else:
                print(f"✘ GoFile upload failed: {upload_data}")
                return None
        except Exception as e:
            print(f"✘ GoFile upload error: {e}")
            return None
        finally:
            session.close()

    @with_retry
    def upload_to_pixeldrain(self, file_path):
        """Upload a file to PixelDrain using either API or rclone"""
        if hasattr(self, 'pd_use_rclone') and self.pd_use_rclone:
            custom_remote = getattr(self, 'pd_rclone_remote', None)
            return self.upload_with_rclone(file_path, "pixeldrain", custom_remote)

        if not hasattr(self, 'pd_api_key') or not self.pd_api_key:
            print("PixelDrain API key not found. Skipping PixelDrain upload.")
            return None

        session = requests.Session()
        try:
            print(f"● Uploading {os.path.basename(file_path)} to PixelDrain...")
            file_size = os.path.getsize(file_path)
            file_name = os.path.basename(file_path)

            print(f"File size: {self.format_size(file_size)}")

            url = f"https://pixeldrain.com/api/file/{requests.utils.quote(file_name)}"
            auth_header = f"Basic {base64.b64encode(f':{self.pd_api_key}'.encode()).decode()}"
            headers = {
                'Authorization': auth_header,
                'User-Agent': self.USER_AGENT,
                'Content-Length': str(file_size)
            }
            timeout = (30, 300)

            with open(file_path, 'rb') as f:
                with tqdm(total=file_size, unit='B', unit_scale=True,
                        desc="PixelDrain Upload", ncols=80, mininterval=0.5) as pbar:

                    class ProgressReader:
                        def __init__(self, file_obj, progress_callback):
                            self.file_obj = file_obj
                            self.progress_callback = progress_callback
                            self.bytes_read = 0

                        def read(self, size=-1):
                            data = self.file_obj.read(size)
                            if data:
                                self.bytes_read += len(data)
                                self.progress_callback(self.bytes_read)
                            return data

                    progress_reader = ProgressReader(f, lambda x: pbar.update(x - pbar.n))
                    response = session.put(
                        url,
                        data=progress_reader,
                        headers=headers,
                        timeout=timeout
                    )

            if response.status_code == 201:
                file_data = response.json()
                file_id = file_data.get('id')
                if file_id:
                    download_url = f"https://pixeldrain.com/u/{file_id}"
                    self.log_link("✔ PixelDrain Upload Success", download_url)
                    return download_url
                else:
                    print(f"✘ PixelDrain upload failed: No file ID in response")
                    return None
            else:
                print(f"✘ PixelDrain upload failed: HTTP {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"✘ ERROR uploading to PixelDrain: {e}")
            return None
        finally:
            session.close()

    @with_retry
    def upload_to_google_drive(self, file_path):
        """Upload a file to Google Drive using rclone"""
        custom_remote = getattr(self, 'googledrive_rclone_remote', None)
        return self.upload_with_rclone(file_path, "drive", custom_remote)
    
    @with_retry
    def upload_to_onedrive(self, file_path):
        """Upload a file to OneDrive using rclone"""
        custom_remote = getattr(self, 'onedrive_rclone_remote', None)
        return self.upload_with_rclone(file_path, "onedrive", custom_remote)

    @with_retry
    def upload_to_sourceforge(self, file_path):
        """Upload a file to SourceForge with folder/subfolder support and return the download link"""
        if not hasattr(self, 'sf_username') or not hasattr(self, 'sf_project'):
            print("SourceForge credentials not found. Skipping SourceForge upload.")
            return None

        try:
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)

            print(f"● Uploading {file_name} to SourceForge...")
            print(f"File size: {self.format_size(file_size)}")
            print(f"Project: {self.sf_project}")

            folder_path = getattr(self, 'sf_folder', '').strip('/')
            if folder_path:
                print(f"Using folder path: {folder_path}")

            ssh_base = [
                'ssh', '-o', 'StrictHostKeyChecking=no',
                '-o', 'UserKnownHostsFile=/dev/null',
                '-o', 'LogLevel=ERROR',
                f"{self.sf_username}@frs.sourceforge.net"
            ]

            rsync_base = [
                'rsync', '-avz', '--progress',
                '-e', 'ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR'
            ]

            # Add password authentication if available
            def add_password_auth(cmd):
                if hasattr(self, 'sf_password') and self.sf_password:
                    try:
                        subprocess.run(['which', 'sshpass'], check=True, capture_output=True)
                        return ['sshpass', '-p', self.sf_password] + cmd
                    except:
                        print("sshpass not installed, trying without password")
                return cmd

            if folder_path:
                print("🛠 Creating folder structure...")
                ssh_cmd = add_password_auth(ssh_base + [f"mkdir -p /home/frs/project/{self.sf_project}/{folder_path}"])

                mkdir_process = subprocess.run(
                    ssh_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )

                if mkdir_process.returncode == 0:
                    print(f"✔ Created folder structure: {folder_path}")
                elif "Could not chdir to home directory" in mkdir_process.stderr and "mkdir:" not in mkdir_process.stderr:
                    print(f"SSH warning (folder may still be created): {mkdir_process.stderr.strip()}")
                else:
                    print(f"Could not create folder structure {folder_path}: {mkdir_process.stderr.strip()}")

            # Build remote path
            sf_base_path = f"{self.sf_username}@frs.sourceforge.net:/home/frs/project/{self.sf_project}/"
            root_remote_path = sf_base_path
            if folder_path:
                root_remote_path += f"{folder_path}/"

            rsync_cmd = add_password_auth(rsync_base + [file_path, root_remote_path])

            def run_rsync_with_progress(cmd, upload_type="SourceForge"):
                process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                while True:
                    output = process.stdout.readline()
                    if output == '' and process.poll() is not None:
                        break
                    if output and '%' in output:
                        sys.stdout.write(f"\r{upload_type} Upload: {output.strip()}")
                        sys.stdout.flush()

                stdout, stderr = process.communicate()
                return process.returncode, stdout, stderr

            returncode, stdout, stderr = run_rsync_with_progress(rsync_cmd)
            if returncode == 0:
                download_path = f"{folder_path}/{file_name}" if folder_path else file_name
                download_url = f"https://sourceforge.net/projects/{self.sf_project}/files/{download_path}/download"
                self.log_link("✔ SourceForge Upload Success", download_url)
                return download_url

            # Fallback to sf project root directory if folder upload failed
            print(f"\n✘ SourceForge upload failed: {stderr}")
            print("Trying fallback method (uploading to root folder)...")

            fallback_remote_path = f"{sf_base_path}{file_name}"
            fallback_cmd = add_password_auth(rsync_base + [file_path, fallback_remote_path])

            returncode, stdout, stderr = run_rsync_with_progress(fallback_cmd, "SourceForge")
            if returncode == 0:
                download_url = f"https://sourceforge.net/projects/{self.sf_project}/files/{file_name}/download"
                print(f"\n✔ Fallback upload successful: {download_url}")
                return download_url
            print(f"✘ Fallback upload also failed: {stderr}")
            return None
        except Exception as e:
            print(f"\n✘ ERROR uploading to SourceForge: {e}")
            return None

    @with_retry
    def upload_to_telegram(self, file_path, caption=None):
        """Upload a file to Telegram using Telethon (user account or bot)"""
        if not self.tg_upload:
            if caption:
                success = self.send_telegram_message(caption)
                return "telegram_disabled_message_sent" if success else None
            return None
    
        try:
            with open(self.tg_config, 'r') as f:
                config = json.load(f)

            api_id = config.get('api_id')
            api_hash = config.get('api_hash')

            if not api_id or not api_hash:
                print("✘ Could not get API credentials from config")
                if caption:
                    success = self.send_telegram_message(caption)
                    return "invalid_config_message_sent" if success else None
                return None

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            has_bot_token = hasattr(self, 'tg_bot_token') and self.tg_bot_token
            has_session_file = self.tg_session.exists()
        
            # Determine which authentication method to use
            if has_bot_token and has_session_file:
                if self.tg_chat_id == 'me':
                    use_bot_token = False
                    print("● Using Telegram User Account (bot can't send to 'me')")
                else:
                    use_bot_token = True
                    print("● Using Telegram Bot for upload")
            elif has_bot_token:
                use_bot_token = True
                if self.tg_chat_id == 'me':
                    print("⚠️ Warning: Bots cannot send to 'me' (Saved Messages)")
                    print("Please set TELEGRAM_CHAT_ID to a channel/group where bot is added")
                    if caption:
                        success = self.send_telegram_message(caption)
                        return "bot_cant_send_to_me" if success else None
                    return None
                print("● Using Telegram Bot for upload")
            elif has_session_file:
                use_bot_token = False
                print("● Using Telegram User Account for upload")
            else:
                print("✘ Telegram: No bot token provided and session file not found")
                print("Either set TELEGRAM_BOT_TOKEN or create a Telegram session")
                if caption:
                    success = self.send_telegram_message(caption)
                    return "no_auth_message_sent" if success else None
                return None

            # Create client based on chosen method
            if use_bot_token:
                client = TelegramClient(None, api_id, api_hash)
            else:
                client = TelegramClient(str(self.tg_session), api_id, api_hash)

            async def upload_file():
                if use_bot_token:
                    await client.start(bot_token=self.tg_bot_token)
                else:
                    await client.start()

                file_size = os.path.getsize(file_path)
                file_name = os.path.basename(file_path)

                last_update = time.time()
                last_bytes = 0
                def progress_callback(current, total):
                    nonlocal last_update, last_bytes
                    current_time = time.time()
                    if current_time - last_update >= 0.1 or current == total:
                        elapsed = current_time - last_update
                        if elapsed > 0:
                            speed = (current - last_bytes) / elapsed
                            speed_str = f"{self.format_size(speed)}/s"
                        else:
                            speed_str = "0 B/s"
                        percent = (current / total) * 100
                        sys.stdout.write(f"\r● Telegram Upload: {percent:.1f}% ({self.format_size(current)}/{self.format_size(total)}) | {speed_str}")
                        sys.stdout.flush()
                        last_update = current_time
                        last_bytes = current

                try:
                    await client.send_file(
                        self.tg_chat_id,
                        file_path,
                        caption=caption,
                        progress_callback=progress_callback
                    )
                    sys.stdout.write("\r" + " " * 80 + "\r")
                    print(f"✔ Telegram Upload Success: {file_name}")
                    return "file_uploaded"

                except Exception as e:
                    # Handle specific errors
                    if "Bots can't send messages to other bots" in str(e):
                        print(f"\n✘ Telegram error: {e}")
                        print("Tip: Bots need explicit chat_id of a channel/group where they're added")
                        return None
                    elif "A wait of" in str(e) and "seconds is required" in str(e):
                        wait_time = int(str(e).split("A wait of ")[1].split(" ")[0])
                        print(f"\n✘ Telegram flood control: Need to wait {wait_time} seconds")
                        if use_bot_token:
                            print("Tip: Consider using user session instead of bot token")
                        return None
                
                    if caption:
                        sys.stdout.write("\r" + " " * 80 + "\r")
                        print(f"Telegram file upload failed, sending as message instead")
                        await client.send_message(self.tg_chat_id, f"File: {file_name}\n{caption}")
                        return "fallback_message_sent"
                    else:
                        raise e
                finally:
                    await client.disconnect()

            result = loop.run_until_complete(upload_file())
            return result
        except Exception as e:
            # Handle specific errors at outer level
            if "Bots can't send messages to other bots" in str(e):
                print(f"✘ Telegram error: {e}")
                print("Tip: Set TELEGRAM_CHAT_ID to a channel/group where bot is added")
                return None
            elif "A wait of" in str(e) and "seconds is required" in str(e):
                wait_time = int(str(e).split("A wait of ")[1].split(" ")[0])
                print(f"✘ Telegram flood control: Need to wait {wait_time} seconds")
                return None
            print(f"\n✘ Telegram upload error: {e}")
            return None

    def send_telegram_message(self, message):
        """Send a message to Telegram using Telethon (user account or bot)"""
        try:
            with open(self.tg_config, 'r') as f:
                config = json.load(f)

            api_id = config.get('api_id')
            api_hash = config.get('api_hash')

            if not api_id or not api_hash:
                print("✘ Could not get API credentials from config")
                return False

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
            if hasattr(self, 'tg_bot_token') and self.tg_bot_token:
                client = TelegramClient(None, api_id, api_hash)
            elif self.tg_session.exists():
                client = TelegramClient(str(self.tg_session), api_id, api_hash)
            else:
                print("✘ Telegram: No bot token provided and session file not found")
                print("Either set TELEGRAM_BOT_TOKEN or create a Telegram session")
                return False

            async def send_message():
                if hasattr(self, 'tg_bot_token') and self.tg_bot_token:
                    await client.start(bot_token=self.tg_bot_token)
                else:
                    await client.start()
                await client.send_message(self.tg_chat_id, message)
                await client.disconnect()

            loop.run_until_complete(send_message())
            print("✔ Sent message to Telegram")
            return True

        except Exception as e:
            # Handle flood wait errors
            if "A wait of" in str(e) and "seconds is required" in str(e):
                wait_time = int(str(e).split("A wait of ")[1].split(" ")[0])
                print(f"✘ Telegram flood control: Need to wait {wait_time} seconds")
                if hasattr(self, 'tg_bot_token') and self.tg_bot_token:
                    print("Tip: Consider using user session instead of bot token to avoid flood limits")
                return False
            print(f"✘ ERROR sending Telegram message: {e}")
            return False

    def upload_files(self, file_patterns=None):
        current_dir = Path.cwd()
        print(f"Current directory: {current_dir}")

        all_files = []
        shown_directories = set()

        patterns_to_process = file_patterns or []
        if file_patterns:
            patterns_to_use = file_patterns
            print(f"Using command-line specified patterns: {', '.join(patterns_to_use)}")
        else:
            patterns_to_use = self.file_patterns
            print(f"Using configured patterns: {', '.join(patterns_to_use)}")

        for pattern in patterns_to_use:
            pattern = pattern.strip()
            pattern_path = Path(pattern)

            if pattern_path.is_file():
                size = self.get_file_size(pattern_path)
                all_files.append((pattern_path, size))
                file_dir = pattern_path.parent.resolve()
                current_dir_abs = current_dir.resolve()
                if file_dir != current_dir_abs and file_dir not in shown_directories:
                    print(f"File directory: {file_dir}")
                    shown_directories.add(file_dir)
                print(f"✔ Found: {pattern_path.name} ({self.format_size(size)})")
            else:
                matched_files = list(current_dir.glob(pattern))
                if matched_files:
                    for f in matched_files:
                        if f.is_file():
                            size = self.get_file_size(f)
                            all_files.append((f, size))
                            print(f"✔ Found: {f.name} ({self.format_size(size)})")
                else:
                    print(f"ℹ No files found matching pattern: {pattern}")
                    
        if not all_files:
            print("✘ No files to upload in current directory.")
            return

        for file_path, file_size in all_files:
            file_path_obj = Path(file_path)
            merge_instructions = None
            all_links = []
            successful_services = []

            print(f"\n{'─'*100}")
            print(f"Processing: {os.path.basename(file_path)}")
            print(f"{'─'*100}")

            md5_hash = hashlib.md5(open(file_path, 'rb').read()).hexdigest()

            gofile_link = self.upload_to_gofile(file_path)
            if gofile_link:
                all_links.append(f"\n**GoFile:** {gofile_link}")
                successful_services.append("GoFile")
                time.sleep(2)

            sourceforge_link = self.upload_to_sourceforge(file_path)
            if sourceforge_link:
                all_links.append(f"\n**SourceForge:** {sourceforge_link}")
                successful_services.append("SourceForge")
                time.sleep(2)

            pixeldrain_link = self.upload_to_pixeldrain(file_path)
            if pixeldrain_link:
                all_links.append(f"\n**PixelDrain:** {pixeldrain_link}")
                successful_services.append("PixelDrain")
                time.sleep(2)

            googledrive_link = self.upload_to_google_drive(file_path)
            if googledrive_link:
                all_links.append(f"\n**Google Drive:** {googledrive_link}")
                successful_services.append("Google Drive")
                time.sleep(2)

            onedrive_link = self.upload_to_onedrive(file_path)
            if onedrive_link:
                all_links.append(f"\n**OneDrive:** {onedrive_link}\n")
                successful_services.append("OneDrive")
                time.sleep(2)
                
            hyperlink_enabled = getattr(self, 'telegram_hyperlink', True)
            if all_links:
                if hyperlink_enabled:
                    hyperlink_services = {
                        "GoFile": None,
                        "SourceForge": None, 
                        "PixelDrain": None,
                        "Google Drive": None,
                        "OneDrive": None
                    }
                    
                    for link in all_links:
                        if "GoFile:" in link:
                            hyperlink_services["GoFile"] = link.replace("**GoFile:** ", "").strip()
                        elif "SourceForge:" in link:
                            hyperlink_services["SourceForge"] = link.replace("**SourceForge:** ", "").strip()
                        elif "PixelDrain:" in link:
                            hyperlink_services["PixelDrain"] = link.replace("**PixelDrain:** ", "").strip()
                        elif "Google Drive:" in link:
                            hyperlink_services["Google Drive"] = link.replace("**Google Drive:** ", "").strip()
                        elif "OneDrive:" in link:
                            hyperlink_services["OneDrive"] = link.replace("**OneDrive:** ", "").strip()
                    
                    hyperlink_parts = []
                    for service_name, service_url in hyperlink_services.items():
                        if service_url:
                            hyperlink_parts.append(self.format_hyperlink(service_name, service_url))
                    
                    caption = "\nDownload:\n" + " | ".join(hyperlink_parts) if hyperlink_parts else None
                else:
                    caption = "Download:" + "\n".join(all_links)
            else:
                caption = None

            if caption and not self.tg_upload:
                print(f"\nSending download links to Telegram (upload disabled)...")
                success = self.send_telegram_message(f"**File:** ```{file_path_obj.name}```\nMD5: `{md5_hash}`\n{caption}")
                if success:
                    print(f"✔ Successfully sent links to Telegram")
                    successful_services.append("Telegram (message)")
                else:
                    print(f"✘ Failed to send links to Telegram")
            elif caption and self.tg_upload:
                print(f"Links will be included as caption in Telegram file upload")

            # Check if file needs to be split for Telegram file upload
            if file_size > self.tg_upload_limit and self.tg_upload:
                print(f"File exceeds Telegram upload limit, splitting into parts...")
                chunk_files = self.split_file(file_path)

                if not chunk_files:
                    print(f"✘ Failed to split {file_path.name}")
                    continue

                # Generate merge instructions
                merge_instructions = self.get_merge_instructions(file_path.name, chunk_files)
                print(merge_instructions)

                telegram_parts_success = True
                for i, chunk_file in enumerate(chunk_files):
                    if i == 0:
                        chunk_caption = f"**Part:** ```{chunk_file.name}```\n**Original:** ```{file_path.name}```\n"
                        if caption:
                            chunk_caption += caption
                    else:
                        chunk_caption = f"**Part:** ```{chunk_file.name}```\n**Original:** ```{file_path.name}```\n"
                    print(f"\nStarting Telegram upload: {chunk_file.name}")
                    
                    success = self.upload_to_telegram(chunk_file, chunk_caption)
                    if success:
                        print(f"✔ Successfully uploaded part: {chunk_file.name}")
                    else:
                        print(f"✘ Failed to upload part: {chunk_file.name}")
                        telegram_parts_success = False

                    # Clean up chunk file after upload
                    try:
                        os.remove(chunk_file)
                        print(f"Cleaned up: {chunk_file.name}")
                    except:
                        print(f"Could not clean up: {chunk_file.name}")

                if merge_instructions:
                    print(f"\nSending merge instructions...")
                    instructions_success = self.send_telegram_message(f"**Merge instructions for**: ```{file_path.name}```\n**MD5:** `{md5_hash}`\n{merge_instructions}")
                    if instructions_success:
                        print(f"✔ Merge instructions sent to Telegram")
                    else:
                        print(f"✘ Failed to send merge instructions to Telegram")

                if telegram_parts_success:
                    successful_services.append("Telegram (parts)")
                if successful_services:
                    services_str = ", ".join(successful_services)
                    print(f"✔ Successfully processed: {os.path.basename(file_path)} to {services_str}")
                else:
                    print(f"✘ Failed to process: {os.path.basename(file_path)} (all services failed)")
            
                print(f"{'─'*100}\n")
                continue

            telegram_success = False
            if self.tg_upload:
                print(f"\nStarting Telegram upload: {os.path.basename(file_path)}")
                if caption:
                    caption_text = f"MD5: `{md5_hash}`\n{caption}\n"
                else:
                    caption_text = f"MD5: `{md5_hash}`\n"

                print(f"Caption will include all download links")
                telegram_success = self.upload_to_telegram(file_path, caption_text)
                if telegram_success:
                    print(f"✔ Telegram upload successful: {os.path.basename(file_path)}")
                    successful_services.append("Telegram")
                else:
                    print(f"✘ Telegram upload failed: {os.path.basename(file_path)}")
            else:
                print("Telegram upload is disabled")
        
            if successful_services:
                services_str = ", ".join(successful_services)
                print(f"✔ Successfully processed: {os.path.basename(file_path)} to {services_str}")
            elif any([self.go_file_upload, self.sf_upload, self.pd_upload, self.gd_upload, self.od_upload, self.tg_upload]):
                print(f"✘ Failed to process: {os.path.basename(file_path)} (all enabled services failed)")
            else:
                print(f"Skipped: {os.path.basename(file_path)} (all services disabled)")
            print(f"{'─'*100}\n")

def main():
    parser = argparse.ArgumentParser(description='Upload files to multiple services')
    parser.add_argument('--config', '-c', help='Path to upload-manager.json config file')
    parser.add_argument('files', nargs='*', help='Files or patterns to upload (default: *.zip, *.img)')
    args = parser.parse_args()
    show_banner()

    uploader = UploadManager(args.config)
    uploader.upload_files(args.files if args.files else None)
    print("Thank you for using FilePorter! Have a good one")

if __name__ == "__main__":
    main()
