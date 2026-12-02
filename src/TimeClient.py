import base64
import datetime
import os
import socket
import sys
import time

# a szinkron a GUI szálon fut: nem válaszoló időszerver ne fagyassza le az ablakot
CONNECTION_TIMEOUT_SECONDS = 3


class TimeClient:
    last_synced_at = None

    def __init__(self, host='localhost', port=99):
        self.HOST = host
        self.PORT = port
        self.error = None

    def run(self):
        try:
            # Kliens socket inicializálása
            self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.s.settimeout(CONNECTION_TIMEOUT_SECONDS)
            self.s.connect((self.HOST, self.PORT))
            request_time = time.time()
            self.s.sendall(str(request_time).encode())
            # Időszinkronizáció
            data = self.s.recv(1024)
            self.s.close()
            # Hálózati késleltetés kiszámítása
            response_time, request_time = map(float, data.decode().split())
            network_delay = (time.time() - request_time) / 2

            current_time = response_time + network_delay
            self.set_time(current_time)
            TimeClient.last_synced_at = datetime.datetime.now()
        except ConnectionRefusedError:
            self.error = "Connection Refused Error"
        except OSError as error:
            # pl. elgépelt cím, nem elérhető hálózat, timeout
            self.error = "Connection error: %s" % error
        except (ValueError, OverflowError):
            # a szerver válasz nélkül bontotta a kapcsolatot, vagy nem véges időt küldött (pl. "inf")
            self.error = "Invalid answer from the time server"

    def set_time(self, current_time):
        self.servertime = f'Kapott idő: {current_time}'
        if sys.platform == "win32":
            self._set_time_win32(current_time)
        else:
            self._set_time_linux(current_time)

    def _set_time_linux(self, current_time):
        os.system(f'sudo date -s @{int(current_time)}; date -u -s "$(date -u +"%Y-%m-%d %H:%M:%S") GMT"')

    def _set_time_win32(self, current_time):
        local_time = datetime.datetime.fromtimestamp(current_time).strftime('%Y-%m-%d %H:%M:%S')
        inner_script = f"Set-Date -Date '{local_time}'"
        inner_encoded = self._encode_powershell_command(inner_script)
        # Start-Process -Verb RunAs UAC-jóváhagyást kér, nem kell hozzá, hogy
        # az egész alkalmazás eleve rendszergazdaként fusson (sudo megfelelője).
        outer_script = (
            "Start-Process powershell -Verb RunAs -Wait -ArgumentList "
            f"'-NoProfile','-EncodedCommand','{inner_encoded}'"
        )
        outer_encoded = self._encode_powershell_command(outer_script)
        os.system(f'powershell -NoProfile -EncodedCommand {outer_encoded}')

    @staticmethod
    def _encode_powershell_command(script):
        return base64.b64encode(script.encode('utf-16-le')).decode('ascii')
