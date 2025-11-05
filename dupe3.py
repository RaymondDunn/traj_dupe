import time
from pynput import mouse
import threading
from typing import List, Dict, Any
import json
import csv
import matplotlib.pyplot as plt
import numpy as np
import os
from datetime import datetime

# Screenshot imports
try:
    from PIL import ImageGrab
    SCREENSHOT_AVAILABLE = True
except ImportError:
    try:
        import pyautogui
        SCREENSHOT_AVAILABLE = True
    except ImportError:
        SCREENSHOT_AVAILABLE = False

try:
    import tkinter as tk
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False

class MouseTracker:
    def __init__(self, sampling_frequency: float = 100.0, screenshot_dir: str = "screenshots"):
        """
        Initialize mouse tracker with configurable sampling frequency and screenshot directory.
        
        Args:
            sampling_frequency: Frequency in Hz for recording mouse position (default: 100Hz)
            screenshot_dir: Directory to save screenshots (default: "screenshots")
        """
        self.sampling_frequency = sampling_frequency
        self.sampling_interval = 1.0 / sampling_frequency
        self.trajectory_counter = 0
        self.all_trajectories = []
        self.screenshot_dir = screenshot_dir
        
        # Tracking state variables (replaces nonlocal usage)
        self.tracking_active = False
        self.tracking_thread = None
        self.stop_tracking = threading.Event()
        self.start_time = None
        self.start_screenshot_path = None
        self.end_screenshot_path = None
        self.current_tracking_data = []
        
        # Create screenshot directory if it doesn't exist
        if SCREENSHOT_AVAILABLE:
            os.makedirs(screenshot_dir, exist_ok=True)
            print(f"Screenshots will be saved to: {os.path.abspath(screenshot_dir)}")
        else:
            print("Warning: Screenshot functionality unavailable. Install pillow or pyautogui.")
    
    def take_screenshot(self, filename: str = None) -> str:
        """
        Take a screenshot and save it to the screenshot directory.
        
        Args:
            filename: Custom filename (if None, generates timestamp-based name)
            
        Returns:
            Path to saved screenshot file
        """
        if not SCREENSHOT_AVAILABLE:
            print("Screenshot functionality not available")
            return None
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
            filename = f"screenshot_{timestamp}.png"
        
        filepath = os.path.join(self.screenshot_dir, filename)
        
        try:
            # Try PIL first (usually faster)
            try:
                screenshot = ImageGrab.grab()
                screenshot.save(filepath)
            except:
                # Fallback to pyautogui
                import pyautogui
                screenshot = pyautogui.screenshot()
                screenshot.save(filepath)
            
            return filepath
        except Exception as e:
            print(f"Error taking screenshot: {e}")
            return None
    
    def track_mouse_position(self, take_screenshots: bool = True, 
                           screenshot_on_start: bool = True, 
                           screenshot_on_end: bool = True) -> List[Dict[str, Any]]:
        """
        Tracks mouse position between two clicks, optionally taking screenshots.
        
        Args:
            take_screenshots: Whether to take screenshots during tracking
            screenshot_on_start: Take screenshot when tracking starts
            screenshot_on_end: Take screenshot when tracking ends
            
        Returns:
            List of dictionaries, each containing:
            {
                'trajectory_id': int,
                'timestamp': float,
                'relative_time': float,
                'x_position': int,
                'y_position': int,
                'start_screenshot': str (path to start screenshot),
                'end_screenshot': str (path to end screenshot)
            }
        """
        # Reset tracking state
        self.current_tracking_data = []
        self.tracking_active = False
        self.stop_tracking = threading.Event()
        self.start_time = None
        self.start_screenshot_path = None
        self.end_screenshot_path = None
        
        def record_position():
            """Continuously record mouse position while tracking is active"""
            while not self.stop_tracking.is_set() and self.tracking_active:
                current_pos = mouse.Controller().position
                timestamp = time.time()
                
                data_point = {
                    'trajectory_id': self.trajectory_counter,
                    'timestamp': timestamp,
                    'relative_time': timestamp - self.start_time,
                    'x_position': current_pos[0],
                    'y_position': current_pos[1]
                }
                self.current_tracking_data.append(data_point)
                
                time.sleep(self.sampling_interval)
        
        def on_click(x, y, button, pressed):
            if pressed and button == mouse.Button.left:  # Only on left click press
                if not self.tracking_active:
                    # Start tracking
                    self.trajectory_counter += 1
                    self.start_time = time.time()
                    
                    # Take start screenshot
                    if take_screenshots and screenshot_on_start:
                        screenshot_filename = f"traj_{self.trajectory_counter}_start.png"
                        self.start_screenshot_path = self.take_screenshot(screenshot_filename)
                        if self.start_screenshot_path:
                            print(f"Start screenshot saved: {self.start_screenshot_path}")
                    
                    print(f"Started tracking trajectory {self.trajectory_counter} at ({x}, {y})")
                    print(f"Sampling at {self.sampling_frequency} Hz")
                    self.tracking_active = True
                    self.current_tracking_data.clear()  # Clear any previous data
                    
                    # Start the recording thread if not already running
                    if self.tracking_thread is None or not self.tracking_thread.is_alive():
                        self.stop_tracking.clear()
                        self.tracking_thread = threading.Thread(target=record_position, daemon=True)
                        self.tracking_thread.start()
                        
                else:
                    # Stop tracking
                    print(f"Stopped tracking trajectory {self.trajectory_counter} at ({x}, {y})")
                    self.tracking_active = False
                    
                    # Take end screenshot
                    if take_screenshots and screenshot_on_end:
                        screenshot_filename = f"traj_{self.trajectory_counter}_end.png"
                        self.end_screenshot_path = self.take_screenshot(screenshot_filename)
                        if self.end_screenshot_path:
                            print(f"End screenshot saved: {self.end_screenshot_path}")
                    
                    print(f"Recorded {len(self.current_tracking_data)} data points")
                    return False  # Stop the listener
        
        print(f"Click once to start tracking (sampling at {self.sampling_frequency} Hz), click again to stop...")
        if take_screenshots:
            print("Screenshots will be taken at start and end of tracking")
        
        # Set up mouse listener
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()
        
        # Stop the recording thread
        self.stop_tracking.set()
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join()
        
        # Add screenshot paths to all data points in this trajectory
        if self.current_tracking_data:
            for data_point in self.current_tracking_data:
                data_point['start_screenshot'] = self.start_screenshot_path
                data_point['end_screenshot'] = self.end_screenshot_path
            
            self.all_trajectories.extend(self.current_tracking_data)
        
        return self.current_tracking_data.copy()
    
    def track_multiple_trajectories(self, num_trajectories: int, 
                                  take_screenshots: bool = True,
                                  screenshot_on_start: bool = True,
                                  screenshot_on_end: bool = True) -> List[Dict[str, Any]]:
        """
        Track multiple trajectories in sequence with optional screenshots.
        
        Args:
            num_trajectories: Number of trajectories to record
            take_screenshots: Whether to take screenshots during tracking
            screenshot_on_start: Take screenshot when each trajectory starts
            screenshot_on_end: Take screenshot when each trajectory ends
            
        Returns:
            List of all recorded data points from all trajectories
        """
        all_data = []
        
        for i in range(num_trajectories):
            print(f"\n--- Trajectory {i + 1} of {num_trajectories} ---")
            trajectory_data = self.track_mouse_position(
                take_screenshots=take_screenshots,
                screenshot_on_start=screenshot_on_start,
                screenshot_on_end=screenshot_on_end
            )
            all_data.extend(trajectory_data)
            
            if i < num_trajectories - 1:
                print("Ready for next trajectory...")
        
        return all_data
    
    def save_tracking_data(self, data: List[Dict[str, Any]] = None, 
                          filename: str = "mouse_tracking", 
                          format: str = "csv") -> None:
        """
        Save tracking data to file, including screenshot paths.
        
        Args:
            data: List of tracking dictionaries (if None, uses all stored trajectories)
            filename: Output filename (without extension)
            format: 'csv' or 'json'
        """
        if data is None:
            data = self.all_trajectories
        
        if not data:
            print("No data to save")
            return
        
        if format.lower() == 'csv':
            filename_with_ext = f"{filename}.csv"
            with open(filename_with_ext, 'w', newline='') as csvfile:
                fieldnames = ['trajectory_id', 'timestamp', 'relative_time', 'x_position', 'y_position', 
                             'start_screenshot', 'end_screenshot']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
            
        elif format.lower() == 'json':
            filename_with_ext = f"{filename}.json"
            with open(filename_with_ext, 'w') as jsonfile:
                json.dump(data, jsonfile, indent=2)
        
        else:
            raise ValueError("Format must be 'csv' or 'json'")
        
        print(f"Data saved to {filename_with_ext}")
    
    def load_trajectory_data(self, filename: str) -> List[Dict[str, Any]]:
        """
        Load trajectory data from a saved file, including screenshot paths.
        
        Args:
            filename: Name of the file to load (should include .csv or .json extension)
            
        Returns:
            List of tracking dictionaries loaded from file
        """
        data = []
        
        try:
            if filename.endswith('.csv'):
                with open(filename, 'r', newline='') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        # Convert string values back to appropriate types
                        data_point = {
                            'trajectory_id': int(row['trajectory_id']),
                            'timestamp': float(row['timestamp']),
                            'relative_time': float(row['relative_time']),
                            'x_position': int(float(row['x_position'])),
                            'y_position': int(float(row['y_position'])),
                            'start_screenshot': row.get('start_screenshot', ''),
                            'end_screenshot': row.get('end_screenshot', '')
                        }
                        data.append(data_point)
                        
            elif filename.endswith('.json'):
                with open(filename, 'r') as jsonfile:
                    data = json.load(jsonfile)
                    # Ensure proper types (JSON might have loaded as different types)
                    for point in data:
                        point['trajectory_id'] = int(point['trajectory_id'])
                        point['timestamp'] = float(point['timestamp'])
                        point['relative_time'] = float(point['relative_time'])
                        point['x_position'] = int(point['x_position'])
                        point['y_position'] = int(point['y_position'])
                        # Screenshot paths are already strings
            else:
                print(f"Unsupported file format. Use .csv or .json files.")
                return []
                
        except FileNotFoundError:
            print(f"File {filename} not found.")
            return []
        except Exception as e:
            print(f"Error loading file {filename}: {e}")
            return []
        
        print(f"Successfully loaded {len(data)} data points from {filename}")
        return data
    
    def get_trajectory_summary(self, data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Get summary statistics for tracked trajectories, including screenshot info.
        
        Args:
            data: List of tracking dictionaries (if None, uses all stored trajectories)
            
        Returns:
            Dictionary with summary statistics
        """
        if data is None:
            data = self.all_trajectories
        
        if not data:
            return {"message": "No data available"}
        
        # Group data by trajectory_id
        trajectories = {}
        for point in data:
            traj_id = point['trajectory_id']
            if traj_id not in trajectories:
                trajectories[traj_id] = []
            trajectories[traj_id].append(point)
        
        summary = {
            'total_trajectories': len(trajectories),
            'total_data_points': len(data),
            'sampling_frequency': self.sampling_frequency,
            'screenshot_directory': self.screenshot_dir,
            'trajectories': {}
        }
        
        for traj_id, points in trajectories.items():
            traj_summary = {
                'num_points': len(points),
                'duration': points[-1]['relative_time'] if points else 0,
                'start_position': (points[0]['x_position'], points[0]['y_position']) if points else None,
                'end_position': (points[-1]['x_position'], points[-1]['y_position']) if points else None,
                'distance_traveled': 0,
                'start_screenshot': points[0].get('start_screenshot', '') if points else '',
                'end_screenshot': points[0].get('end_screenshot', '') if points else ''
            }
            
            # Calculate total distance traveled
            if len(points) > 1:
                total_distance = 0
                for i in range(1, len(points)):
                    dx = points[i]['x_position'] - points[i-1]['x_position']
                    dy = points[i]['y_position'] - points[i-1]['y_position']
                    total_distance += (dx**2 + dy**2)**0.5
                traj_summary['distance_traveled'] = total_distance
            
            summary['trajectories'][traj_id] = traj_summary
            
        return summary
    
    def get_screen_resolution(self):
        """Get screen resolution for plot axes."""
        if TKINTER_AVAILABLE:
            # hack https://stackoverflow.com/questions/36381225/tkinter-not-recognizing-screen-resolution-correctly
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2) # your windows version should >= 8.1,it will raise exception.
            except:
                pass
            
            try:
                root = tk.Tk()
                screen_width = root.winfo_screenwidth()
                screen_height = root.winfo_screenheight()
                root.destroy()
                return screen_width, screen_height
            except:
                pass
        
        # Fallback to common resolution if tkinter fails
        print("Warning: Could not detect screen resolution, using 1920x1080 default")
        return 1920, 1080
    
    def plot_trajectories(self, data: List[Dict[str, Any]] = None, 
                        filename: str = "mouse_trajectories.png",
                        figsize: tuple = (12, 8),
                        show_splines: bool = False,
                        spline_resolution: int = 200,
                        spline_smoothing: float = None,
                        spline_degree: int = 3) -> None:
        """
        Plot xy trajectories on a scatter plot with screen resolution axes.
        
        Args:
            data: List of tracking dictionaries (if None, uses all stored trajectories)
            filename: Output filename for PNG
            figsize: Figure size in inches (width, height)
            show_splines: If True, fit and display splines over the trajectories
            spline_resolution: Number of points to use when drawing splines
            spline_smoothing: Smoothing factor for splines (None = automatic)
            spline_degree: Degree of the splines (1-5)
        """
        if data is None:
            data = self.all_trajectories
        
        if not data:
            print("No data to plot")
            return
        
        # Get screen resolution for axes
        screen_width, screen_height = self.get_screen_resolution()
        
        # Group data by trajectory_id
        trajectories = {}
        for point in data:
            traj_id = point['trajectory_id']
            if traj_id not in trajectories:
                trajectories[traj_id] = {'x': [], 'y': [], 'times': []}
            trajectories[traj_id]['x'].append(point['x_position'])
            trajectories[traj_id]['y'].append(point['y_position'])
            trajectories[traj_id]['times'].append(point['relative_time'])
        
        # Create the plot
        plt.figure(figsize=figsize)
        
        # Generate colors for different trajectories
        colors = plt.cm.tab10(np.linspace(0, 1, len(trajectories)))
        
        for i, (traj_id, traj_data) in enumerate(trajectories.items()):
            x_coords = traj_data['x']
            y_coords = traj_data['y']
            times = traj_data['times']
            
            color = colors[i % len(colors)]
            
            # Plot original trajectory points
            plt.plot(x_coords, y_coords, 'o', 
                    color=color, 
                    alpha=0.6, 
                    markersize=3,
                    label=f'Trajectory {traj_id}')
            
            # Plot trajectory as connected line (lighter)
            plt.plot(x_coords, y_coords, '-', 
                    color=color, 
                    alpha=0.3, 
                    linewidth=1)
            
            # Mark start and end points
            if x_coords and y_coords:
                # Start point (green circle)
                plt.plot(x_coords[0], y_coords[0], 'go', 
                        markersize=8, markeredgecolor='darkgreen', 
                        markeredgewidth=2, alpha=0.8)
                
                # End point (red square)
                plt.plot(x_coords[-1], y_coords[-1], 'rs', 
                        markersize=8, markeredgecolor='darkred', 
                        markeredgewidth=2, alpha=0.8)
        
        # Set up the plot
        plt.xlim(0, screen_width)
        plt.ylim(0, screen_height)
        plt.gca().invert_yaxis()  # Invert y-axis to match screen coordinates (0,0 at top-left)
        
        plt.xlabel('X Position (pixels)')
        plt.ylabel('Y Position (pixels)')
        plt.title(f'Mouse Trajectories\nScreen Resolution: {screen_width}x{screen_height}')
        plt.grid(True, alpha=0.3)
        
        # Add legend if multiple trajectories
        if len(trajectories) > 1:
            plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # Add custom legend for start/end markers
        from matplotlib.lines import Line2D
        custom_legend = [
            Line2D([0], [0], marker='o', color='green', linestyle='None', 
                  markersize=8, markeredgecolor='darkgreen', markeredgewidth=2, 
                  label='Start'),
            Line2D([0], [0], marker='s', color='red', linestyle='None', 
                  markersize=8, markeredgecolor='darkred', markeredgewidth=2, 
                  label='End')
        ]
        
        if len(trajectories) > 1:
            # Combine with trajectory legend
            handles, labels = plt.gca().get_legend_handles_labels()
            handles.extend(custom_legend)
            plt.legend(handles=handles, bbox_to_anchor=(1.05, 1), loc='upper left')
        else:
            plt.legend(handles=custom_legend, bbox_to_anchor=(1.05, 1), loc='upper left')
        
        plt.tight_layout()
        
        # Save the figure
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Trajectory plot saved to {filename}")


# Example usage functions with screenshots
def single_trajectory_with_screenshots_example():
    """Example: Track a single trajectory with screenshots"""
    tracker = MouseTracker(sampling_frequency=50.0, screenshot_dir="trajectory_screenshots")
    
    # Track one trajectory with screenshots
    data = tracker.track_mouse_position(
        take_screenshots=True,
        screenshot_on_start=True,
        screenshot_on_end=True
    )
    
    # Save data (includes screenshot paths)
    tracker.save_tracking_data(data, "trajectory_with_screenshots", "csv")
    
    # Plot trajectories
    tracker.plot_trajectories(data, "trajectory_with_screenshots_plot.png")
    
    # Print summary including screenshot info
    summary = tracker.get_trajectory_summary(data)
    print(f"\nSummary: {json.dumps(summary, indent=2)}")


def multiple_trajectories_with_screenshots_example():
    """Example: Track multiple trajectories with screenshots"""
    tracker = MouseTracker(sampling_frequency=100.0, screenshot_dir="multi_trajectory_screenshots")
    
    # Track multiple trajectories with screenshots
    all_data = tracker.track_multiple_trajectories(
        num_trajectories=3,
        take_screenshots=True,
        screenshot_on_start=True,
        screenshot_on_end=True
    )
    
    # Save all data
    tracker.save_tracking_data(format="csv")
    
    # Plot all trajectories
    tracker.plot_trajectories(filename="multi_trajectories_with_screenshots.png")
    
    # Print summary
    summary = tracker.get_trajectory_summary()
    print(f"\nOverall Summary: {json.dumps(summary, indent=2)}")


def screenshot_only_example():
    """Example: Take screenshots without trajectory tracking"""
    tracker = MouseTracker(screenshot_dir="manual_screenshots")
    
    print("Taking test screenshots...")
    
    # Take a few screenshots manually
    for i in range(3):
        screenshot_path = tracker.take_screenshot(f"manual_screenshot_{i+1}.png")
        print(f"Screenshot {i+1} saved to: {screenshot_path}")
        time.sleep(2)  # Wait 2 seconds between screenshots


if __name__ == "__main__":
    
    # Choose which example to run
    
    # Track single trajectory with screenshots
    single_trajectory_with_screenshots_example()
    
    # Uncomment to run other examples
    # multiple_trajectories_with_screenshots_example()
    # screenshot_only_example()