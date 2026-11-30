from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, Mapping, Optional, Tuple

import numpy as np

def _safe_float(value: Any, default: float = 0.0) -> float:
    """Convierte un valor a float de forma robusta."""
    try:
        if value is None:
            return default
        if isinstance(value, (list, tuple, np.ndarray)):
            if len(value) == 0:
                return default
            return float(value[0])
        return float(value)
    except Exception:
        return default


def _to_list(value: Any) -> list:
    """Convierte un valor iterable a lista; si no puede, devuelve lista vacía."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, str):
        return [value]
    try:
        return list(value)
    except Exception:
        return [value]


def _normalize_track(track_like: Any, n: int = 19) -> list[float]:
    """Normaliza track[0..18] a una lista de tamaño fijo."""
    track = [_safe_float(x, 0.0) for x in _to_list(track_like)]
    if len(track) < n:
        track += [0.0] * (n - len(track))
    return track[:n]


def _obs_from_mapping(obs: Mapping[str, Any]) -> Dict[str, Any]:
    """Normaliza una observación tipo dict/mapping a la forma estándar interna."""
    return {
        "angle": _safe_float(obs.get("angle", 0.0)),
        "trackPos": _safe_float(
            obs.get("trackPos", obs.get("trackpos", obs.get("track_pos", 0.0)))
        ),
        "speedX": _safe_float(obs.get("speedX", obs.get("speedx", 0.0))),
        "speedY": _safe_float(obs.get("speedY", obs.get("speedy", 0.0))),
        "speedZ": _safe_float(obs.get("speedZ", obs.get("speedz", 0.0))),
        "rpm": _safe_float(obs.get("rpm", 0.0)),
        "damage": _safe_float(obs.get("damage", 0.0)),
        "distRaced": _safe_float(obs.get("distRaced", obs.get("dist_raced", 0.0))),
        "gear": int(round(_safe_float(obs.get("gear", 0.0)))),
        "track": _normalize_track(obs.get("track", [])),
        "opponents": _to_list(obs.get("opponents", [])),
        "raw": dict(obs),
    }


def _obs_from_object(obs: Any) -> Dict[str, Any]:
    """Normaliza una observación tipo objeto (por ejemplo namedtuple/namespace)."""
    get = lambda name, default=None: getattr(obs, name, default)
    return {
        "angle": _safe_float(get("angle", 0.0)),
        "trackPos": _safe_float(
            get("trackPos", get("trackpos", get("track_pos", 0.0)))
        ),
        "speedX": _safe_float(get("speedX", get("speedx", 0.0))),
        "speedY": _safe_float(get("speedY", get("speedy", 0.0))),
        "speedZ": _safe_float(get("speedZ", get("speedz", 0.0))),
        "rpm": _safe_float(get("rpm", 0.0)),
        "damage": _safe_float(get("damage", 0.0)),
        "distRaced": _safe_float(get("distRaced", get("dist_raced", 0.0))),
        "gear": int(round(_safe_float(get("gear", 0.0)))),
        "track": _normalize_track(get("track", [])),
        "opponents": _to_list(get("opponents", [])),
        "raw": obs,
    }


def normalize_observation(obs: Any) -> Dict[str, Any]:
    """Convierte cualquier observación del wrapper a dict estándar interno."""
    if isinstance(obs, Mapping):
        return _obs_from_mapping(obs)
    return _obs_from_object(obs)


def action_dict_to_array(action: Mapping[str, Any], throttle: bool = True, brake: bool = True) -> np.ndarray:
    """Convierte acción tipo dict a vector continuo para wrappers tipo Gym-TORCS.

    Convenciones:
    - steer en [-1, 1]
    - accel en [0, 1]
    - brake en [0, 1]

    Si throttle=True y brake=False  -> [steer, accel]
    Si throttle=False               -> [steer]
    Si throttle=True y brake=True   -> [steer, accel, brake]
    """
    steer = float(np.clip(_safe_float(action.get("steer", 0.0)), -1.0, 1.0))
    accel = float(np.clip(_safe_float(action.get("accel", 0.0)), 0.0, 1.0))
    brake_v = float(np.clip(_safe_float(action.get("brake", 0.0)), 0.0, 1.0))

    if not throttle:
        return np.asarray([steer], dtype=np.float32)
    if brake:
        return np.asarray([steer, accel, brake_v], dtype=np.float32)
    return np.asarray([steer, accel], dtype=np.float32)


def obs_to_feature_vector(obs: Dict[str, Any]) -> np.ndarray:
    """Transforma la observación estándar a un vector de características.

    Vector:
    [angle, trackPos, speedX, speedY, speedZ, rpm, track_0, ..., track_18]
    """
    track = list(obs.get("track", [0.0] * 19))[:19]
    if len(track) < 19:
        track += [0.0] * (19 - len(track))

    features = [
        float(obs.get("angle", 0.0)),
        float(obs.get("trackPos", 0.0)),
        float(obs.get("speedX", 0.0)),
        float(obs.get("speedY", 0.0)),
        float(obs.get("speedZ", 0.0)),
        float(obs.get("rpm", 0.0)),
        *[float(x) for x in track],
    ]
    return np.asarray(features, dtype=np.float32)

@dataclass
class TorcsConfig:
    vision: bool = False
    throttle: bool = True
    brake: bool = True
    gear_change: bool = False
    relaunch_on_reset: bool = True
    fallback_to_dummy: bool = False


class RealTorcsEnv:
    """Adaptador sobre gym_torcs.TorcsEnv con interfaz estilo Gymnasium.

    Notas:
    - Gym-TORCS históricamente no expone exactamente la API moderna de Gymnasium.
    - Aquí se homogeneiza a:
        reset() -> (obs_dict, info)
        step(action_dict) -> (obs_dict, reward, terminated, truncated, info)
    """

    def __init__(self, config: Optional[TorcsConfig] = None) -> None:
        self.config = config or TorcsConfig()

        try:
            from gym_torcs import TorcsEnv
        except Exception as exc:
            raise ImportError(
                "No se pudo importar gym_torcs.TorcsEnv. "
                "Instala/configura el wrapper real de TORCS o habilita fallback_to_dummy."
            ) from exc

        self._env = TorcsEnv(
            vision=self.config.vision,
            throttle=self.config.throttle,
            gear_change=self.config.gear_change,
        )
        self._last_damage: float = 0.0
        self._last_dist_raced: float = 0.0

    def reset(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Reinicia el entorno y devuelve observación estandarizada."""

        obs = self._env.reset(relaunch=self.config.relaunch_on_reset)
        obs_std = normalize_observation(obs)
        self._last_damage = float(obs_std.get("damage", 0.0))
        self._last_dist_raced = float(obs_std.get("distRaced", 0.0))
        info: Dict[str, Any] = {"raw_reset_obs_type": type(obs).__name__}
        return obs_std, info

    def step(self, action: Mapping[str, Any]) -> Tuple[Dict[str, Any], float, bool, bool, Dict[str, Any]]:
        """Ejecuta una acción y devuelve la transición estilo Gymnasium."""
        env_action = action_dict_to_array(
            action,
            throttle=self.config.throttle,
            brake=self.config.brake,
        )

        result = self._env.step(env_action)

        if isinstance(result, tuple) and len(result) == 4:
            raw_obs, reward, done, info = result
            terminated = bool(done)
            truncated = False
        elif isinstance(result, tuple) and len(result) == 5:
            raw_obs, reward, terminated, truncated, info = result
        else:
            raise RuntimeError(
                "La salida de env.step(...) no coincide con una firma conocida."
            )

        obs_std = normalize_observation(raw_obs)

        current_damage = float(obs_std.get("damage", 0.0))
        damage_delta = current_damage - self._last_damage
        self._last_damage = current_damage

        dist_raced = float(obs_std.get("distRaced", 0.0))
        progress_delta = dist_raced - self._last_dist_raced
        self._last_dist_raced = dist_raced

        offtrack = abs(float(obs_std.get("trackPos", 0.0))) > 1.0
        collision = damage_delta > 0.0

        info_out: Dict[str, Any] = dict(info or {})
        info_out.update(
            {
                "offtrack": offtrack,
                "collision": collision,
                "damage_delta": damage_delta,
                "progress_delta": progress_delta,
            }
        )
        return obs_std, float(reward), bool(terminated), bool(truncated), info_out

    def close(self) -> None:
        close_fn = getattr(self._env, "end", None) or getattr(self._env, "close", None)
        if callable(close_fn):
            close_fn()


