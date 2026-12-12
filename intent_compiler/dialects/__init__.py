"""Registro de dialectos. Agregar un sistema nuevo es: un archivo acá + una
línea en _REGISTRY -- nada más del paquete necesita cambiar.
"""
from __future__ import annotations
from ..schema import TargetSystem
from . import jarbi, alexio, vibecloud

_REGISTRY = {
    TargetSystem.JARBI: jarbi.compile,
    TargetSystem.ALEXIO: alexio.compile,
    TargetSystem.VIBECLOUD: vibecloud.compile,
}


def get_dialect(target_system: TargetSystem):
    try:
        return _REGISTRY[target_system]
    except KeyError as exc:
        raise ValueError(f"No hay dialecto registrado para {target_system}") from exc
