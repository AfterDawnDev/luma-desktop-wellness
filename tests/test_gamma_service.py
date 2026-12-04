from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from luma_desktop.display.gamma import GammaService, Monitor, warmer
from luma_desktop.display.sun import solar_events, solar_kelvin
from luma_desktop.platform.windows_display import WindowsGammaBackend


BASELINE = tuple(value * 257 for value in range(256)) * 3
SECOND_RAMP = tuple(round((value / 255) ** 1.1 * 65535) for value in range(256)) * 3
FIRST = Monitor("first-id", "DISPLAY1", "Laptop")
SECOND = Monitor("second-id", "DISPLAY2", "External")


class FakeGamma:
    def __init__(self, journal):
        self.journal = journal
        self.connected = [FIRST, SECOND]
        self.curves = {FIRST.identity: BASELINE, SECOND.identity: SECOND_RAMP}
        self.writes = []
        self.ignore = False

    def monitors(self):
        return self.connected

    def read(self, monitor):
        return self.curves[monitor.identity]

    def write(self, monitor, ramp):
        if not self.journal.is_file():
            raise AssertionError("Recovery data must be on disk before a device write")
        self.writes.append((monitor, ramp))
        if not self.ignore:
            self.curves[monitor.identity] = ramp


class GammaServiceTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.journal = Path(directory.name) / "recovery" / "display-session.json"
        self.backend = FakeGamma(self.journal)
        self.service = GammaService(self.backend, self.journal)

    def test_applies_and_restores_each_monitors_original_ramp(self):
        self.assertEqual(self.service.apply(4500).applied, 2)
        self.assertEqual(self.backend.read(FIRST), warmer(BASELINE, 4500))
        self.assertEqual(self.backend.read(SECOND), warmer(SECOND_RAMP, 4500))
        self.assertFalse(self.service.restore().recovery_pending)
        self.assertEqual(self.backend.read(FIRST), BASELINE)
        self.assertEqual(self.backend.read(SECOND), SECOND_RAMP)
        self.assertFalse(self.journal.exists())

    def test_restart_waits_for_explicit_recovery_before_writing(self):
        self.service.apply(4500)
        restarted = GammaService(self.backend, self.journal)
        writes = self.backend.writes.copy()
        self.assertTrue(restarted.apply(3500).recovery_pending)
        self.assertTrue(restarted.restore().recovery_pending)
        self.assertEqual(self.backend.writes, writes)
        self.assertFalse(restarted.restore(explicit=True).recovery_pending)
        self.assertEqual(self.backend.read(FIRST), BASELINE)

    def test_hdr_or_unknown_output_never_receives_gamma_writes(self):
        self.backend.connected = [
            Monitor(FIRST.identity, FIRST.source, FIRST.label, "HDR"),
            Monitor(SECOND.identity, SECOND.source, SECOND.label, "Unknown color state"),
        ]
        result = self.service.apply(3500)
        self.assertTrue(result.blocked)
        self.assertEqual(result.applied, 0)
        self.assertEqual(self.backend.writes, [])
        self.assertFalse(self.journal.exists())

    def test_cannot_modify_displays_that_share_a_mirrored_source(self):
        self.backend.connected = [FIRST, Monitor(SECOND.identity, FIRST.source, SECOND.label)]
        result = self.service.apply(4500)
        self.assertTrue(result.blocked)
        self.assertIn("镜像", result.message)
        self.assertEqual(self.backend.writes, [])

    def test_display_inspection_only_reads_device_capability(self):
        self.backend.connected = [
            FIRST, Monitor(SECOND.identity, SECOND.source, SECOND.label, "HDR"),
        ]
        status = self.service.inspect()
        self.assertIn(FIRST.label, status.message)
        self.assertIn("HDR", status.message)
        self.assertEqual(self.backend.writes, [])
        self.assertFalse(self.journal.exists())

    def test_driver_that_silently_ignores_write_is_detected(self):
        self.backend.ignore = True
        result = self.service.apply(4500)
        self.assertTrue(result.blocked)
        self.assertEqual(result.applied, 0)
        self.assertIn("驱动未应用", result.message)
        self.assertEqual(self.backend.read(FIRST), BASELINE)
        self.assertFalse(self.journal.exists())

    def test_rejected_middle_temperature_holds_the_previous_ramp_and_next_target_still_works(self):
        self.service.apply(3500)
        self.backend.ignore = True
        result = self.service.apply(4500)
        self.assertFalse(result.blocked)
        self.assertEqual(result.verified_kelvins, (3500, 3500))
        self.assertIn("继续使用 3500 K", result.message)
        self.assertEqual(self.backend.read(FIRST), warmer(BASELINE, 3500))
        self.assertTrue(self.journal.exists())

        self.backend.ignore = False
        self.assertEqual(self.service.apply(5000).verified_kelvins, (5000, 5000))
        self.assertEqual(self.backend.read(FIRST), warmer(BASELINE, 5000))
        self.assertFalse(self.service.restore().recovery_pending)
        self.assertEqual(self.backend.read(FIRST), BASELINE)

    def test_warming_ramps_are_monotonic_across_the_user_range(self):
        prior = warmer(SECOND_RAMP, 3500)
        for kelvin in range(3550, 6501, 50):
            current = warmer(SECOND_RAMP, kelvin)
            self.assertTrue(all(a <= b for a, b in zip(prior, current, strict=True)), kelvin)
            self.assertEqual(current[:256], SECOND_RAMP[:256])
            prior = current
        self.assertEqual(prior, SECOND_RAMP)

    def test_external_change_is_preserved_when_apply_or_restore_retried(self):
        self.service.apply(4500)
        external = warmer(BASELINE, 2500)
        self.backend.curves[FIRST.identity] = external
        writes_before = self.backend.writes.copy()

        result = self.service.apply(5500)
        self.assertTrue(result.blocked)
        self.assertTrue(self.service.restore().recovery_pending)
        self.assertEqual(self.backend.read(FIRST), external)
        self.assertEqual(self.backend.read(SECOND), SECOND_RAMP)
        self.assertFalse(any(monitor == FIRST for monitor, _ in self.backend.writes[len(writes_before):]))
        self.assertTrue(self.journal.exists())

    def test_missing_monitor_remains_in_journal_until_reconnected(self):
        self.service.apply(4500)
        self.backend.connected = [FIRST]
        self.assertTrue(self.service.restore().recovery_pending)
        self.assertEqual(self.backend.read(FIRST), BASELINE)
        self.assertTrue(self.journal.exists())

        self.backend.connected = [FIRST, SECOND]
        self.assertFalse(self.service.restore(explicit=True).recovery_pending)
        self.assertEqual(self.backend.read(SECOND), SECOND_RAMP)
        self.assertFalse(self.journal.exists())

    def test_corrupt_recovery_file_blocks_new_effects_and_is_preserved(self):
        self.journal.parent.mkdir()
        contents = b"{broken"
        self.journal.write_bytes(contents)
        service = GammaService(self.backend, self.journal)
        self.assertTrue(service.apply(4500).blocked)
        self.assertTrue(service.restore(explicit=True).blocked)
        self.assertEqual(self.backend.writes, [])
        self.assertEqual(self.journal.read_bytes(), contents)


