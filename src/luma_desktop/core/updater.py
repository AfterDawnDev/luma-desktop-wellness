"""Check GitHub releases and hand a verified installer to Windows."""

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from luma_desktop import __version__

REPOSITORY = "AfterDawnDev/luma-desktop-wellness"
LATEST_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
USER_AGENT = "Luma-Desktop-Wellness"
SETUP_PATTERN = re.compile(r"^Luma-.+-Setup-x64\.exe$")
CHECKSUMS_NAME = "SHA256SUMS.txt"
TIMEOUT = 15


class UpdateError(Exception):
    """The update cannot continue; the message is shown to the user."""


@dataclass(frozen=True)
class Release:
    tag: str
    version: tuple[int, ...]
    setup_url: str
    checksums_url: str | None

    @property
    def label(self) -> str:
        return ".".join(str(part) for part in self.version)


def parse_version(text: str) -> tuple[int, ...]:
    """Turns `v1.2.0` into `(1, 2, 0)`; raises UpdateError on anything else."""
    cleaned = text.strip().lower()
    if cleaned.startswith("v"):
        cleaned = cleaned[1:]
    parts = cleaned.split(".")
    if not parts or len(parts) > 4 or any(not part.isdigit() for part in parts):
        raise UpdateError(f"无法识别版本号：{text}")
    return tuple(int(part) for part in parts)


def current_version() -> tuple[int, ...]:
    return parse_version(__version__)


def is_newer(remote: tuple[int, ...], current: tuple[int, ...]) -> bool:
    width = max(len(remote), len(current))
    padded_remote = remote + (0,) * (width - len(remote))
    padded_current = current + (0,) * (width - len(current))
    return padded_remote > padded_current


def _read(url: str, opener=urlopen) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    try:
        with opener(request, timeout=TIMEOUT) as response:
            return response.read()
    except HTTPError as error:
        if error.code == 404:
            raise UpdateError("找不到发布信息，可能还没有发布版本。") from error
        raise UpdateError(f"服务器返回了 {error.code}，稍后再试。") from error
    except (URLError, OSError, TimeoutError) as error:
        raise UpdateError("无法连接 GitHub，请检查网络后重试。") from error


def latest_release(opener=urlopen, current: tuple[int, ...] | None = None) -> Release | None:
    """Returns the newest release, or None when the installed version is current."""
    payload = json.loads(_read(LATEST_URL, opener).decode("utf-8"))
    tag = payload.get("tag_name")
    if not isinstance(tag, str):
        raise UpdateError("发布信息缺少版本号。")
    version = parse_version(tag)
    assets = payload.get("assets") or []
    setup_url = None
    checksums_url = None
    for asset in assets:
        name = asset.get("name") or ""
        url = asset.get("browser_download_url")
        if not isinstance(url, str):
            continue
        if SETUP_PATTERN.match(name):
            setup_url = url
        elif name == CHECKSUMS_NAME:
            checksums_url = url
    if setup_url is None:
        raise UpdateError("这个版本没有提供安装包。")
    release = Release(tag, version, setup_url, checksums_url)
    if current is not None and not is_newer(version, current):
        return None
    return release


def expected_digest(checksums: str, filename: str) -> str:
    """Finds the SHA256 line for `filename` inside a SHA256SUMS.txt body."""
    for line in checksums.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == filename:
            digest = parts[0].lower()
            if len(digest) == 64 and all(char in "0123456789abcdef" for char in digest):
                return digest
    raise UpdateError("校验文件里没有这个安装包的记录。")


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path, opener=urlopen) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=TIMEOUT) as response, partial.open("wb") as handle:
            for block in iter(lambda: response.read(1 << 20), b""):
                handle.write(block)
    except (URLError, OSError, TimeoutError) as error:
        partial.unlink(missing_ok=True)
        raise UpdateError("下载安装包失败，请检查网络后重试。") from error
    partial.replace(destination)
    return destination


def install_directory() -> Path | None:
    """Where the running copy lives, or None when running from source."""
    if not getattr(sys, "frozen", False):
        return None
    return Path(sys.executable).parent


def apply_script(setup: Path, install_dir: Path | None) -> str:
    """Waits for Luma to exit, installs silently, and reopens the wizard on failure."""
    # NSIS reads /D from the raw command line: last argument, never quoted.
    target = f" /D={install_dir}" if install_dir else ""
    return (
        "@echo off\r\n"
        ":wait\r\n"
        'tasklist /FI "IMAGENAME eq Luma.exe" 2>nul | find /I "Luma.exe" >nul\r\n'
        "if not errorlevel 1 (\r\n"
        "  ping -n 2 127.0.0.1 >nul\r\n"
        "  goto wait\r\n"
        ")\r\n"
        f'"{setup}" /S{target}\r\n'
        "if errorlevel 1 (\r\n"
        f'  "{setup}"\r\n'
        ")\r\n"
        'del "%~f0" >nul 2>&1\r\n'
    )


def launch_installer(setup: Path, install_dir: Path | None, directory: Path) -> Path:
    """Starts the detached helper and returns the script path (kept for diagnostics)."""
    script = directory / "apply-update.cmd"
    script.write_text(apply_script(setup, install_dir), encoding="utf-8", newline="")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(["cmd", "/c", str(script)], creationflags=flags, close_fds=True)
    return script


class Updater:
    """Downloads and verifies a release; the caller decides when to quit."""

    def __init__(self, directory: Path, *, opener=urlopen,
                 current: tuple[int, ...] | None = None) -> None:
        self.directory = directory
        self._opener = opener
        self.current = current if current is not None else current_version()

    def check(self) -> Release | None:
        return latest_release(self._opener, self.current)

    def prepare(self, release: Release) -> Path:
        """Downloads the setup, verifies it, and returns the local path."""
        folder = self.directory / f"v{release.label}"
        setup_name = release.setup_url.rsplit("/", 1)[-1]
        setup = download(release.setup_url, folder / setup_name, self._opener)
        if release.checksums_url is None:
            raise UpdateError("这个版本没有提供校验文件，已停止更新。")
        checksums = _read(release.checksums_url, self._opener).decode("utf-8", errors="replace")
        expected = expected_digest(checksums, setup_name)
        actual = file_digest(setup)
        if actual != expected:
            setup.unlink(missing_ok=True)
            raise UpdateError("安装包校验失败，已删除下载内容。")
        return setup
