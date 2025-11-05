import numpy as np
from pynput import mouse
import time
import pandas as pd

# params for prayer flick double click
# MEAN_DELAY = 0.0704  # Mean delay in seconds (100ms)
# STD_DEV = 0.012    # Standard deviation in seconds (20ms)
# MIN_DELAY = 0.029  # Minimum delay to prevent negative values
# MAX_DELAY = 0.123

# function to get a delay
def sample_action_delay(

    mean=0.0704,
    a=2.0,
    scale=0.5,
    loc=0.0,
    min_delay=None,
    max_delay=None,
    dist_type='normal',
):
    if dist_type == 'normal':
        delay = np.random.normal(mean, scale)
    elif dist_type == 'alpha':
        delay = np.random.standard_gamma(a) * scale + loc
    else:
        raise ValueError(f"Unknown dist_type: {dist_type}")

    if (min_delay is not None and delay < min_delay) or \
       (max_delay is not None and delay > max_delay):
        return sample_action_delay(
            mean=mean, a=a, scale=scale, loc=loc, min_delay=min_delay, max_delay=max_delay, dist_type=dist_type
        )
    return delay


# function to get position of e.g. mouse action
def sample_action_xy_position(locx=0, locy=0, bound_x=10, bound_y=10, scalex=2, scaley=2, dist_type='normal'):
    
    if dist_type == 'normal':

        # get point samples bounded
        dx = 9999
        while dx > bound_x:
            if dist_type == 'normal': posx = np.random.normal(locx, scalex)
            # elif dist_type == 'alpha': posx = np.random.standard_gamma() + posx
            dx = np.abs(posx - locx)

        dy = 9999
        while dy > bound_y:
            if dist_type == 'normal': posy = np.random.normal(locy, scaley)
            # elif dist_type == 'alpha': posy = np.random.standard_gamma() + posy
            dy = np.abs(posy - locy)

    return posx, posy


import numpy as np
from scipy.interpolate import splprep, splev
import matplotlib.pyplot as plt

def make_arc(p0, p1, n_points=100, curvature=0.3, randomness=0.0, overshoot=0.2):
    """
    Create a smooth spline arc from p0 to p1.

    p0, p1: (x, y)
    n_points: number of samples
    curvature: controls how far the arc bends
    randomness: adds slight random jitter to control points
    """
    p0, p1 = np.array(p0), np.array(p1)
    mid = (p0 + p1) / 2
    direction = p1 - p0
    perp = np.array([-direction[1], direction[0]])
    perp = perp / np.linalg.norm(perp)

    # middle control points
    mid1 = p0 + 0.3*direction + curvature*np.linalg.norm(direction)*perp
    mid2 = p0 + 0.7*direction - curvature*np.linalg.norm(direction)*perp

    # optional overshoot past p1
    overshoot_point = p1 + overshoot*direction

    # add randomness
    mid1 += randomness * np.random.randn(2)
    mid2 += randomness * np.random.randn(2)
    overshoot_point += randomness * np.random.randn(2)

    x = [p0[0], mid1[0], mid2[0], overshoot_point[0], p1[0]]
    y = [p0[1], mid1[1], mid2[1], overshoot_point[1], p1[1]]
    tck, _ = splprep([x, y], s=0, k=2)
    u = np.linspace(0, 1, n_points)
    x_smooth, y_smooth = splev(u, tck)
    return np.column_stack([x_smooth, y_smooth])

from pynput import mouse, keyboard
import time
import pandas as pd

class InputRecorder:
    def __init__(self, num_calibration_events = None):
        self.events = []
        self.num_calibration_events = num_calibration_events
        self._last_time = None
        self._mouse_listener = None
        self._key_listener = None

    def _record_event(self, event_type, info):
        t = time.time()
        dt = t - self._last_time if self._last_time else None
        self.events.append({
            'time': t,
            'type': event_type,
            **info,
            'dt': dt
        })
        self._last_time = t

    def _on_click(self, x, y, button, pressed):
        if pressed:
            self._record_event('click', {'x': x, 'y': y, 'key': None})

            # stop running if we're done
            if self.num_calibration_events is not None:
                if len(self.events) == self.num_calibration_events:
                    self.stop_recording()

    def _on_press(self, key):
        if hasattr(key, 'name') and key.name in ['f1', 'f2', 'f3']:
            self._record_event('key', {'x': None, 'y': None, 'key': key.name})

    def start_recording(self):
        self.events.clear()
        self._last_time = None
        self._mouse_listener = mouse.Listener(on_click=self._on_click)
        self._key_listener = keyboard.Listener(on_press=self._on_press)
        self._mouse_listener.start()
        self._key_listener.start()
        print("Recording mouse clicks and F1–F3 keys... Press Ctrl+C to stop.")

    def stop_recording(self):
        if self._mouse_listener:
            self._mouse_listener.stop()
            self._mouse_listener = None
        if self._key_listener:
            self._key_listener.stop()
            self._key_listener = None
        print("Stopped recording.")
    
    def get_data(self):
        return pd.DataFrame(self.events)


