#!/usr/bin/env python3
"""Configure Docker storage and start the PC-Free Windows container."""

import getpass
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DOCKER_CONFIG = Path("/etc/docker/daemon.json")
DOCKER_DATA = "/tmp/docker-data"
COMPOSE_FILE = ROOT / "windows10.yml"
ENV_FILE = ROOT / ".env"
RESUME_MARKER = Path.home() / ".pc-free-setup-pending"
BASHRC_HOOK_MARKER = "# >>> PC-Free one-time setup after Codespace restart >>>"

COMPOSE_YAML = """services:
  windows:
    image: dockurr/windows
    container_name: windows
    environment:
      VERSION: "10"
      USERNAME: ${WINDOWS_USERNAME}
      PASSWORD: ${WINDOWS_PASSWORD}
      RAM_SIZE: "10G"
      CPU_CORES: "4"
    cap_add:
      - NET_ADMIN
    ports:
      - "8006:8006"
      - "3389:3389/tcp"
    volumes:
      - /tmp/docker-data:/mnt/disco1
      - windows-data:/mnt/windows-data
    devices:
      - "/dev/kvm:/dev/kvm"
      - "/dev/net/tun:/dev/net/tun"
    stop_grace_period: 2m
    restart: always

volumes:
  windows-data:
"""


def run(command, **kwargs):
    return subprocess.run(command, check=True, text=True, **kwargs)


def schedule_resume_after_restart():
    bashrc = Path.home() / ".bashrc"
    marker_path = shlex.quote(str(RESUME_MARKER))
    root_path = shlex.quote(str(ROOT))
    docker_data_path = shlex.quote(DOCKER_DATA)
    hook = f"""{BASHRC_HOOK_MARKER}
if [ -f {marker_path} ] \\
    && [ "$(docker info --format '{{{{.DockerRootDir}}}}' 2>/dev/null)" = {docker_data_path} ] \\
    && rm -f -- {marker_path}; then
    (cd {root_path} && python3 setup-pc-free.py --after-restart)
fi
# <<< PC-Free one-time setup after Codespace restart <<<
"""

    try:
        existing = bashrc.read_text(encoding="utf-8") if bashrc.exists() else ""
        if BASHRC_HOOK_MARKER not in existing:
            with bashrc.open("a", encoding="utf-8") as file:
                if existing and not existing.endswith("\n"):
                    file.write("\n")
                file.write("\n" + hook)
        RESUME_MARKER.touch()
    except OSError as error:
        print(f"Không thể lên lịch tự chạy lại sau khi khởi động: {error}")
        return False
    return True


def configure_docker_storage(after_restart=False):
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.DockerRootDir}}"],
            check=True,
            capture_output=True,
            text=True,
        )
        current_root = result.stdout.strip()
    except FileNotFoundError:
        print("Không tìm thấy Docker. Hãy mở GitHub Codespace có Docker rồi chạy lại.")
        return False
    except subprocess.CalledProcessError as error:
        print("Không thể kết nối Docker:")
        print(error.stderr.strip())
        return False

    if current_root == DOCKER_DATA:
        print(f"Docker đang dùng thư mục dữ liệu {DOCKER_DATA}.")
        return True

    print(f"Docker hiện dùng {current_root or '(không xác định)'}.")
    print(f"Cần chuyển Docker sang {DOCKER_DATA} để tận dụng dung lượng /tmp.")
    if after_restart:
        print("Docker vẫn chưa dùng thư mục dữ liệu mới sau khi khởi động lại.")
        print("Kiểm tra cấu hình Docker và chạy lại script thủ công.")
        return False
    if shutil.disk_usage("/tmp").free < 10 * 1024**3:
        print("Dung lượng trống tại /tmp dưới 10 GB; dừng để tránh thiếu dung lượng.")
        return False

    try:
        existing = DOCKER_CONFIG.read_text(encoding="utf-8")
    except FileNotFoundError:
        existing = "{}"
    except PermissionError:
        try:
            existing = subprocess.run(
                ["sudo", "cat", str(DOCKER_CONFIG)],
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout
        except subprocess.CalledProcessError as error:
            print("Không đọc được cấu hình Docker hiện tại:")
            print(error.stderr.strip())
            return False

    try:
        config = json.loads(existing)
    except json.JSONDecodeError as error:
        print(f"{DOCKER_CONFIG} không phải JSON hợp lệ: {error}")
        return False

    if not isinstance(config, dict):
        print(f"{DOCKER_CONFIG} phải chứa một đối tượng JSON.")
        return False
    config["data-root"] = DOCKER_DATA
    content = json.dumps(config, indent=2) + "\n"

    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as temp:
        temp.write(content)
        temp_path = Path(temp.name)

    try:
        run(["sudo", "mkdir", "-p", str(DOCKER_CONFIG.parent)])
        if DOCKER_CONFIG.exists():
            backup = DOCKER_CONFIG.with_name(
                f"daemon.json.bak.{datetime.now():%Y%m%d%H%M%S%f}"
            )
            run(["sudo", "cp", "-p", str(DOCKER_CONFIG), str(backup)])
            print(f"Đã sao lưu cấu hình cũ tại {backup}.")
        run(["sudo", "install", "-m", "0644", str(temp_path), str(DOCKER_CONFIG)])
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        print("Không thể cập nhật cấu hình Docker. Kiểm tra quyền sudo và thử lại.")
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr.strip())
        return False
    finally:
        temp_path.unlink(missing_ok=True)

    print("\nĐã cập nhật cấu hình Docker.")
    if not schedule_resume_after_restart():
        print("Hãy khởi động lại Codespace, sau đó chạy lại:")
        print("  python3 setup-pc-free.py")
        return False
    print("Hãy khởi động lại Codespace.")
    print("Khi Terminal Bash mở lại, script sẽ tự chạy tiếp một lần.")
    return False


