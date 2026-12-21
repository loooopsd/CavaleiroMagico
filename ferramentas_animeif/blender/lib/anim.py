"""Animações procedurais simples (idle, piscar, balanço de lanterna, câmera)."""
import math
from mathutils import Vector


def _sine_keys(obj, path, index, base, amp, period, start, end, step=3, phase=0.0):
    for f in range(start, end + 1, step):
        v = base + amp * math.sin(2 * math.pi * (f - start) / period + phase)
        if index is None:
            setattr(obj, path, v)
            obj.keyframe_insert(data_path=path, frame=f)
        else:
            getattr(obj, path)[index] = v
            obj.keyframe_insert(data_path=path, index=index, frame=f)


def idle(ch, start, end, fps=30):
    """Respiração do tronco + leve sobe-e-desce da cabeça."""
    _sine_keys(ch.torso, 'scale', 2, 1.0, 0.018, fps * 1.8, start, end)
    hp = ch.head_pivot
    _sine_keys(hp, 'location', 2, hp.location.z, 0.006, fps * 1.8, start, end, phase=0.6)


def blink(ch, frames, dur=4):
    for eye in ch.eyes:
        eye.scale = (1, 1, 1)
        for f0 in frames:
            for f, s in ((f0 - 1, 1.0), (f0 + 1, 0.12), (f0 + dur - 1, 0.12), (f0 + dur + 1, 1.0)):
                eye.scale[2] = s
                eye.keyframe_insert('scale', index=2, frame=f)


def head_turn(ch, keys):
    """keys = [(frame, graus_z, graus_inclinação), ...]"""
    hp = ch.head_pivot
    hp.rotation_mode = 'XYZ'
    for f, rz, ry in keys:
        hp.rotation_euler = (0, math.radians(ry), math.radians(rz))
        hp.keyframe_insert('rotation_euler', frame=f)


def sway(pivot, start, end, amp_deg=5.0, period_s=2.6, fps=30, phase=0.0):
    pivot.rotation_mode = 'XYZ'
    for f in range(start, end + 1, 3):
        t = 2 * math.pi * (f - start) / (period_s * fps) + phase
        pivot.rotation_euler = (math.radians(amp_deg) * math.sin(t),
                                math.radians(amp_deg * 0.5) * math.sin(t * 0.7 + 1.0), 0)
        pivot.keyframe_insert('rotation_euler', frame=f)


def camera_push(cam, start, end, target, amount=0.12):
    """Aproxima a câmera 'amount' (fração da distância) em direção ao alvo, com ease in-out."""
    p0 = cam.location.copy()
    p1 = p0.lerp(Vector(target), amount)
    cam.location = p0
    cam.keyframe_insert('location', frame=start)
    cam.location = p1
    cam.keyframe_insert('location', frame=end)
    cam.location = p0
