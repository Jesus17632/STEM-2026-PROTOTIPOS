import socket
import re
import collections

class Client:
    def __init__(self, p=3101, vision=False):
        self.port = p
        self.host = 'localhost' 
        self.S = collections.defaultdict(float)
        self.R = {'steer': 0.0, 'accel': 0.0, 'brake': 0.0, 'gear': 1, 'meta': 0}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(1.0)
        self.shutdown = False

    def connect(self):
        print(f"Buscando a TORCS en el puerto {self.port}...")
        angles = "-90 -75 -60 -45 -30 -20 -15 -10 -5 0 5 10 15 20 30 45 60 75 90"
        
        payloads = [
            f"(init {angles})".encode('utf-8'),
            b"***ident***",
            b"SCR-server",
            f"(init {angles})\n".encode('utf-8')
        ]
        
        while True:
            for p in payloads:
                try:
                    self.sock.sendto(p, (self.host, self.port))
                    data, _ = self.sock.recvfrom(4096)
                    msg = data.decode('utf-8')
                    if "***identified***" in msg or "angle" in msg:
                        print("¡Conexión establecida con el servidor SCR!")
                        if "angle" in msg:
                            self.parse_sensors(msg)
                        return
                except socket.timeout:
                    pass

    def get_servers_input(self):
        try:
            data, _ = self.sock.recvfrom(4096)
            msg = data.decode('utf-8')
            if "***shutdown***" in msg:
                self.shutdown = True
                return
            self.parse_sensors(msg)
        except socket.timeout:
            pass

    def parse_sensors(self, msg):
        matches = re.findall(r'\((.*?)\)', msg)
        for m in matches:
            parts = m.split()
            if len(parts) > 1:
                if parts[0] in ['track', 'opponents', 'wheelSpinVel']:
                    self.S[parts[0]] = [float(x) for x in parts[1:]]
                else:
                    self.S[parts[0]] = float(parts[1])

    def respond_to_server(self):
        if self.shutdown: return
        msg = f"(steer {self.R['steer']})(accel {self.R['accel']})(brake {self.R['brake']})(gear {self.R['gear']})(meta {self.R['meta']})"
        self.sock.sendto(msg.encode('utf-8'), (self.host, self.port))