import pyautogui
# from pynput import keyboard, mouse
from pynput.mouse import Controller
import numpy as np
import time
import matplotlib.pyplot as plt
import pandas as pd
import utils
import importlib

# set mandatory delay for pyautogui
pyautogui.PAUSE = 0.001

# for windows scaling bug
import ctypes
awareness = ctypes.c_int()
ctypes.windll.shcore.SetProcessDpiAwareness(2)

# for recording data, you can use utils.ClickRecorder
# that will produce a dataframe. For analyzing that frame for creating params:
def example_data_extraction_from_utils(num_calibration_events=20):

    ir = utils.InputRecorder(num_calibration_events=num_calibration_events)

    # print('Now do {} clicks!')
    ir.start_recording()

    while len(ir.events) < num_calibration_events:
        continue
    
    # should stop on its own
    df = ir.get_data()

    #### example: high alc in 2-monitor setup
    posx = df['x'].values
    posy = df['y'].values
    dt = df['dt'].values

    # remove first couple
    clicks_per_cycle = 2 # total num clicks for each "cycle"
    cycles_to_clip = 1 # remove beginning and end for bad data
    clip = clicks_per_cycle * cycles_to_clip
    posx = posx[clip:-clip]
    posy = posy[clip:-clip]
    dt = dt[clip:-clip]

    # break series of clicks into 
    num_cycles = len(posx) // clicks_per_cycle
    click_dict_list = []
    for cycle in range(num_cycles):
        click_dict = {}
        for click in range(clicks_per_cycle):
            ev_x = posx[(cycle * clicks_per_cycle) + click]
            ev_y = posy[(cycle * clicks_per_cycle) + click]
            ts = dt[(cycle * clicks_per_cycle) + click]
            click_dict['click{}_x'.format(click)] = ev_x
            click_dict['click{}_y'.format(click)] = ev_y
            click_dict['click{}_dt'.format(click)] = ts
        
        click_dict_list.append(click_dict)
    click_df = pd.DataFrame(click_dict_list)

    # compute relevant params from data
    click_param_dict_list = []
    for click in range(clicks_per_cycle):
        click_param_dict_list.append({
            'mean_x': click_df['click{}_x'.format(click)].mean(),
            'stdev_x': click_df['click{}_x'.format(click)].std(),
            'min_x': click_df['click{}_x'.format(click)].min(),
            'max_x': click_df['click{}_x'.format(click)].max(),
            'mean_y': click_df['click{}_y'.format(click)].mean(),
            'stdev_y': click_df['click{}_y'.format(click)].std(),
            'min_y': click_df['click{}_y'.format(click)].min(),
            'max_y': click_df['click{}_y'.format(click)].max(),
            'mean_dt': click_df['click{}_dt'.format(click)].mean(),
            'stdev_dt': click_df['click{}_dt'.format(click)].std(),
            'min_dt': click_df['click{}_dt'.format(click)].min(),
            'max_dt': click_df['click{}_dt'.format(click)].max(),
        })
    cpdf = pd.DataFrame(click_param_dict_list)
    return cpdf


def run_autoclicker(cpdf, iterations):

    clicks_per_cycle = len(cpdf)

    # set controller object
    mouse = Controller()

    # try a few times
    for i in range(iterations):
        for click in range(clicks_per_cycle):

            # get params for click
            cx = cpdf.iloc[click]['mean_x']
            cy = cpdf.iloc[click]['mean_y']
            scalex = cpdf.iloc[click]['stdev_x']
            scaley = cpdf.iloc[click]['stdev_y']
            dx_min = np.abs(cpdf.iloc[click]['mean_x'] - cpdf.iloc[click]['min_x'])
            dx_max = np.abs(cpdf.iloc[click]['mean_x'] - cpdf.iloc[click]['max_x'])
            dy_min = np.abs(cpdf.iloc[click]['mean_y'] - cpdf.iloc[click]['min_y'])
            dy_max = np.abs(cpdf.iloc[click]['mean_y'] - cpdf.iloc[click]['max_y'])
            bound_x = min(dx_min, dx_max)
            bound_y = min(dy_min, dy_max)

            # sample for click xy
            posx, posy = utils.sample_action_xy_position(locx=cx, locy=cy, scalex=scalex, scaley=scaley, bound_x=bound_x, bound_y=bound_y)

            # get params for delay after click
            cdt = cpdf.iloc[click]['mean_dt']
            scaledt = cpdf.iloc[click]['stdev_dt']
            min_delay = cpdf.iloc[click]['min_dt']
            max_delay = cpdf.iloc[click]['max_dt']
            delay = utils.sample_action_delay(mean=cdt, scale=scaledt, min_delay=min_delay, max_delay=max_delay)

            # get arc for mouse movement from current position to next
            # p0 = np.array(mouse.position)
            p0 = np.array(mouse.position) / 1.5
            p1 = (posx, posy)
            curvature = np.random.uniform(-0.3,0.3)
            overshoot = np.random.uniform(-0.4, 0.4)
            arc = utils.make_arc(p0=p0, p1=p1, curvature=curvature, randomness=0.9, n_points=20, overshoot=overshoot)

            # move mouse
            print('moving from ({},{}) to: ({},{})'.format(p0[0], p0[1], p1[0], p1[1]))
            for t in range(0, arc.shape[0]):
                # mouse.position = (arc[t,0], arc[t,1])
                mouse.position = (arc[t,0]*1.5, arc[t,1]*1.5)
                
                
                # slightly random sleep time to simulate some trajectories taking longer/shorter
                sleeptime = 0.0001
                # if np.random.rand()
                time.sleep(0.0001)
                

            # predelay looks more normal to me
            predelay = utils.sample_action_delay(mean=cdt/3, scale=scaledt, min_delay=min_delay/2, max_delay=max_delay/2)
            time.sleep(predelay)

            # click
            pyautogui.click()

            # delay
            # fudge = 0.6
            fudge = 1.
            print('sleeping {}s'.format(delay*fudge)) # fudge factor
            time.sleep(delay*fudge)


if __name__ == '__main__':

    # example recording session:
    # cpdf = example_data_extraction_from_utils(num_calibration_events=40)
    # save
    # cpdf.to_csv('data/temp_data.csv')

    # example playback session
    cpdf = pd.read_csv('data/20251104_highalc.csv')
    # cpdf = pd.read_csv('data/temp_data.csv')
    run_autoclicker(cpdf=cpdf, iterations=300)