class DummyTorcsEnv:
    """Entorno mínimo de prueba.

    Úsalo solo si todavía no quedó instalado/configurado el wrapper real.
    No sirve para el examen final ni para la competencia real.
    """

    def __init__(self) -> None:
        self._step = 0

    def reset(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        self._step = 0
        obs = _dummy_obs()
        info: Dict[str, Any] = {"mode": "dummy"}
        return obs, info

    def step(self, action: Mapping[str, Any]) -> Tuple[Dict[str, Any], float, bool, bool, Dict[str, Any]]:
        self._step += 1
        obs = _dummy_obs(
            speed_x=60.0 + 0.01 * self._step,
            track_pos=0.02 * np.sin(self._step / 20),
        )
        reward = float(obs["speedX"]) / 100.0
        terminated = self._step >= 1000
        truncated = False
        info = {
            "mode": "dummy",
            "offtrack": abs(obs["trackPos"]) > 1.0,
            "collision": False,
            "damage_delta": 0.0,
            "progress_delta": 0.05,
        }
        return obs, reward, terminated, truncated, info

    def close(self) -> None:
        return None


def _dummy_obs(speed_x: float = 50.0, track_pos: float = 0.0) -> Dict[str, Any]:
    return {
        "angle": 0.0,
        "trackPos": track_pos,
        "speedX": speed_x,
        "speedY": 0.0,
        "speedZ": 0.0,
        "rpm": 5000.0,
        "damage": 0.0,
        "distRaced": speed_x / 20.0,
        "gear": 3,
        "track": [200.0] * 19,
        "opponents": [200.0] * 36,
    }


def make_torcs_env(
    *,
    vision: bool = False,
    throttle: bool = True,
    brake: bool = True,
    gear_change: bool = False,
    relaunch_on_reset: bool = True,
    fallback_to_dummy: bool = False,
):
    """Crea el entorno TORCS.

    Uso recomendado en el laboratorio:
        env = make_torcs_env(
            vision=False,
            throttle=True,
            brake=True,
            gear_change=False,
            relaunch_on_reset=True,
            fallback_to_dummy=False,
        )

    Si gym_torcs no está disponible y fallback_to_dummy=True, devuelve DummyTorcsEnv.
    """
    config = TorcsConfig(
        vision=vision,
        throttle=throttle,
        brake=brake,
        gear_change=gear_change,
        relaunch_on_reset=relaunch_on_reset,
        fallback_to_dummy=fallback_to_dummy,
    )

    try:
        return RealTorcsEnv(config=config)
    except Exception:
        if fallback_to_dummy:
            return DummyTorcsEnv()
        raise


if __name__ == "__main__":
    raise RuntimeError(
        "Este archivo no debe ejecutarse directamente. "
        "Configura correctamente TORCS y usa make_torcs_env() desde otros scripts."
    )
    obs, info = env.reset()
    print("Reset OK:", obs_to_feature_vector(obs).shape, info)

    action = {"steer": 0.0, "accel": 0.3, "brake": 0.0}
    obs, reward, terminated, truncated, info = env.step(action)
    print("Step OK:", reward, terminated, truncated, info)
    env.close()