class WindowsGammaGuardTests(TestCase):
    def test_stale_display_source_never_reaches_native_write(self):
        backend = SimpleNamespace(
            monitors=lambda: [Monitor("new-device", FIRST.source, "New screen")],
            _gamma=Mock(),
            _set_gamma=Mock(),
        )
        with self.assertRaises(OSError):
            WindowsGammaBackend.write(backend, FIRST, BASELINE)
        backend._gamma.assert_not_called()


class SolarTests(TestCase):
    def test_solar_events_use_the_correct_local_date_east_of_greenwich(self):
        day = date(2026, 11, 30)
        local = timezone(timedelta(hours=8))
        events = solar_events(day, 39.9, 116.4)
        self.assertIsNotNone(events)
        sunrise, sunset = (event.astimezone(local) for event in events)
        self.assertEqual(sunrise.date(), day)
        self.assertEqual(sunset.date(), day)
        self.assertTrue(time(6, 50) < sunrise.time() < time(7, 40))
        self.assertTrue(time(16, 20) < sunset.time() < time(17, 10))
        self.assertEqual(solar_kelvin(datetime.combine(day, time(12), local), 39.9, 116.4), 6500)
        self.assertEqual(solar_kelvin(sunset, 39.9, 116.4), 4500)
        self.assertEqual(solar_kelvin(datetime.combine(day, time(22), local), 39.9, 116.4), 3500)

    def test_polar_night_has_no_estimated_events(self):
        self.assertIsNone(solar_events(date(2026, 12, 21), 89, 0))
