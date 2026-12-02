import base64
import datetime
import hashlib
import hmac
import os
import secrets
import socket
import sys
import time

# a szinkron a GUI szálon fut: nem válaszoló időszerver ne fagyassza le az ablakot
CONNECTION_TIMEOUT_SECONDS = 3
# kérésenként új véletlen érték: egy korábbi, jól aláírt válasz visszajátszása ne állíthassa az órát
NONCE_BYTES = 16
# a hálózaton visszatartott, de hiteles válasz az RTT felével elállítaná az órát
MAX_ROUND_TRIP_SECONDS = 0.5
NO_PASSWORD_ERROR = "No time sync password set"
SLOW_ANSWER_ERROR = "Time server answered too slowly"
AUTHENTICATION_ERROR = "Time server authentication failed"


class AuthenticationError(Exception):
    pass


class SlowAnswerError(Exception):
    pass


class TimeClient:
    last_synced_at = None

    def __init__(self, host='localhost', port=99, password=''):
        self.HOST = host
        self.PORT = port
        self.password = password
        self.error = None

    def run(self):
        if not self.password:
            self.error = NO_PASSWORD_ERROR
            return
        try:
            # Kliens socket inicializálása
            self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.s.settimeout(CONNECTION_TIMEOUT_SECONDS)
            self.s.connect((self.HOST, self.PORT))
            request_time = time.time()
            request = f'{request_time} {secrets.token_hex(NONCE_BYTES)}'
            self.s.sendall(request.encode())
            # Időszinkronizáció
            data = self.s.recv(1024)
            self.s.close()
            response_time = self._authenticated_server_time(data, request)
            # Hálózati késleltetés kiszámítása
            round_trip = time.time() - request_time
            if round_trip > MAX_ROUND_TRIP_SECONDS:
                raise SlowAnswerError()
            network_delay = round_trip / 2

            current_time = response_time + network_delay
            self.set_time(current_time)
            TimeClient.last_synced_at = datetime.datetime.now()
        except AuthenticationError:
            self.error = AUTHENTICATION_ERROR
        except SlowAnswerError:
            self.error = SLOW_ANSWER_ERROR
        except ConnectionRefusedError:
            self.error = "Connection Refused Error"
        except OSError as error:
            # pl. elgépelt cím, nem elérhető hálózat, timeout
            self.error = "Connection error: %s" % error
        except (ValueError, OverflowError):
            # a szerver válasz nélkül bontotta a kapcsolatot, vagy nem véges időt küldött (pl. "inf")
            self.error = "Invalid answer from the time server"

    def _authenticated_server_time(self, data, request):
        # a válasz: "<szerver idő> <a kérésünk> <HMAC-SHA256(jelszó, előző két mező)>"
        if not data:
            raise ValueError("Empty answer")
        message, _, signature = data.rpartition(b' ')
        expected_signature = hmac.new(self.password.encode(), message, hashlib.sha256).hexdigest().encode()
        if not hmac.compare_digest(signature, expected_signature):
            raise AuthenticationError()
        server_time, _, echoed_request = message.decode().partition(' ')
        if echoed_request != request:
            raise AuthenticationError()
        return float(server_time)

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
