"""Explicit one-shot desktop location adapters; no IP geolocation services."""
import json
import socket
import subprocess
import sys
import time
import threading
from toolbox import coordinates


def locate(cancel=None):
    cancel = cancel or threading.Event()
    if sys.platform == 'win32':
        script = r'''
Add-Type -AssemblyName System.Device
$watcher = New-Object System.Device.Location.GeoCoordinateWatcher
try {
    $watcher.Start($false)
    $deadline = (Get-Date).AddSeconds(25)
    while (($watcher.Position.Location.IsUnknown -or ((Get-Date) - $watcher.Position.Timestamp.LocalDateTime).TotalSeconds -gt 60) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 250 }
    if ($watcher.Position.Location.IsUnknown -or ((Get-Date) - $watcher.Position.Timestamp.LocalDateTime).TotalSeconds -gt 60) { throw 'Windows location unavailable or permission denied. Check Location settings, or enter coordinates manually.' }
    $p = $watcher.Position.Location
    @{latitude=$p.Latitude; longitude=$p.Longitude} | ConvertTo-Json -Compress
} finally { $watcher.Stop(); $watcher.Dispose() }
'''
        process = subprocess.Popen(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        deadline = time.monotonic()+35
        while process.poll() is None:
            if cancel.wait(.1) or time.monotonic() >= deadline:
                process.terminate()
                try:
                    process.communicate(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill(); process.communicate()
                raise ValueError('Device location cancelled or timed out. Manual entry remains available.')
        output, _ = process.communicate()
        if process.returncode:
            raise ValueError('Windows location unavailable. Check system Location permissions or use manual entry.')
        data = json.loads(output)
        return coordinates(data['latitude'], data['longitude'])
    # gpsd is optional, configured by the user for their attached GPS receiver.
    # Never discover or contact remote GPS hosts or IP-location services.
    try:
        with socket.create_connection(('127.0.0.1', 2947), timeout=3) as connection:
            connection.settimeout(2)
            connection.sendall(b'?WATCH={"enable":true,"json":true};\n')
            end, buffer = time.monotonic()+25, b''
            while time.monotonic() < end and not cancel.is_set():
                try:
                    chunk = connection.recv(4096)
                except socket.timeout:
                    continue
                if not chunk:
                    break
                buffer += chunk
                if len(buffer) > 65536:
                    raise ValueError('Invalid GPS response.')
                while b'\n' in buffer:
                    line, buffer = buffer.split(b'\n', 1)
                    try:
                        data = json.loads(line)
                        # Accept fresh fixes only, never an undated cached position.
                        import datetime as dt
                        stamp = dt.datetime.fromisoformat(data.get('time', '').replace('Z', '+00:00'))
                        age = time.time() - stamp.timestamp()
                        if data.get('class') == 'TPV' and data.get('mode', 0) >= 2 and -5 <= age <= 60:
                            return coordinates(data['lat'], data['lon'])
                    except (ValueError, KeyError, TypeError):
                        continue
    except OSError as exc:
        raise ValueError('Device location needs a GPS receiver served by local gpsd (127.0.0.1:2947). Use manual entry if unavailable.') from exc
    raise ValueError('No fresh GPS fix within 25 seconds. Move to a clear sky or use manual entry.')
