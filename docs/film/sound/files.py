import wave

import numpy as np

from basics import RATE


def opened(path):
    with wave.open(str(path)) as file:
        packed = np.frombuffer(file.readframes(file.getnframes()), np.uint8).reshape(-1, file.getsampwidth())
        wide = np.zeros((len(packed), 4), np.uint8)
        wide[:, 4 - file.getsampwidth():] = packed
        return wide.view('<i4').reshape(-1, file.getnchannels()).T / 2 ** 31, file.getframerate()


def kept(path, sound, rate):
    with wave.open(str(path), 'wb') as file:
        file.setparams((1, 2, rate, 0, 'NONE', ''))
        file.writeframes(np.round(np.clip(sound, -1, 1) * 32767).astype('<i2').tobytes())


def saved(path, sound):
    steps = np.clip(np.round(sound.T * 8388607), -8388608, 8388607).astype('<i4')
    packed = np.ascontiguousarray(steps).reshape(-1, 1).view(np.uint8)[:, :3]
    with wave.open(str(path), 'wb') as file:
        file.setparams((sound.shape[0], 3, RATE, 0, 'NONE', ''))
        file.writeframes(packed.tobytes())
