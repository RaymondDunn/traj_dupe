import pyautogui
from pynput import keyboard, mouse
import numpy as np
import time
import matplotlib.pyplot as plt

# Parameters for the Gaussian distribution
MEAN_DELAY = 0.0704  # Mean delay in seconds (100ms)
STD_DEV = 0.012    # Standard deviation in seconds (20ms)
MIN_DELAY = 0.029  # Minimum delay to prevent negative values
MAX_DELAY = 0.123

# Calibration state
calibration_mode = False
click_times = []
calibration_count = 0
target_calibration_clicks = 10

def get_random_delay():
    """Generate a random delay based on Gaussian distribution."""
    delay = np.random.normal(MEAN_DELAY, STD_DEV)
    if delay > MAX_DELAY:
        return get_random_delay()
    if delay < MIN_DELAY:
        return get_random_delay()
    # Ensure delay is not negative or too small
    return delay

def make_random_dist(iterations: int):

    delay_list = []
    for i in range(iterations):
        delay = get_random_delay()
        delay_list.append(delay)

    return delay_list
    


def perform_double_click():
    """Perform two mouse clicks with randomized delay."""
    delay = get_random_delay()
    print(f"Clicking... (delay: {delay:.4f}s)")
    
    # First click
    pyautogui.click()
    
    # Wait with random delay
    time.sleep(delay)
    
    # Second click
    pyautogui.click()
    print("Double-click completed!")

def calculate_parameters(delays):
    """Calculate mean and standard deviation from measured delays."""
    if len(delays) < 2:
        print("Not enough data to calculate parameters.")
        return None, None
    
    mean = np.mean(delays)
    std_dev = np.std(delays)
    
    return mean, std_dev

def on_click_calibration(x, y, button, pressed):
    """Callback for mouse clicks during calibration."""
    global calibration_mode, click_times, calibration_count, MEAN_DELAY, STD_DEV
    
    if not calibration_mode or not pressed:
        return
    
    current_time = time.time()
    click_times.append(current_time)
    calibration_count += 1
    
    print(f"Click {calibration_count}/{target_calibration_clicks * 2} recorded")
    
    # Check if we have enough clicks
    if calibration_count >= target_calibration_clicks * 2:
        # Calculate delays between consecutive clicks
        delays = []
        for i in range(0, len(click_times) - 1, 2):
            if i + 1 < len(click_times):
                delay = click_times[i + 1] - click_times[i]
                delays.append(delay)
        
        if delays:
            mean, std_dev = calculate_parameters(delays)
            if mean is not None:
                MEAN_DELAY = mean
                STD_DEV = std_dev
                
                print("\n" + "=" * 40)
                print("Calibration Complete!")
                print(f"Calculated Mean Delay: {MEAN_DELAY:.4f}s")
                print(f"Calculated Std Dev: {STD_DEV:.4f}s")
                print("=" * 40)
                print("\nReturning to trigger mode...")
                print("Press Alt to trigger double-click")
        
        # Reset calibration state
        calibration_mode = False
        click_times = []
        calibration_count = 0
        return False  # Stop listener

def calibrate(num_clicks=10):
    """Enter calibration mode to learn clicking pattern."""
    global calibration_mode, click_times, calibration_count, target_calibration_clicks
    
    calibration_mode = True
    click_times = []
    calibration_count = 0
    target_calibration_clicks = num_clicks
    
    print("\n" + "=" * 40)
    print("CALIBRATION MODE")
    print("=" * 40)
    print(f"Please perform {num_clicks} double-clicks")
    print("Click naturally with your normal double-click rhythm")
    print("=" * 40 + "\n")
    
    # Listen for mouse clicks
    with mouse.Listener(on_click=on_click_calibration) as listener:
        listener.join()

def on_press(key):
    """Callback function when a key is pressed."""
    global calibration_mode
    
    # Ignore key presses during calibration
    if calibration_mode:
        return
    
    try:
        # Check if Alt key is pressed
        # if key == keyboard.Key.alt_l or key == keyboard.Key.alt_r:
        # if key == keyboard.Key.alt_r:
        # if key == keyboard.Key.
        if hasattr(key, 'char') and key.char == '`':
            perform_double_click()
        # Press 'c' to enter calibration mode
        elif hasattr(key, 'char') and key.char == 'q':
            return False  # Stop keyboard listener to enter calibration
    except AttributeError:
        pass

def main():
    print("Double-Click Trigger Program")
    print("=" * 40)
    print(f"Initial Mean delay: {MEAN_DELAY}s")
    print(f"Initial Standard deviation: {STD_DEV}s")
    print("\nPress 'q' to calibrate (learn your clicking pattern)")
    print("Press [`] to trigger double-click")
    print("Press Ctrl+C to exit")
    print("=" * 40)
    
    try:
        while True:
            # Start listening to keyboard events
            with keyboard.Listener(on_press=on_press) as listener:
                listener.join()
            
            # If we get here, calibration was requested
            if not calibration_mode:  # Check if 'c' was pressed
                calibrate(10)
    except KeyboardInterrupt:
        print("\nProgram terminated.")

if __name__ == "__main__":
    main()