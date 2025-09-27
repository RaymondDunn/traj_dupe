import time
from pynput import mouse
import threading
from typing import List, Dict, Any
import json
import csv
import matplotlib.pyplot as plt
import numpy as np
try:
    import tkinter as tk
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False

class MouseTracker:
    def __init__(self, sampling_frequency: float = 100.0):
        """
        Initialize mouse tracker with configurable sampling frequency.
        
        Args:
            sampling_frequency: Frequency in Hz for recording mouse position (default: 100Hz)
        """
        self.sampling_frequency = sampling_frequency
        self.sampling_interval = 1.0 / sampling_frequency
        self.trajectory_counter = 0
        self.all_trajectories = []
    
    def track_mouse_position(self) -> List[Dict[str, Any]]:
        """
        Tracks mouse position between two clicks.
        
        Returns:
            List of dictionaries, each containing:
            {
                'trajectory_id': int,
                'timestamp': float,
                'relative_time': float,
                'x_position': int,
                'y_position': int
            }
        """
        tracking_data = []
        tracking_active = False
        tracking_thread = None
        stop_tracking = threading.Event()
        start_time = None
        
        def record_position():
            """Continuously record mouse position while tracking is active"""
            nonlocal start_time
            while not stop_tracking.is_set() and tracking_active:
                current_pos = mouse.Controller().position
                timestamp = time.time()
                
                data_point = {
                    'trajectory_id': self.trajectory_counter,
                    'timestamp': timestamp,
                    'relative_time': timestamp - start_time,
                    'x_position': current_pos[0],
                    'y_position': current_pos[1]
                }
                tracking_data.append(data_point)
                
                time.sleep(self.sampling_interval)
        
        def on_click(x, y, button, pressed):
            nonlocal tracking_active, tracking_thread, start_time
            
            if pressed and button == mouse.Button.left:  # Only on left click press
                if not tracking_active:
                    # Start tracking
                    self.trajectory_counter += 1
                    start_time = time.time()
                    print(f"Started tracking trajectory {self.trajectory_counter} at ({x}, {y})")
                    print(f"Sampling at {self.sampling_frequency} Hz")
                    tracking_active = True
                    tracking_data.clear()  # Clear any previous data
                    
                    # Start the recording thread if not already running
                    if tracking_thread is None or not tracking_thread.is_alive():
                        stop_tracking.clear()
                        tracking_thread = threading.Thread(target=record_position, daemon=True)
                        tracking_thread.start()
                        
                else:
                    # Stop tracking
                    print(f"Stopped tracking trajectory {self.trajectory_counter} at ({x}, {y})")
                    tracking_active = False
                    print(f"Recorded {len(tracking_data)} data points")
                    return False  # Stop the listener
        
        print(f"Click once to start tracking (sampling at {self.sampling_frequency} Hz), click again to stop...")
        
        # Set up mouse listener
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()
        
        # Stop the recording thread
        stop_tracking.set()
        if tracking_thread and tracking_thread.is_alive():
            tracking_thread.join()
        
        # Store this trajectory in the collection
        if tracking_data:
            self.all_trajectories.extend(tracking_data)
        
        return tracking_data
    
    def track_multiple_trajectories(self, num_trajectories: int) -> List[Dict[str, Any]]:
        """
        Track multiple trajectories in sequence.
        
        Args:
            num_trajectories: Number of trajectories to record
            
        Returns:
            List of all recorded data points from all trajectories
        """
        all_data = []
        
        for i in range(num_trajectories):
            print(f"\n--- Trajectory {i + 1} of {num_trajectories} ---")
            trajectory_data = self.track_mouse_position()
            all_data.extend(trajectory_data)
            
            if i < num_trajectories - 1:
                print("Ready for next trajectory...")
        
        return all_data
    
    def save_tracking_data(self, data: List[Dict[str, Any]] = None, 
                          filename: str = "mouse_tracking", 
                          format: str = "csv") -> None:
        """
        Save tracking data to file.
        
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
                fieldnames = ['trajectory_id', 'timestamp', 'relative_time', 'x_position', 'y_position']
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
    
    def get_trajectory_summary(self, data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Get summary statistics for tracked trajectories.
        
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
            'trajectories': {}
        }
        
        for traj_id, points in trajectories.items():
            traj_summary = {
                'num_points': len(points),
                'duration': points[-1]['relative_time'] if points else 0,
                'start_position': (points[0]['x_position'], points[0]['y_position']) if points else None,
                'end_position': (points[-1]['x_position'], points[-1]['y_position']) if points else None,
                'distance_traveled': 0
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
                         figsize: tuple = (12, 8)) -> None:
        """
        Plot xy trajectories on a scatter plot with screen resolution axes.
        
        Args:
            data: List of tracking dictionaries (if None, uses all stored trajectories)
            filename: Output filename for PNG
            figsize: Figure size in inches (width, height)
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
            
            # Plot trajectory as connected line
            plt.plot(x_coords, y_coords, 'o-', 
                    color=colors[i % len(colors)], 
                    alpha=0.7, 
                    markersize=2,
                    linewidth=1,
                    label=f'Trajectory {traj_id}')
            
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
        
        # Optionally show the plot
        # plt.show()
        # return summary
        print('Saving data at: {}'.format(filename))


# Example usage functions
def single_trajectory_example():
    """Example: Track a single trajectory"""
    tracker = MouseTracker(sampling_frequency=50.0)  # 50 Hz sampling
    
    # Track one trajectory
    data = tracker.track_mouse_position()
    
    # Save data
    tracker.save_tracking_data(data, "single_trajectory", "csv")
    tracker.save_tracking_data(data, "single_trajectory", "json")
    
    # Plot trajectories
    tracker.plot_trajectories(data, "single_trajectory_plot.png")
    
    # Print summary
    summary = tracker.get_trajectory_summary(data)
    print(f"\nSummary: {json.dumps(summary, indent=2)}")


def multiple_trajectories_example(num_trajectories=3):
    """Example: Track multiple trajectories"""
    tracker = MouseTracker(sampling_frequency=200.0)  # 100 Hz sampling
    
    # Track 3 trajectories
    all_data = tracker.track_multiple_trajectories(num_trajectories=num_trajectories)
    
    # Save all data
    tracker.save_tracking_data(format="csv")
    
    # Plot all trajectories
    tracker.plot_trajectories(filename="multiple_trajectories_plot.png")
    
    # Print summary
    summary = tracker.get_trajectory_summary()
    print(f"\nOverall Summary: {json.dumps(summary, indent=2)}")


if __name__ == "__main__":
    # Run single trajectory example
    # single_trajectory_example()
    
    # Uncomment to run multiple trajectories example
    multiple_trajectories_example(num_trajectories=3)