# 🧳 File Porter
> A Python-based CLI tool for file uploading with Telegram integration.  
> Automatically uploads files to multiple cloud services and manages download links.

## 🔍 Quick Navigation
[**FilePorter**](https://github.com/UdayKumarChunduru/FilePorter)
<br>├── [🛠 Features](#-features)
<br>├── [🎫 Supported Services](#-supported-services)
<br>├── [🧩 Dependencies](#-dependencies)
<br>├── [🚀 Quick Start / Usage](#-quick-start--usage)
<br>├── [⚙️ Configuration](#️-configuration)
<br>├── [🙏 Credits](#-credits--acknowledgments)
<br>├── [🪪 License](#-license)
<br>├── [🧑‍💻 Contributing](#-contributing)
<br>├── [💬 Support](#-support)
<br>└── [🧯 Troubleshooting](#-troubleshooting)

⭐️ **Star the project!**  
If FilePorter helps streamline your workflow, [give it a star on GitHub](https://github.com/UdayKumarChunduru/FilePorter)! Your support means a lot and helps improve the tool.

## 🛠 Features
- **Multi-Service Uploads:** Supports GoFile, SourceForge, PixelDrain, Google Drive, and OneDrive.
- **Telegram Integration:** Upload files to saved messages, channels, groups, or users via user accounts or bot tokens with configurable hyperlinks.
- **Custom Config Paths:** Specify custom locations for all configuration files.
- **Flexible File Discovery:** Pattern matching via glob or specific file paths (absolute or relative).
- **Smart Chunking:** Automatically splits large files for Telegram and includes merge instructions.
- **Retry Logic:** Automatic retries with exponential backoff on failures.
- **Progress Feedback:** Real-time progress bars for uploads.
- **Link Formatting:** Configurable Telegram hyperlinks (clickable Markdown vs raw URLs).
- **Privacy Controls:** Optionally hide download links from terminal output.
- **Cross-Platform:** Works on Linux, macOS, Windows, and Android (Termux).

## 🎫 Supported Services
| Service	| Free API | Account Required |	Rclone Support | Enabled by Default | Notes                  |
|---------|----------|------------------|----------------|----------------|----------------------------|
| Telegram | Yes | Yes/Bot Token | No | ✔ Enabled | 2GB file limit (configurable), supports bots, any chat destination, auto-splitting |
| GoFile | Yes | No | Premium	| ✔ Enabled | Public API available, rclone for premium account users     |
| PixelDrain | No | Yes | Premium	| ✘ Disabled | Requires API key, rclone for premium account users    |
| SourceForge | Yes | Yes | No | ✘ Disabled | Requires pre-created project                             |
| Google Drive | Yes | Yes | Yes | ✘ Disabled | Requires rclone configuration                          |
| OneDrive | Yes | Yes | Yes | ✘ Disabled | Requires rclone configuration                              |

## 🧩 Dependencies
### Android (Termux)
```bash
pkg update
pkg install -y python curl rust openssh sshpass rsync rclone
```
### Debian/Ubuntu
```bash
sudo apt update
sudo apt install -y curl python3 python3-pip python3-venv ssh sshpass rsync
```
### Arch Linux/Manjaro/EndeavourOS
```bash
sudo pacman -Syu --noconfirm
sudo pacman -S --noconfirm curl python python-pip openssh sshpass rsync
```
### Alpine Linux
```bash
# Update package index
sudo apk update

# Enable testing repository (temporary for this session)
echo "@testing http://dl-cdn.alpinelinux.org/alpine/edge/testing" | sudo tee -a /etc/apk/repositories

# Update again to include testing packages
sudo apk update

# Install all dependencies, including sshpass from testing repo
sudo apk add curl python3 py3-pip py3-virtualenv openssh rsync sshpass@testing
```
### Fedora/RHEL/CentOS Stream
```bash
sudo dnf update -y
sudo dnf install -y curl python3 python3-pip python3-virtualenv openssh-clients sshpass rsync
```
### openSUSE
```bash
sudo zypper refresh
sudo zypper install -y curl python3-pip python3-virtualenv openssh sshpass rsync
```
### macOS
```
# Install Homebrew (first if not installed)
brew update
brew install python curl rsync openssh sshpass
# Note: sshpass may require special installation on macOS
```
_Other distributions have similar package names - install the equivalent packages._

### 🧰 Python Virtual Environment & Dependencies
The script automatically handles Python dependencies, but manual setup:
```bash
# Create virtual environment
python3 -m venv ~/.venv

# Activate environment
source ~/.venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -U telegram-upload requests telethon tqdm requests_toolbelt
```

## </> Quick Start & Usage
### Run Without Downloading
```bash
# Basic usage with default patterns (*.zip, *.img)
curl -sSL https://raw.githubusercontent.com/UdayKumarChunduru/FilePorter/refs/heads/main/uploader.py | python3 -

# With specific files or patterns (supports relative and absolute paths)
curl -sSL https://raw.githubusercontent.com/UdayKumarChunduru/FilePorter/refs/heads/main/uploader.py | python3 - "file1.zip" "absolutepath/to/file2.img" "./file.mkv" "../../file1.mp4" 

# Support for custom upload-manager.json path via command line argument
curl -sSL https://raw.githubusercontent.com/UdayKumarChunduru/FilePorter/refs/heads/main/uploader.py | python3 - --config "custompath/upload-manager.json" "file1.zip" "absolutepath/to/file2.img" "./file.mkv" "../../file1.mp4"
```
### 💻 Download & Run Locally
```bash
# Download the script
wget https://raw.githubusercontent.com/UdayKumarChunduru/FilePorter/main/uploader.py

# Or clone the repository
git clone https://github.com/UdayKumarChunduru/FilePorter.git
cd FilePorter

# Make executable
chmod +x uploader.py

# Run with default settings
python3 uploader.py

# Run with specific files
python3 uploader.py "file1.zip" "absolutepath/to/file2.img" "./file.mkv" "../../file1.mp4"
```

## ⚙️ Configuration
_**Note:** All toggle options support multiple truthy/falsy values._  
**Enable (True values):** `true`, `yes`, `y`, `1`  
**Disable (False values):** `false`, `no`, `n`, `0`  
**Configuration File:** `~/.config/upload-manager.json`
```bash
vim ~/.config/upload-manager.json
or
nano ~/.config/upload-manager.json
```
### JSON Configuration
```json
{
  "RCLONE_CONFIG_PATH": "/home/user/custompath/rclone.conf",
  "FILE_PATTERNS": ["*.zip", "*.img", "*.tar.gz", "*.custom"],
  "SHOW_LOG_LINKS": true,
  
  "TELEGRAM": {
    "upload": true,
    "upload_limit": 2097152000,
    "json_path": "/home/user/custompath/telegram.json",
    "session_path": "/home/user/custompath/telegram.session",
    "chat_id": "me"  // or "@channel", -1001234567890, 123456789,
    "bot_token": "token from @botfather",
    "hyperlinks": true  // true = clickable links, false = raw URLs
  },
  
  "GOFILE": {
    "upload": true,
    "access_token": "your_gofile_token",
    "use_rclone": false,
    "rclone_remote": "custom_gofile_remote"
  },
  
  "PIXELDRAIN": {
    "upload": false,
    "api_key": "your_pixeldrain_key",
    "use_rclone": false,
    "rclone_remote": "custom_pixeldrain_remote"
  },
  
  "SOURCEFORGE": {
    "upload": false,
    "username": "your_username",
    "project": "your_project",
    "password": "your_password",
    "folder": "parent/subfolder"
  },
  
  "GOOGLEDRIVE": {
    "upload": true,
    "rclone_remote": "custom_gdrive_remote"
  },
  
  "ONEDRIVE": {
    "upload": true,
    "rclone_remote": "custom_onedrive_remote"
  },
  
  "RETRIES": {
    "max_retries": 3,
    "retry_delay": 3,
    "retry_backoff": true
  }
}
```

### Environment Variables
Alternatively, configure using environment variables:
```bash
# Config paths
export UPLOAD_MANAGER_CONFIG_PATH="/home/user/custom/config.json"
export RCLONE_CONFIG_PATH="/home/user/custom/rclone.conf"
export TELEGRAM_JSON_PATH="/home/user/custom/telegram.json"
export TELEGRAM_SESSION_PATH="/home/user/custom/telegram.session"

# Service toggles
export TELEGRAM_UPLOAD=true
export TELEGRAM_UPLOAD_LIMIT=4194304000
export TELEGRAM_CHAT_ID="me"  # or "@channel", -1001234567890, 123456789
export TELEGRAM_BOT_TOKEN="123456:ABC-DEF" # bot token from @botfather
export TELEGRAM_HYPERLINKS=true # true = clickable links, false = raw URLs
export GOFILE_UPLOAD=true
export SOURCEFORGE_UPLOAD=false
export PIXELDRAIN_UPLOAD=false
export GOOGLEDRIVE_UPLOAD=true
export ONEDRIVE_UPLOAD=true

# File patterns
export FILE_PATTERNS="*.zip,*.img,*.tar.gz,*.iso"

# Behavior
export SHOW_LOG_LINKS=true

# Retry settings
export MAX_RETRIES=3
export RETRY_DELAY=3
export RETRY_BACKOFF=true

# Service credentials
export GOFILE_ACCESS_TOKEN="your_gofile_token"
export GOFILE_USE_RCLONE=false
export GOFILE_RCLONE_REMOTE="gofile_remote"

export PIXELDRAIN_API_KEY="your_pixeldrain_key"
export PIXELDRAIN_USE_RCLONE=false
export PIXELDRAIN_RCLONE_REMOTE="pixeldrain_remote"

export SOURCEFORGE_USERNAME="your_username"
export SOURCEFORGE_PROJECT="your_project"
export SOURCEFORGE_PASSWORD="your_password"
export SOURCEFORGE_FOLDER="parent/subfolder"

export GOOGLEDRIVE_RCLONE_REMOTE="gdrive_remote"
export ONEDRIVE_RCLONE_REMOTE="onedrive_remote"
```

### ⚙ Detailed Configuration
#### 🔹 Setup Telegram Configuration
Create your `~/.config/telegram-upload.json` 
```json
{"api_id": your_account_api_id, "api_hash": "your_account_api_hash"}
```
and `~/.config/telegram-upload.session` using:
```bash
telegram-upload  # Follow the prompts to authenticate with your Telegram account
```
_Telegram Upload Documentation: [click here](https://github.com/Nekmo/telegram-upload?tab=readme-ov-file#configuration)_

- **Key Features:**
  - **User Accounts:** Full 2GB/4GB file support, can send to any destination.
  - **Bot Tokens:** Alternative authentication, same file size limits as user accounts.
    - - _The `telegram-upload.session` file is not needed when using a bot token._
    - _**Destination Flexibility:** Send to channels, groups, or users._
  - **Auto-Splitting:** Files exceeding limits are automatically chunked with merge instructions.
  - Supports custom paths for json and session files

- **Hyperlinks Setting:**
  - `true`: Links appear as clickable Markdown format: `[Service Name](URL)`
  - `false`: Links appear as raw URLs for easy copying

- **Telegram Upload Limit** (`TG_UPLOAD_LIMIT`):
  - Normal Telegram Users:
    <br>Telegram enforces a **2 GB (decimal)** upload limit.
    - **Script default:** `2097152000` bytes (~1.95 GiB)(binary)
        - **Calculation:** `4000 × 512 × 1024 = 2,097,152,000 bytes`
  - Premium Telegram users:
    <br>Premium accounts support uploads up to **4 GB (decimal)** per file.
    - **Recommended value:** `4194304000` bytes (~3.91 GiB)(binary)
        - **Calculation:** `8000 × 512 × 1024 = 4,194,304,000 bytes`
  - You can also configure a custom chunk size depending on your requirements.
    <br>Examples (Set any value in bytes):
        <br>50MB → `52428800`
        <br>500MB → `524288000`
        <br>750MB → `786432000`

- **Valid chat_id formats:**
  - "me" (saved messages) - user accounts only
  - "@channel_username" (public channels/groups)
  - "-1001234567890" (private channels/groups - get /id from @MissRose_bot)
  - "123456789" (user IDs - get /id from @MissRose_bot)

Example configuration for users:
```json
{
  "TELEGRAM": {
    "upload": true,
    "upload_limit": 2097152000,
    "json_path": "/home/user/custompath/telegram.json",
    "session_path": "/home/user/custompath/telegram.session",
    "chat_id": "me"  // or "@channel", -1001234567890, 123456789,
    "bot_token": "token from @botfather",
    "hyperlinks": true  // true = clickable Markdown links, false = raw URLs
  }
}
```
_When a file exceeds the `TG_UPLOAD_LIMIT`, the script automatically splits the file into chunks, uploads each part to Telegram separately, and provides detailed merge instructions with MD5 verification._

#### 🔹 Rclone Configuration
```bash
rclone config

Current remotes:

Name                 Type
====                 ====

e) Edit existing remote
n) New remote
d) Delete remote
r) Rename remote
c) Copy remote
s) Set configuration password
q) Quit config
e/n/d/r/c/s/q> n

Enter name for new remote.
name> your_remote_name
Option Storage.
Type of storage to configure.
Choose a number from below, or type in your own value.
# (Choose your storage provider from the list of available options)
Storage>
# (Follow the prompts to authenticate with the service providers of your choice)
```
_Rclone Documentation: [click here](https://rclone.org/docs/#configure)_
- Supports custom rclone config path
```json
"RCLONE_CONFIG_PATH": "/home/user/custompath/rclone.conf"
```

#### 🔹File Patterns
- **Default:** `["*.zip", "*.img"]`
- **Format:** Array of glob patterns or a comma-separated string
- **Examples:** `["*.zip", "*.img", "*.tar.gz"]` or `"*.zip,*.img,*.tar.gz"`

### 🔧 Service Configuration
> Each service can be individually enabled/disabled. Services requiring authentication need additional configuration:

#### 🔹GoFile
- Free API available
- Premium users can use rclone for better performance
```json
{
  "GOFILE": {
    "upload": true,
    "access_token": "your_gofile_token",
    "use_rclone": false,
    "rclone_remote": "custom_gofile_remote"
  }
}
```
#### 🔹SourceForge
- Requires a pre-existing project created on SourceForge web interface
- Supports folder creation within existing project structure
  - Can create subfolders if parent folder already exists
- Uses SSH/RSYNC for secure file transfers
```json
{
  "SOURCEFORGE": {
    "upload": false,
    "username": "your_username",
    "project": "your_project",
    "password": "your_password",
    "folder": "parent/subfolder"
  }
}
```
#### 🔹PixelDrain
- Requires API key from account settings
- Supports both direct API and rclone uploads
```json
{
  "PIXELDRAIN": {
    "upload": false,
    "api_key": "your_pixeldrain_key",
    "use_rclone": false,
    "rclone_remote": "custom_pixeldrain_remote"
  }
}
```
#### 🔹Google Drive & OneDrive
- Require rclone configuration
- Use rclone config to set up remotes
```json
{
  "GOOGLEDRIVE": {
    "upload": true,
    "rclone_remote": "custom_gdrive_remote"
  },
  
  "ONEDRIVE": {
    "upload": true,
    "rclone_remote": "custom_onedrive_remote"
  }
}
```
#### 🔹Retry Settings
- `MAX_RETRIES`: Number of retry attempts (default: 3)
- `RETRY_DELAY`: Base delay between retries in seconds (default: 3)
- `RETRY_BACKOFF`: Enable exponential backoff (default: true)
  - With backoff: `Delay` = `RETRY_DELAY` × `(2^attempt_number)`
  - Without backoff: `Fixed delay` = `RETRY_DELAY` seconds
```json
{
  "RETRIES": {
    "max_retries": 3,
    "retry_delay": 3,
    "retry_backoff": true
  }
}
```
#### 🔹Privacy Setting
- `SHOW_LOG_LINKS`: Control whether download links appear in console output
- `true`: Links visible in console
- `false`: Links only sent to Telegram (if configured)
```json
{
  "SHOW_LOG_LINKS": false
}
```

## 🙏 Credits & Acknowledgments
**Core Technologies:** [Python](https://www.python.org/), [Telethon](https://github.com/LonamiWebs/Telethon), [Rclone](https://rclone.org/), [Requests](https://docs.python-requests.org/), [TQDM](https://github.com/tqdm/tqdm)  
**Cloud Services:** [Telegram](https://telegram.org/), [GoFile](https://gofile.io/), [SourceForge](https://sourceforge.net/), [PixelDrain](https://pixeldrain.com/), [Google Drive](https://drive.google.com/), [OneDrive](https://office.com/)  
**Python Packages:** [requests-toolbelt](https://github.com/requests/toolbelt), [telegram-upload](https://github.com/Nekmo/telegram-upload)  
*Thanks to all service providers for their APIs and the open-source community for their contributions.*

## 🪪 License
This project is open source and licensed under the [MIT License](LICENSE).

## 🧑‍💻 Contributing
- Pull requests are welcome!
- Fork the repo
- Create a feature branch
- Submit a PR with a clear description of the changes

## 💬 Support
For issues and questions:
- Check the troubleshooting section
- Review the configuration examples above
- Ensure all dependencies are properly installed
> ⚠️ **Important:** Make sure you comply with each platform’s terms of service. Only upload files you have the legal right to share.

## 🧯 Troubleshooting
**Common Issues:**
  - **Command Not Found**: Ensure `rclone`, Python packages are installed
  - **Telegram Authentication**: Delete session file and re-authenticate or check bot token
  - **Permission Errors**: Check file permissions and custom path accessibility
  - **Rclone Config Issues**: Verify `RCLONE_CONFIG_PATH` and remote configurations
  - **Upload Failures**: Check network, API keys, and increase `MAX_RETRIES` if needed

**Telegram Specific:**
  - **Bot Token Issues**: Ensure bot has message sending permissions in target chat
  - **Chat ID Problems**: Verify ID format and bot membership in groups/channels  
  - **Hyperlinks Not Working**: Check Markdown formatting is enabled in your Telegram client
  - **File Size Limits**: Premium accounts support larger files (4GB vs 2GB)

**Configuration:**
  - **Custom Paths**: Use absolute paths and ensure files exist
  - **JSON Syntax**: Validate JSON structure for configuration files
  - **Environment Variables**: Check variable names and values match expected formats
