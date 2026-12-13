"""Exercise the installed SDK parser with synthetic iRacing session blocks."""

from types import SimpleNamespace
from unittest.mock import Mock

import irsdk
import pytest

from core.telemetry_processor import TelemetryProcessor


class SessionSDK(irsdk.IRSDK):
    """Supply the live session number without a Windows telemetry buffer."""

    def __getitem__(self, key):
        if key == "SessionNum":
            return 0
        return super().__getitem__(key)


@pytest.mark.parametrize(
    "encoding, marker, name, initials, expected",
    [
        ("utf-8", " Encoding: UTF8\n", '"李 García: #7"', '""', "李 García: #7"),
        ("cp1252", "", "René Müller: #7", "RM", "René Müller: #7"),
    ],
)
def test_session_formats(encoding, marker, name, initials, expected):
    block = (
        "---\nWeekendInfo:\n"
        f"{marker} SessionID: 42\n\n"
        "SessionInfo:\n Sessions:\n - SessionType: Race\n\n"
        "DriverInfo:\n Drivers:\n - CarIdx: 3\n"
        f"   UserName: {name}\n"
        f"   Initials: {initials}\n\n"
        "...\n"
    ).encode(encoding)
    sdk = SessionSDK()
    sdk._shared_mem = block
    sdk._header = SimpleNamespace(
        num_vars=0, session_info_offset=0, session_info_len=len(block), session_info_update=1
    )
    sdk.is_initialized = True
    processor = TelemetryProcessor(
        ir=sdk, division_manager=Mock(), race_state_tracker=Mock(),
        gap_calculator=Mock(), position_calculator=Mock(),
    )

    result = processor._get_session_info()
    assert result is not None
    drivers, session, is_race = result
    assert drivers[3]["UserName"] == expected
    assert drivers[3]["Initials"] == initials.strip('"')
    assert session["session_id"] == 42
    assert is_race
