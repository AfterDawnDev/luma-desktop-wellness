import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.error import URLError

from luma_desktop import __version__
from luma_desktop.core.updater import (
    CHECKSUMS_NAME, LATEST_URL, UpdateError, Updater, apply_script, expected_digest, is_newer,
    latest_release, parse_version,
)

SETUP = "Luma-1.2.0-Setup-x64.exe"
SETUP_URL = f"https://example.invalid/{SETUP}"
SUMS_URL = "https://example.invalid/SHA256SUMS.txt"
PAYLOAD = b"installer-bytes"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


def latest_url() -> str:
    return LATEST_URL


class FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self._sent = False

    def read(self, size: int = -1) -> bytes:
        if self._sent:
            return b""
        self._sent = True
        return self._payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args) -> bool:
        return False


def opener_for(mapping: dict) -> callable:
    def opener(request, timeout=None):
        url = request.full_url if hasattr(request, "full_url") else request
        if url not in mapping:
            raise URLError(f"no route to {url}")
        return FakeResponse(mapping[url])

    return opener


def release_json(version: str = "v1.2.0", assets: list | None = None) -> bytes:
    if assets is None:
        assets = [
            {"name": SETUP, "browser_download_url": SETUP_URL},
            {"name": CHECKSUMS_NAME, "browser_download_url": SUMS_URL},
        ]
    return json.dumps({"tag_name": version, "assets": assets}).encode("utf-8")


class VersionTests(TestCase):
    def test_parse_version_accepts_tags_and_plain_numbers(self):
        self.assertEqual(parse_version("v1.2.0"), (1, 2, 0))
        self.assertEqual(parse_version("1.2"), (1, 2))
        self.assertEqual(parse_version("  V2 "), (2,))

    def test_parse_version_rejects_garbage(self):
        for value in ("", "v", "1.2.x", "1..2", "1.2.3.4.5"):
            with self.subTest(value=value):
                with self.assertRaises(UpdateError):
                    parse_version(value)

    def test_is_newer_pads_short_versions(self):
        self.assertTrue(is_newer((1, 2), (1, 1, 9)))
        self.assertTrue(is_newer((1, 10), (1, 9)))
        self.assertFalse(is_newer((1, 2, 0), (1, 2)))
        self.assertFalse(is_newer((1, 1, 9), (1, 2)))

    def test_declared_version_matches_pyproject(self):
        import tomllib

        project = tomllib.loads(
            (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"),
        )
        self.assertEqual(project["project"]["version"], __version__)


class ReleaseTests(TestCase):
    def test_latest_release_reads_the_setup_and_checksums(self):
        opener = opener_for({latest_url(): release_json()})
        release = latest_release(opener, current=(1, 1, 0))
        self.assertIsNotNone(release)
        self.assertEqual(release.version, (1, 2, 0))
        self.assertEqual(release.setup_url, SETUP_URL)
        self.assertEqual(release.checksums_url, SUMS_URL)

    def test_latest_release_returns_none_when_already_current(self):
        opener = opener_for({latest_url(): release_json()})
        self.assertIsNone(latest_release(opener, current=(1, 2, 0)))

    def test_latest_release_requires_a_setup_asset(self):
        assets = [{"name": CHECKSUMS_NAME, "browser_download_url": SUMS_URL}]
        opener = opener_for({latest_url(): release_json(assets=assets)})
        with self.assertRaises(UpdateError):
            latest_release(opener, current=(1, 1, 0))

    def test_network_failure_is_reported_in_chinese(self):
        opener = opener_for({})
        with self.assertRaises(UpdateError) as caught:
            latest_release(opener, current=(1, 1, 0))
        self.assertIn("GitHub", str(caught.exception))


class DownloadTests(TestCase):
    def make_release(self):
        from luma_desktop.core.updater import Release

        return Release("v1.2.0", (1, 2, 0), SETUP_URL, SUMS_URL)

    def test_prepare_downloads_and_verifies(self):
        sums = f"{DIGEST}  {SETUP}\n".encode()
        opener = opener_for({SETUP_URL: PAYLOAD, SUMS_URL: sums})
        with TemporaryDirectory() as directory:
            updater = Updater(Path(directory), opener=opener, current=(1, 1, 0))
            setup = updater.prepare(self.make_release())
            self.assertTrue(setup.exists())
            self.assertEqual(setup.read_bytes(), PAYLOAD)
            self.assertEqual(setup.name, SETUP)

    def test_prepare_deletes_a_mismatched_download(self):
        sums = f"{'0' * 64}  {SETUP}\n".encode()
        opener = opener_for({SETUP_URL: PAYLOAD, SUMS_URL: sums})
        with TemporaryDirectory() as directory:
            updater = Updater(Path(directory), opener=opener, current=(1, 1, 0))
            with self.assertRaises(UpdateError):
                updater.prepare(self.make_release())
            self.assertEqual(list(Path(directory).rglob("*.exe")), [])

    def test_expected_digest_ignores_other_lines(self):
        body = f"abc  other.exe\n{DIGEST}  *{SETUP}\n"
        self.assertEqual(expected_digest(body, SETUP), DIGEST)

    def test_expected_digest_rejects_a_missing_entry(self):
        with self.assertRaises(UpdateError):
            expected_digest("deadbeef  other.exe\n", SETUP)


class ApplyScriptTests(TestCase):
    def test_script_waits_for_luma_then_installs_silently(self):
        script = apply_script(Path(r"C:\updates\Luma-1.2.0-Setup-x64.exe"), Path(r"C:\Apps\luma-desktop-wellness"))
        self.assertIn(":wait", script)
        self.assertIn('IMAGENAME eq Luma.exe', script)
        self.assertIn('/S /D=C:\\Apps\\luma-desktop-wellness', script)
        self.assertNotIn('"/D=', script)

    def test_script_omits_the_target_when_the_directory_is_unknown(self):
        script = apply_script(Path(r"C:\updates\Luma-1.2.0-Setup-x64.exe"), None)
        self.assertIn("/S\r\n", script)
        self.assertNotIn("/D=", script)

    def test_script_reopens_the_wizard_when_the_silent_install_fails(self):
        setup = Path(r"C:\updates\Luma-1.2.0-Setup-x64.exe")
        script = apply_script(setup, None)
        self.assertIn("if errorlevel 1", script)
        self.assertEqual(script.count('"C:\\updates\\Luma-1.2.0-Setup-x64.exe"'), 2)
