'''
import numpy as np
from joblib import load

model = load("model.joblib")

def predict_action(sensors):
    
    x = np.array(sensors).reshape(1, -1)
    
    pred = model.predict(x)[0]
    
    action = {
        "steer": float(np.clip(pred[0], -1, 1)),
        "accel": float(np.clip(pred[1], 0, 1)),
        "brake": float(np.clip(pred[2], 0, 1))
    }
    return action

'''

import numpy as np
import torch
import torch.nn as nn

class TorcsNet(nn.Module):
    def __init__(self, input_size):
        super(TorcsNet, self).__init__()
        self.red_base = nn.Sequential(
            nn.Linear(input_size, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU()
        )
        self.out_steer = nn.Sequential(
            nn.Linear(32, 1),
            nn.Tanh()
        )
        self.out_accel_brake = nn.Sequential(
            nn.Linear(32, 2),
            nn.Sigmoid()
        )

    def forward(self, x):
        features = self.red_base(x)
        steer = self.out_steer(features)
        accel_brake = self.out_accel_brake(features)
        return torch.cat((steer, accel_brake), dim=1)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Cargando modelo en: {device}")

checkpoint = torch.load("modelo_torcs.pth", map_location=device, weights_only=False)
X_mean = checkpoint['X_mean']
X_std = checkpoint['X_std']

model = TorcsNet(checkpoint['input_size']).to(device)
model.load_state_dict(checkpoint['model_state_dict'])
model.eval()

def predict_action(sensors):
    x = np.array(sensors).reshape(1, -1)
    
    x_scaled = (x - X_mean) / X_std
    
    x_tensor = torch.tensor(x_scaled, dtype=torch.float32).to(device)
    
    with torch.no_grad():
        pred = model(x_tensor).cpu().numpy()[0]
    
    action = {
        "steer": float(np.clip(pred[0], -1.0, 1.0)),
        "accel": float(np.clip(pred[1], 0.0, 1.0)),
        "brake": float(np.clip(pred[2], 0.0, 1.0))
    }
    return action

# Importación directa desde la misma carpeta
from torcs_env_factory import make_torcs_env

if __name__ == "__main__":
    print("Conectando con TORCS...")
    env = make_torcs_env()
    obs, info = env.reset()
    
    try:
        while True:
            track = list(obs.get("track", [0.0] * 19))[:19]
            if len(track) < 19:
                track += [0.0] * (19 - len(track))
                
            sensory_data = [
                float(obs.get("angle", 0.0)),
                float(obs.get("trackPos", 0.0)),
                float(obs.get("speedX", 0.0)),
                float(obs.get("speedY", 0.0)),
                float(obs.get("speedZ", 0.0)),
                float(obs.get("rpm", 0.0)),
                *track
            ]
            
            action = predict_action(sensory_data)
            
            obs, reward, terminated, truncated, info = env.step(action)
            
            if terminated or truncated:
                obs, info = env.reset()
                
    except KeyboardInterrupt:
        print("Conducción autónoma detenida.")
    finally:
        env.close()