def ensure_compose_file():
    if COMPOSE_FILE.exists():
        print(f"Đang dùng tệp cấu hình hiện có: {COMPOSE_FILE.name}")
        return
    COMPOSE_FILE.write_text(COMPOSE_YAML, encoding="utf-8")
    print(f"Đã tạo {COMPOSE_FILE.name}.")


def quote_env_value(value):
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def ensure_env_file():
    if ENV_FILE.exists():
        keys = {
            line.split("=", 1)[0].strip()
            for line in ENV_FILE.read_text(encoding="utf-8").splitlines()
            if "=" in line and not line.lstrip().startswith("#")
        }
        missing = {"WINDOWS_USERNAME", "WINDOWS_PASSWORD"} - keys
        if missing:
            print(f".env thiếu các biến: {', '.join(sorted(missing))}")
            print("Hãy bổ sung chúng vào .env rồi chạy lại script.")
            return False
        print("Đang dùng thông tin đăng nhập trong .env hiện có.")
    else:
        username = input("Tên đăng nhập Windows [DockerUser]: ").strip() or "DockerUser"
        password = getpass.getpass("Mật khẩu Windows (không để trống): ")
        if not password:
            print("Mật khẩu không được để trống.")
            return False
        content = (
            f"WINDOWS_USERNAME={quote_env_value(username)}\n"
            f"WINDOWS_PASSWORD={quote_env_value(password)}\n"
        )
        descriptor = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(content)
        print("Đã tạo .env với quyền truy cập chỉ dành cho chủ sở hữu.")

    ENV_FILE.chmod(0o600)
    gitignore = ROOT / ".gitignore"
    entries = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.exists() else []
    if ".env" not in entries:
        with gitignore.open("a", encoding="utf-8") as file:
            if entries and gitignore.read_text(encoding="utf-8")[-1:] != "\n":
                file.write("\n")
            file.write(".env\n")
    return True


def detect_compose():
    for command in (["docker", "compose"], ["docker-compose"]):
        try:
            subprocess.run(
                command + ["version"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return command
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue
    print("Không tìm thấy Docker Compose (docker compose hoặc docker-compose).")
    return None


def main(after_restart=False):
    os.chdir(ROOT)
    if not configure_docker_storage(after_restart=after_restart):
        return 1

    ensure_compose_file()
    if not ensure_env_file():
        return 1

    compose = detect_compose()
    if compose is None:
        return 1

    print("Đang khởi tạo Windows, lần đầu có thể mất vài phút...")
    try:
        run(compose + ["-f", COMPOSE_FILE.name, "up", "-d"])
    except subprocess.CalledProcessError as error:
        print(f"Khởi tạo thất bại (mã thoát {error.returncode}).")
        return error.returncode or 1

    print("\nWindows đã khởi động.")
    print("Mở tab Ports trong Codespace và truy cập cổng 8006.")
    print("Xem nhật ký bằng: docker logs -f windows")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--after-restart"]):
        print("Cách dùng: python3 setup-pc-free.py [--after-restart]")
        sys.exit(2)
    sys.exit(main(after_restart=sys.argv[1:] == ["--after-restart"]))
