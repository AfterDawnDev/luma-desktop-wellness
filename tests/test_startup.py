from unittest import TestCase

from luma_desktop.platform.windows_startup import RUN_KEY, StartupEntry, startup_command


class FakeRegistry:
    """In-memory replacement for the per-user Run key."""

    def __init__(self) -> None:
        self.values = {}
        self.denied = False

    def read(self, key, name):
        return self.values.get((key, name))

    def write(self, key, name, value):
        if self.denied:
            raise PermissionError("Access is denied")
        self.values[(key, name)] = value

    def delete(self, key, name):
        if self.denied:
            raise PermissionError("Access is denied")
        self.values.pop((key, name), None)


class StartupEntryTests(TestCase):
    def setUp(self):
        self.registry = FakeRegistry()
        self.entry = StartupEntry(
            self.registry, command='"C:\\Program Files\\Luma\\Luma.exe"',
        )

    def test_enabling_writes_the_command_and_disabling_removes_it(self):
        self.assertFalse(self.entry.is_enabled())
        self.entry.set_enabled(True)
        self.assertTrue(self.entry.is_enabled())
        self.assertTrue(self.entry.is_current())
        self.assertEqual(
            self.registry.values[(RUN_KEY, "Luma")], '"C:\\Program Files\\Luma\\Luma.exe"',
        )
        self.entry.set_enabled(False)
        self.assertFalse(self.entry.is_enabled())
        self.assertEqual(self.registry.values, {})

    def test_disabling_an_absent_entry_does_not_touch_the_registry(self):
        self.entry.set_enabled(False)
        self.assertEqual(self.registry.values, {})

    def test_a_stale_installation_path_is_rewritten(self):
        self.registry.write(RUN_KEY, "Luma", '"C:\\Old\\Luma.exe"')
        self.assertFalse(self.entry.is_current())
        self.entry.set_enabled(True)
        self.assertTrue(self.entry.is_current())

    def test_a_denied_write_is_reported_without_creating_the_entry(self):
        self.registry.denied = True
        with self.assertRaises(PermissionError):
            self.entry.set_enabled(True)
        self.assertFalse(self.entry.is_enabled())

    def test_the_unfrozen_command_launches_the_module(self):
        command = startup_command()
        self.assertTrue(command.startswith('"'))
        self.assertIn("-m luma_desktop", command)
