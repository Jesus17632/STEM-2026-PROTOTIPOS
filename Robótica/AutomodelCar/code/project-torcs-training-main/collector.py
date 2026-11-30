'''
from __future__ import annotations

import argparse
import csv
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List

from torcs_env_factory import make_torcs_env

from pynput import keyboard

TRACK_SENSOR_NAMES = [f"track_{i}" for i in range(19)]
STATE_COLUMNS = ["angle", "trackPos", "speedX", "speedY", "speedZ", "rpm", *TRACK_SENSOR_NAMES]
ACTION_COLUMNS = ["steer", "accel", "brake"]
ALL_COLUMNS = [*STATE_COLUMNS, *ACTION_COLUMNS]


@dataclass
class TorcsSample:
    angle: float
    trackPos: float
    speedX: float
    speedY: float
    speedZ: float
    rpm: float
    track_0: float; track_1: float; track_2: float; track_3: float; track_4: float
    track_5: float; track_6: float; track_7: float; track_8: float; track_9: float
    track_10: float; track_11: float; track_12: float; track_13: float; track_14: float
    track_15: float; track_16: float; track_17: float; track_18: float
    steer: float
    accel: float
    brake: float

    def to_row(self) -> Dict[str, float]:
        return asdict(self)


def normalize_state(raw_obs: Dict) -> Dict[str, float]:
    track = list(raw_obs.get("track", [0.0] * 19))[:19]
    if len(track) < 19:
        track += [0.0] * (19 - len(track))

    row = {
        "angle": float(raw_obs.get("angle", 0.0)),
        "trackPos": float(raw_obs.get("trackPos", 0.0)),
        "speedX": float(raw_obs.get("speedX", 0.0)),
        "speedY": float(raw_obs.get("speedY", 0.0)),
        "speedZ": float(raw_obs.get("speedZ", 0.0)),
        "rpm": float(raw_obs.get("rpm", 0.0)),
    }
    for i in range(19):
        row[f"track_{i}"] = float(track[i])
    return row


def normalize_action(raw_action: Dict) -> Dict[str, float]:
    return {
        "steer": float(max(-1.0, min(1.0, raw_action.get("steer", 0.0)))),
        "accel": float(max(0.0, min(1.0, raw_action.get("accel", 0.0)))),
        "brake": float(max(0.0, min(1.0, raw_action.get("brake", 0.0)))),
    }


def save_samples(samples: Iterable[TorcsSample], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ALL_COLUMNS)
        writer.writeheader()
        for sample in samples:
            writer.writerow(sample.to_row())


estado_teclado = {'up': False, 'down': False, 'left': False, 'right': False}

def al_presionar(tecla):
    if tecla == keyboard.Key.up: estado_teclado['up'] = True
    elif tecla == keyboard.Key.down: estado_teclado['down'] = True
    elif tecla == keyboard.Key.left: estado_teclado['left'] = True
    elif tecla == keyboard.Key.right: estado_teclado['right'] = True

def al_soltar(tecla):
    if tecla == keyboard.Key.up: estado_teclado['up'] = False
    elif tecla == keyboard.Key.down: estado_teclado['down'] = False
    elif tecla == keyboard.Key.left: estado_teclado['left'] = False
    elif tecla == keyboard.Key.right: estado_teclado['right'] = False

listener = keyboard.Listener(on_press=al_presionar, on_release=al_soltar)
listener.start()

def read_human_action() -> Dict[str, float]:
    """Captura acciones humanas reales desde el teclado."""
    accel = 1.0 if estado_teclado['up'] else 0.0
    brake = 1.0 if estado_teclado['down'] else 0.0
    steer = 0.0
    if estado_teclado['left']: steer = 1.0
    elif estado_teclado['right']: steer = -1.0
    
    return {"steer": steer, "accel": accel, "brake": brake}


def is_low_quality_sample(state: Dict[str, float], action: Dict[str, float]) -> bool:
    if abs(state["trackPos"]) > 2.0:
        return True
    if state["speedX"] < 0.1 and action["accel"] == 0.0 and action["brake"] == 0.0:
        return True
    return False


def driver_loop(num_steps: int, sleep_time: float) -> List[TorcsSample]:
    env = make_torcs_env()
    #env = make_torcs_env(fallback_to_dummy=True)
    obs, info = env.reset()
    samples: List[TorcsSample] = []
    repeated_action_counter = 0
    last_action: Dict[str, float] | None = None

    print("Iniciando recolección de datos en TORCS...")
    print("Haz clic en la ventana de TORCS y conduce usando las flechas direccionales.")

    try:
        for step in range(num_steps):
            state = normalize_state(obs)
            raw_action = read_human_action()
            action = normalize_action(raw_action)

            if last_action == action:
                repeated_action_counter += 1
            else:
                repeated_action_counter = 0
            last_action = action

            if repeated_action_counter > 300:
                pass

            if not is_low_quality_sample(state, action):
                sample = TorcsSample(**state, **action)
                samples.append(sample)

            obs, reward, terminated, truncated, info = env.step(action)

            if step % 100 == 0:
                print(f"Paso {step}/{num_steps} | muestras válidas grabadas: {len(samples)}")

            if terminated or truncated:
                obs, info = env.reset()

            if sleep_time > 0:
                time.sleep(sleep_time)

    finally:
        env.close()

    return samples


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recolecta datos de conducción en TORCS")
    parser.add_argument("--output", type=Path, default=Path("data.csv")) 
    parser.add_argument("--steps", type=int, default=10000) #Datos
    parser.add_argument("--sleep", type=float, default=0.01)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    samples = driver_loop(args.steps, args.sleep)
    save_samples(samples, args.output)
    print(f"Dataset guardado en: {args.output.resolve()}")
    print(f"Total de muestras válidas: {len(samples)}")


if __name__ == "__main__":
    main()

'''

