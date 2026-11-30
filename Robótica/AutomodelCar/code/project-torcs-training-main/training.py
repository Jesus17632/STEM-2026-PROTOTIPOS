import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

print("Cargando datos...")
df = pd.read_csv("data.csv")

X_np = df.iloc[:, :-3].values.astype(np.float32)
y_np = df.iloc[:, -3:].values.astype(np.float32)

X_mean = np.mean(X_np, axis=0)
X_std = np.std(X_np, axis=0)
X_std[X_std == 0] = 1e-6

X_scaled = (X_np - X_mean) / X_std

X_tensor = torch.tensor(X_scaled)
y_tensor = torch.tensor(y_np)

dataset = TensorDataset(X_tensor, y_tensor)
dataloader = DataLoader(dataset, batch_size=64, shuffle=True)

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
print(f"Procesando en: {device}")

input_size = X_np.shape[1]
modelo = TorcsNet(input_size).to(device)

criterion = nn.MSELoss()
optimizer = optim.Adam(modelo.parameters(), lr=0.001)
epochs = 300

print("Iniciando entrenamiento...")
modelo.train()
for epoch in range(epochs):
    loss_total = 0
    for batch_X, batch_y in dataloader:
        batch_X, batch_y = batch_X.to(device), batch_y.to(device)

        optimizer.zero_grad()
        predicciones = modelo(batch_X)
        loss = criterion(predicciones, batch_y)
        loss.backward()
        optimizer.step()

        loss_total += loss.item()
    
    if (epoch + 1) % 50 == 0:
        print(f"Época {epoch+1}/{epochs} | Pérdida: {loss_total/len(dataloader):.4f}")

save_path = "modelo_torcs.pth"
torch.save({
    'model_state_dict': modelo.state_dict(),
    'input_size': input_size,
    'X_mean': X_mean,
    'X_std': X_std
}, save_path)

print(f"Archivo guardado exitosamente como {save_path}")