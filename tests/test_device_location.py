"""Location adapter tests use fakes only: no permission prompt or GPS access."""
import datetime as dt
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app/src/main/python'))
import device_location as location


class DeviceLocationTests(unittest.TestCase):
    def gps(self, messages, cancel=None):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.recv.side_effect = [b''.join(json.dumps(x).encode()+b'\n' for x in messages), b'']
        return connection

    def test_fresh_fix_uses_only_loopback(self):
        fix = {'class':'TPV', 'mode':2, 'lat':35.4, 'lon':-84.6,
               'time':dt.datetime.now(dt.timezone.utc).isoformat()}
        connection = self.gps([{'class':'VERSION'}, fix])
        with patch.object(location.sys,'platform','linux'), patch.object(location.socket,'create_connection',return_value=connection) as connect:
            self.assertEqual(location.locate(), (35.4,-84.6))
        connect.assert_called_once_with(('127.0.0.1',2947), timeout=3)
        connection.__exit__.assert_called_once()

    def test_stale_invalid_and_missing_fixes_not_used(self):
        for fix in [
            {'class':'TPV','mode':2,'lat':35,'lon':-84,'time':'2001-01-01T00:00:00Z'},
            {'class':'TPV','mode':1,'lat':35,'lon':-84,'time':dt.datetime.now(dt.timezone.utc).isoformat()},
            {'class':'TPV','mode':2,'lat':95,'lon':-84,'time':dt.datetime.now(dt.timezone.utc).isoformat()},
            {'class':'TPV','mode':2,'lat':35,'lon':-84}]:
            connection=self.gps([fix])
            with patch.object(location.sys,'platform','linux'), patch.object(location.socket,'create_connection',return_value=connection):
                with self.assertRaises(ValueError): location.locate()
            connection.__exit__.assert_called_once()

    def test_unavailable_gps_has_manual_fallback_message(self):
        with patch.object(location.sys,'platform','linux'), patch.object(location.socket,'create_connection',side_effect=ConnectionRefusedError()):
            with self.assertRaisesRegex(ValueError,'manual entry'): location.locate()

    def test_cancelled_gps_stops_reading(self):
        cancel=threading.Event();cancel.set();connection=self.gps([])
        with patch.object(location.sys,'platform','linux'), patch.object(location.socket,'create_connection',return_value=connection):
            with self.assertRaises(ValueError):location.locate(cancel)
        connection.recv.assert_not_called()
        connection.__exit__.assert_called_once()

    def test_windows_denial_and_cancellation(self):
        denied=MagicMock();denied.poll.return_value=1;denied.returncode=1;denied.communicate.return_value=('', 'denied')
        with patch.object(location.sys,'platform','win32'),patch.object(location.subprocess,'Popen',return_value=denied):
            with self.assertRaisesRegex(ValueError,'permissions'):location.locate()
        pending=MagicMock();pending.poll.return_value=None;pending.communicate.return_value=('', '')
        cancel=threading.Event();cancel.set()
        with patch.object(location.sys,'platform','win32'),patch.object(location.subprocess,'Popen',return_value=pending):
            with self.assertRaisesRegex(ValueError,'cancelled'):location.locate(cancel)
        pending.terminate.assert_called_once()
        pending.communicate.assert_called_once_with(timeout=2)


if __name__=='__main__':unittest.main()