from __future__ import annotations

import argparse
import csv
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List

from torcs_env_factory import make_torcs_env

from pynput import keyboard

TRACK_SENSOR_NAMES = [f"track_{i}" for i in range(19)]
STATE_COLUMNS = ["angle", "trackPos", "speedX", "speedY", "speedZ", "rpm", *TRACK_SENSOR_NAMES]
ACTION_COLUMNS = ["steer", "accel", "brake"]
ALL_COLUMNS = [*STATE_COLUMNS, *ACTION_COLUMNS]


@dataclass
class TorcsSample:
    angle: float
    trackPos: float
    speedX: float
    speedY: float
    speedZ: float
    rpm: float
    track_0: float; track_1: float; track_2: float; track_3: float; track_4: float
    track_5: float; track_6: float; track_7: float; track_8: float; track_9: float
    track_10: float; track_11: float; track_12: float; track_13: float; track_14: float
    track_15: float; track_16: float; track_17: float; track_18: float
    steer: float
    accel: float
    brake: float

    def to_row(self) -> Dict[str, float]:
        return asdict(self)


def normalize_state(raw_obs: Dict) -> Dict[str, float]:
    track = list(raw_obs.get("track", [0.0] * 19))[:19]
    if len(track) < 19:
        track += [0.0] * (19 - len(track))

    row = {
        "angle": float(raw_obs.get("angle", 0.0)),
        "trackPos": float(raw_obs.get("trackPos", 0.0)),
        "speedX": float(raw_obs.get("speedX", 0.0)),
        "speedY": float(raw_obs.get("speedY", 0.0)),
        "speedZ": float(raw_obs.get("speedZ", 0.0)),
        "rpm": float(raw_obs.get("rpm", 0.0)),
    }
    for i in range(19):
        row[f"track_{i}"] = float(track[i])
    return row


def normalize_action(raw_action: Dict) -> Dict[str, float]:
    return {
        "steer": float(max(-1.0, min(1.0, raw_action.get("steer", 0.0)))),
        "accel": float(max(0.0, min(1.0, raw_action.get("accel", 0.0)))),
        "brake": float(max(0.0, min(1.0, raw_action.get("brake", 0.0)))),
    }


def save_samples(samples: Iterable[TorcsSample], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ALL_COLUMNS)
        writer.writeheader()
        for sample in samples:
            writer.writerow(sample.to_row())


estado_teclado = {'up': False, 'down': False, 'left': False, 'right': False}

def al_presionar(tecla):
    if tecla == keyboard.Key.up: estado_teclado['up'] = True
    elif tecla == keyboard.Key.down: estado_teclado['down'] = True
    elif tecla == keyboard.Key.left: estado_teclado['left'] = True
    elif tecla == keyboard.Key.right: estado_teclado['right'] = True

def al_soltar(tecla):
    if tecla == keyboard.Key.up: estado_teclado['up'] = False
    elif tecla == keyboard.Key.down: estado_teclado['down'] = False
    elif tecla == keyboard.Key.left: estado_teclado['left'] = False
    elif tecla == keyboard.Key.right: estado_teclado['right'] = False

listener = keyboard.Listener(on_press=al_presionar, on_release=al_soltar)
listener.start()

def read_human_action() -> Dict[str, float]:
    """Captura acciones humanas reales desde el teclado."""
    accel = 1.0 if estado_teclado['up'] else 0.0
    brake = 1.0 if estado_teclado['down'] else 0.0
    steer = 0.0
    if estado_teclado['left']: steer = 1.0
    elif estado_teclado['right']: steer = -1.0
    
    return {"steer": steer, "accel": accel, "brake": brake}


def is_low_quality_sample(state: Dict[str, float], action: Dict[str, float]) -> bool:
    if abs(state["trackPos"]) > 2.0:
        return True
    if state["speedX"] < 0.1 and action["accel"] == 0.0 and action["brake"] == 0.0:
        return True
    return False


def driver_loop(num_steps: int, sleep_time: float) -> List[TorcsSample]:
    env = make_torcs_env()
    #env = make_torcs_env(fallback_to_dummy=True)
    obs, info = env.reset()
    samples: List[TorcsSample] = []
    repeated_action_counter = 0
    last_action: Dict[str, float] | None = None

    print("Iniciando recolección de datos en TORCS...")
    print("Haz clic en la ventana de TORCS y conduce usando las flechas direccionales.")

    try:
        for step in range(num_steps):
            state = normalize_state(obs)
            raw_action = read_human_action()
            action = normalize_action(raw_action)

            if last_action == action:
                repeated_action_counter += 1
            else:
                repeated_action_counter = 0
            last_action = action

            if repeated_action_counter > 300:
                pass

            if not is_low_quality_sample(state, action):
                sample = TorcsSample(**state, **action)
                samples.append(sample)

            obs, reward, terminated, truncated, info = env.step(action)

            if step % 100 == 0:
                print(f"Paso {step}/{num_steps} | muestras válidas grabadas: {len(samples)}")

            if terminated or truncated:
                obs, info = env.reset()

            if sleep_time > 0:
                time.sleep(sleep_time)

    finally:
        env.close()

    return samples


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recolecta datos de conducción en TORCS")
    parser.add_argument("--output", type=Path, default=Path("data.csv")) 
    parser.add_argument("--steps", type=int, default=10000) #Datos
    parser.add_argument("--sleep", type=float, default=0.01)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    samples = driver_loop(args.steps, args.sleep)
    save_samples(samples, args.output)
    print(f"Dataset guardado en: {args.output.resolve()}")
    print(f"Total de muestras válidas: {len(samples)}")


if __name__ == "__main__":
    main()