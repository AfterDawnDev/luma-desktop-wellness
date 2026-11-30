# Handoff

Phase 3 has started from `ce5b5c3`. Use the existing Qt virtual environment. Test with no displayed windows, with temporary data, fake clocks and fake displays.

The Phase 3 >100-line scope was sent for user confirmation. `reminders/policy.py` defines the verified defaults and handles work hours spanning midnight. Read responses before starting scheduler, UI, SQLite or display implementation.

Begin with reminders and save display effects only after they have been read back successfully. For Gamma documentation see Microsoft Learn's SetDeviceGammaRamp and GetDeviceGammaRamp references.
