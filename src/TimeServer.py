import hashlib
import hmac
import socket
import time

# egy LAN-ról nyitva hagyott kapcsolat ne tartsa fel a többi pult szinkronját
CLIENT_TIMEOUT_SECONDS = 5

class TimeServer:
    def __init__(self, host='localhost', port=99, password=''):
        # aláírás nélkül bárki kiadhatná magát időszervernek a hálózaton
        if not password:
            raise ValueError("Time sync password is required")
        self.password = password
        # Szerver socket inicializálása
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.s.bind((host, port))
        self.s.listen(1)
        self.conn = None

    def run(self):
        print('Szerver elindítva...')
        while True:
            self.conn, addr = self.s.accept()
            print(f'Csatlakozott: {addr}')

            self.conn.settimeout(CLIENT_TIMEOUT_SECONDS)
            try:
                self._answer_requests()
            except OSError as error:
                # pl. a kliens a válasz előtt bontott, vagy nem küldött semmit: jöhet a következő
                print(f'Kapcsolati hiba: {error}')
            finally:
                self.conn.close()

    def _answer_requests(self):
        # Időküldés a kliensnek
        while True:
            data = self.conn.recv(1024)
            if not data:
                break
            message = f'{time.time()} '.encode() + data
            signature = hmac.new(self.password.encode(), message, hashlib.sha256).hexdigest().encode()
            self.conn.sendall(message + b' ' + signature)
