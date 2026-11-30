import numpy as np
from snakeoil3_gym import Client
import os

class TorcsEnv:
    def __init__(self, vision=False, throttle=True, gear_change=False):
        self.vision = vision
        self.throttle = throttle
        self.gear_change = gear_change
        self.port = 3101
        self.client = None

    def reset(self, relaunch=False):
        self.client = Client(p=self.port, vision=self.vision)
        self.client.connect()
        self.client.get_servers_input()
        self.client.respond_to_server()
        return self.client.S

    def step(self, u):
        self.client.R['steer'] = u[0]
        if self.throttle and len(u) > 1:
            self.client.R['accel'] = u[1]
        if len(u) > 2:
            self.client.R['brake'] = u[2]
        
        if not self.gear_change:
            speed = self.client.S.get('speedX', 0)
            if speed < 10: self.client.R['gear'] = 1
            elif speed < 30: self.client.R['gear'] = 2
            elif speed < 50: self.client.R['gear'] = 3
            elif speed < 70: self.client.R['gear'] = 4
            elif speed < 90: self.client.R['gear'] = 5
            else: self.client.R['gear'] = 6

        self.client.respond_to_server()
        self.client.get_servers_input()

        obs = self.client.S
        
        reward = float(obs.get('speedX', 0) * np.cos(obs.get('angle', 0)) - np.abs(obs.get('speedX', 0) * np.sin(obs.get('angle', 0))) - np.abs(obs.get('trackPos', 0)))
        
        done = False
        if abs(obs.get('trackPos', 0)) > 2.0 or self.client.shutdown:
            done = True

        info = {}
        return obs, reward, done, info

    def end(self):
        if self.client:
            self.client.shutdown = True
        os.system('pkill torcs')
        
    def close(self):
        self.end()