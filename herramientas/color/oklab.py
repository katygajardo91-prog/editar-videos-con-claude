"""Conversiones de color en float32: sRGB/BT.709 <-> lineal <-> Oklab/Oklch (Björn Ottosson, 2020)."""
import numpy as np

M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
M1i = np.linalg.inv(M1).astype(np.float32); M2i = np.linalg.inv(M2).astype(np.float32)
LUMA = np.array([.2126, .7152, .0722], np.float32)

def lin_a_oklab(x):
    lms = np.cbrt(np.maximum(x @ M1.T, 0)); return lms @ M2.T

def oklab_a_lin(lab):
    lms = lab @ M2i.T; return (lms ** 3) @ M1i.T

def dec_gamma(v, g=2.4): return np.clip(v, 0, 1) ** g          # señal BT.709/BT.1886 -> luz de pantalla
def enc_gamma(x, g=2.4): return np.clip(x, 0, 1) ** (1 / g)

def lch(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    return L, np.hypot(a, b), (np.degrees(np.arctan2(b, a)) + 360) % 360
