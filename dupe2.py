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

            # hack https://stackoverflow.com/questions/36381225/tkinter-not-recognizing-screen-resolution-correctly
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2) # your windows version should >= 8.1,it will raise exception.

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
        
        # Fit splines if requested
        splines = {}
        if show_splines:
            splines = self.fit_spline_to_trajectory(
                data, 
                smoothing_factor=spline_smoothing,
                spline_degree=spline_degree
            )
        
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
                    label=f'Trajectory {traj_id} (points)')
            
            # Plot trajectory as connected line (lighter)
            plt.plot(x_coords, y_coords, '-', 
                    color=color, 
                    alpha=0.3, 
                    linewidth=1)
            
            # Plot spline if available and requested
            if show_splines and traj_id in splines:
                spline_info = splines[traj_id]
                t_start, t_end = spline_info['time_range']
                
                # Generate high-resolution time points for smooth spline curve
                t_spline = np.linspace(t_start, t_end, spline_resolution)
                
                try:
                    x_spline = [spline_info['x_spline'](t) for t in t_spline]
                    y_spline = [spline_info['y_spline'](t) for t in t_spline]
                    
                    # Plot spline curve (thicker, more opaque)
                    plt.plot(x_spline, y_spline, '-', 
                            color=color, 
                            alpha=0.9, 
                            linewidth=2.5,
                            label=f'Trajectory {traj_id} (spline)')
                    
                except Exception as e:
                    print(f"Error plotting spline for trajectory {traj_id}: {e}")
            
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

    def replay_trajectory(self, data: List[Dict[str, Any]], 
                     speed_multiplier: float = 1.0, 
                     smooth: bool = False,
                     trajectory_id: int = None) -> None:
        """
        Replay a recorded mouse trajectory by moving the mouse cursor according to relative_time.
        
        Args:
            data: List of tracking dictionaries to replay
            speed_multiplier: Speed multiplier for replay (1.0 = original speed, 2.0 = double speed, etc.)
            smooth: If True, use smoother interpolation between points
            trajectory_id: If specified, only replay this trajectory ID (None = replay all)
        """
        if not data:
            print("No data to replay")
            return
        
        # Filter data by trajectory_id if specified
        if trajectory_id is not None:
            data = [point for point in data if point['trajectory_id'] == trajectory_id]
            if not data:
                print(f"No data found for trajectory_id {trajectory_id}")
                return
        
        # Group data by trajectory_id for sequential replay
        trajectories = {}
        for point in data:
            traj_id = point['trajectory_id']
            if traj_id not in trajectories:
                trajectories[traj_id] = []
            trajectories[traj_id].append(point)
        
        # Sort each trajectory by relative_time
        for traj_id in trajectories:
            trajectories[traj_id].sort(key=lambda x: x['relative_time'])
        
        mouse_controller = mouse.Controller()
        
        print(f"Replaying {len(trajectories)} trajectory(ies) at {speed_multiplier}x speed...")
        print("Press Ctrl+C to stop replay")
        
        try:
            for traj_id, trajectory_points in trajectories.items():
                if len(trajectory_points) < 1:
                    print(f"Skipping trajectory {traj_id} - no data points")
                    continue
                    
                print(f"Replaying trajectory {traj_id} ({len(trajectory_points)} points)")
                
                # Move to starting position immediately
                start_point = trajectory_points[0]
                mouse_controller.position = (start_point['x_position'], start_point['y_position'])
                print(f"Starting at ({start_point['x_position']}, {start_point['y_position']})")
                
                # Record the actual start time of replay
                replay_start_time = time.time()
                
                # Replay each point according to its relative_time
                for point in trajectory_points:
                    target_time = point['relative_time'] / speed_multiplier
                    current_elapsed = time.time() - replay_start_time
                    
                    # Wait until we reach the target time for this point
                    sleep_duration = target_time - current_elapsed
                    if sleep_duration > 0:
                        if smooth and sleep_duration > 0.016:  # Only smooth if gap > ~60fps
                            # Smooth interpolation during the wait period
                            current_pos = mouse_controller.position
                            target_pos = (point['x_position'], point['y_position'])
                            
                            # Calculate steps for smooth movement (aim for ~60fps)
                            steps = max(1, int(sleep_duration * 60))
                            step_duration = sleep_duration / steps
                            
                            for step in range(steps):
                                t = (step + 1) / steps  # +1 to ensure we reach target
                                interp_x = int(current_pos[0] + (target_pos[0] - current_pos[0]) * t)
                                interp_y = int(current_pos[1] + (target_pos[1] - current_pos[1]) * t)
                                
                                mouse_controller.position = (interp_x, interp_y)
                                time.sleep(step_duration)
                        else:
                            # Direct sleep then movement
                            time.sleep(sleep_duration)
                            mouse_controller.position = (point['x_position'], point['y_position'])
                    else:
                        # We're behind schedule, move immediately
                        mouse_controller.position = (point['x_position'], point['y_position'])
                
                actual_duration = time.time() - replay_start_time
                expected_duration = trajectory_points[-1]['relative_time'] / speed_multiplier if trajectory_points else 0
                print(f"Completed trajectory {traj_id} in {actual_duration:.3f}s (expected: {expected_duration:.3f}s)")
                
                # Pause between trajectories if there are multiple
                if len(trajectories) > 1 and traj_id != max(trajectories.keys()):
                    print("Pausing 2 seconds before next trajectory...")
                    time.sleep(2.0)
                    
        except KeyboardInterrupt:
            print("\nReplay interrupted by user")
        except Exception as e:
            print(f"Error during replay: {e}")
        
        print("Replay completed")

    def replay_trajectory_with_preview(self, data: List[Dict[str, Any]], 
                                    speed_multiplier: float = 1.0,
                                    preview_duration: float = 3.0) -> None:
        """
        Replay trajectory with a visual preview before starting.
        
        Args:
            data: List of tracking dictionaries to replay
            speed_multiplier: Speed multiplier for replay
            preview_duration: How long to show preview in seconds
        """
        if not data:
            print("No data to replay")
            return
        
        # First, show a preview by plotting the trajectory
        print(f"Showing trajectory preview for {preview_duration} seconds...")
        self.plot_trajectories(data, "preview_trajectory.png")
        
        # Give user time to see the preview
        time.sleep(preview_duration)
        
        # Ask for confirmation
        try:
            response = input("Start replay? (y/n): ").lower()
            if response == 'y':
                self.replay_trajectory(data, speed_multiplier)
            else:
                print("Replay cancelled")
        except KeyboardInterrupt:
            print("\nReplay cancelled")

                
    def load_trajectory_data(self, filename: str) -> List[Dict[str, Any]]:
        """
        Load trajectory data from a saved file.
        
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
                            'y_position': int(float(row['y_position']))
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


    def compare_spline_degrees_example():
        """Example: Compare different spline degrees"""
        tracker = MouseTracker()
        data = tracker.load_trajectory_data("mouse_tracking.csv")
        
        if not data:
            print("No data loaded!")
            return
        
        degrees = [1, 2, 3, 4, 5]  # Linear, quadratic, cubic, quartic, quintic
        
        plt.figure(figsize=(20, 4))
        
        for i, degree in enumerate(degrees):
            plt.subplot(1, len(degrees), i + 1)
            
            # Fit splines with this degree
            splines = tracker.fit_spline_to_trajectory(data, spline_degree=degree)
            
            # Plot with splines
            tracker.plot_trajectories(
                data, 
                show_splines=True, 
                spline_smoothing=0  # No additional smoothing to see pure degree effect
            )
            
            plt.title(f"Degree {degree} Spline")
        
        plt.tight_layout()
        plt.savefig("spline_degree_comparison.png", dpi=300, bbox_inches='tight')
        print("Spline degree comparison saved to spline_degree_comparison.png")
    
    
    def spline_analysis_example():
        """Example: Load trajectory data and perform spline analysis"""
        tracker = MouseTracker()
        
        # Load previously recorded trajectory data
        print("Loading trajectory data...")
        data = tracker.load_trajectory_data("mouse_tracking.csv")  # or .json
        
        if not data:
            print("No data loaded. Record some trajectories first!")
            return
        
        print(f"Loaded {len(data)} data points")
        
        # Fit splines to the data
        print("\nFitting splines...")
        splines = tracker.fit_spline_to_trajectory(
            data, 
            smoothing_factor=None,  # Automatic smoothing
            spline_degree=3  # Cubic splines
        )
        
        if not splines:
            print("No splines could be fitted")
            return
        
        # Plot trajectories with splines
        print("\nPlotting trajectories with splines...")
        tracker.plot_trajectories(
            data, 
            filename="trajectories_with_splines.png",
            show_splines=True,
            spline_resolution=500,  # High resolution for smooth curves
            spline_smoothing=None
        )
        
        # Print detailed spline information
        print("\nSpline Analysis Results:")
        print("=" * 50)
        
        for traj_id, info in splines.items():
            print(f"\nTrajectory {traj_id}:")
            print(f"  Original points: {info['original_points']}")
            print(f"  Time range: {info['time_range'][0]:.3f}s to {info['time_range'][1]:.3f}s")
            print(f"  Duration: {info['time_range'][1] - info['time_range'][0]:.3f}s")
            print(f"  Spline degree: {info['degree']}")
            print(f"  Original path length: {info['original_length']:.1f} pixels")
            print(f"  Spline path length: {info['spline_length']:.1f} pixels")
            print(f"  Smoothness ratio: {info['spline_length']/info['original_length']:.3f}")
            print(f"  Smoothing factor: {info['smoothing_factor']:.3f}")
        
        # Optional: Generate synthetic data from splines
        print(f"\nGenerating synthetic trajectory data from splines...")
        synthetic_data = generate_synthetic_trajectory_from_splines(splines, points_per_second=100)
        
        if synthetic_data:
            print(f"Generated {len(synthetic_data)} synthetic points")
            
            # Save synthetic data
            tracker.save_tracking_data(synthetic_data, "synthetic_trajectory", "csv")
            
            # Plot comparison
            plt.figure(figsize=(15, 6))
            
            # Original data subplot
            plt.subplot(1, 2, 1)
            tracker.plot_trajectories(data, show_splines=False)
            plt.title("Original Trajectory Data")
            
            # Synthetic data subplot  
            plt.subplot(1, 2, 2)
            tracker.plot_trajectories(synthetic_data, show_splines=False)
            plt.title("Synthetic Data from Splines")
            
            plt.tight_layout()
            plt.savefig("trajectory_comparison.png", dpi=300, bbox_inches='tight')
            print("Comparison plot saved to trajectory_comparison.png")

    def fit_spline_to_trajectory(self, data: List[Dict[str, Any]] = None, 
                               smoothing_factor: float = None,
                               spline_degree: int = 3) -> Dict[int, Dict[str, Any]]:
        """
        Fit time-based splines to trajectory data using fit_time_based_splines_2d.
        
        Args:
            data: List of tracking dictionaries (if None, uses all stored trajectories)
            smoothing_factor: Smoothing factor for splines (None = automatic based on data noise)
            spline_degree: Degree of the splines (1-5, default 3 for cubic)
            
        Returns:
            Dictionary mapping trajectory_id to spline information:
            {
                trajectory_id: {
                    'x_spline': UnivariateSpline object for x(t),
                    'y_spline': UnivariateSpline object for y(t),
                    'time_range': (start_time, end_time),
                    'original_points': number of original points,
                    'degree': spline degree used,
                    'smoothing_factor': actual smoothing factor used,
                    'original_length': total path length of original trajectory,
                    'spline_length': total path length of spline curve
                }
            }
        """
        if data is None:
            data = self.all_trajectories
        
        if not data:
            print("No data available for spline fitting")
            return {}
        
        # Group data by trajectory_id
        trajectories = {}
        for point in data:
            traj_id = point['trajectory_id']
            if traj_id not in trajectories:
                trajectories[traj_id] = []
            trajectories[traj_id].append(point)
        
        # Sort each trajectory by relative_time
        for traj_id in trajectories:
            trajectories[traj_id].sort(key=lambda x: x['relative_time'])
        
        splines = {}
        
        for traj_id, points in trajectories.items():
            if len(points) < spline_degree + 1:
                print(f"Skipping trajectory {traj_id}: need at least {spline_degree + 1} points for degree {spline_degree} spline")
                continue
            
            # Extract time and position arrays
            times = np.array([p['relative_time'] for p in points])
            x_coords = np.array([p['x_position'] for p in points])
            y_coords = np.array([p['y_position'] for p in points])
            
            # Calculate automatic smoothing if not provided
            if smoothing_factor is None:
                # Calculate noise level based on second derivatives
                if len(points) >= 3:
                    dx = np.diff(x_coords)
                    dy = np.diff(y_coords)
                    d2x = np.diff(dx)
                    d2y = np.diff(dy)
                    noise_level = np.sqrt(np.mean(d2x**2 + d2y**2))
                    auto_smoothing = len(points) * noise_level * 0.1
                else:
                    auto_smoothing = 0.0
            else:
                auto_smoothing = smoothing_factor
            
            try:
                # Fit splines using the time-based approach
                x_spline, y_spline = fit_time_based_splines_2d(
                    times, x_coords, y_coords, 
                    smoothing=auto_smoothing, 
                    degree=min(spline_degree, len(points) - 1)
                )
                
                # Calculate original path length
                original_length = 0.0
                for i in range(1, len(points)):
                    dx = x_coords[i] - x_coords[i-1]
                    dy = y_coords[i] - y_coords[i-1]
                    original_length += np.sqrt(dx**2 + dy**2)
                
                # Calculate spline path length (approximate using high-resolution sampling)
                t_fine = np.linspace(times[0], times[-1], len(points) * 10)
                x_fine = x_spline(t_fine)
                y_fine = y_spline(t_fine)
                
                spline_length = 0.0
                for i in range(1, len(t_fine)):
                    dx = x_fine[i] - x_fine[i-1]
                    dy = y_fine[i] - y_fine[i-1]
                    spline_length += np.sqrt(dx**2 + dy**2)
                
                # Store spline information
                splines[traj_id] = {
                    'x_spline': x_spline,
                    'y_spline': y_spline,
                    'time_range': (times[0], times[-1]),
                    'original_points': len(points),
                    'degree': min(spline_degree, len(points) - 1),
                    'smoothing_factor': auto_smoothing,
                    'original_length': original_length,
                    'spline_length': spline_length
                }
                
                print(f"Fitted splines for trajectory {traj_id}: {len(points)} points, "
                    f"degree {splines[traj_id]['degree']}, smoothing {auto_smoothing:.3f}")
                
            except Exception as e:
                print(f"Error fitting splines for trajectory {traj_id}: {e}")
                continue
        
        if splines:
            print(f"Successfully fitted splines for {len(splines)} trajectory(ies)")
        else:
            print("No splines could be fitted")
        
        return splines
    
import numpy as np
from scipy.interpolate import UnivariateSpline, splrep, splev
from typing import Tuple, Optional

def perturb_spline_trajectory(x_spline: UnivariateSpline, 
                            y_spline: UnivariateSpline, 
                            time_range: Tuple[float, float],
                            perturbation_strength: float = 0.1,
                            preserve_endpoints: bool = True,
                            smoothing_factor: float = None,
                            random_seed: Optional[int] = None) -> Tuple[UnivariateSpline, UnivariateSpline]:
    """
    Generate new splines with small smooth deviations from the original trajectory
    while preserving start and end points.
    
    Args:
        x_spline: Original UnivariateSpline for x coordinates
        y_spline: Original UnivariateSpline for y coordinates  
        time_range: (start_time, end_time) tuple
        perturbation_strength: Controls deviation magnitude (0.0-1.0, where 0.1 = 10% of trajectory range)
        preserve_endpoints: If True, ensures start/end points remain unchanged
        smoothing_factor: Smoothing for new splines (None = automatic)
        random_seed: Seed for reproducible perturbations
        
    Returns:
        Tuple of (new_x_spline, new_y_spline) with smooth deviations
    """
    if random_seed is not None:
        np.random.seed(random_seed)
    
    t_start, t_end = time_range
    
    # Sample the original splines at high resolution
    num_samples = max(50, int((t_end - t_start) * 100))  # At least 50 points, or 100/second
    t_samples = np.linspace(t_start, t_end, num_samples)
    
    x_original = x_spline(t_samples)
    y_original = y_spline(t_samples)
    
    # Calculate trajectory extents for scaling perturbations
    x_range = np.max(x_original) - np.min(x_original)
    y_range = np.max(y_original) - np.min(y_original)
    trajectory_scale = max(x_range, y_range)
    
    # Generate smooth random perturbations
    # Use multiple frequency components for natural-looking deviations
    perturbations_x = np.zeros_like(t_samples)
    perturbations_y = np.zeros_like(t_samples)
    
    # Add multiple sine/cosine waves at different frequencies
    frequencies = [0.5, 1.0, 2.0, 3.0]  # Different frequency components
    amplitudes = [0.6, 0.3, 0.08, 0.02]  # Decreasing amplitudes for higher frequencies
    
    duration = t_end - t_start
    for freq, amp in zip(frequencies, amplitudes):
        # Random phase and amplitude scaling for each frequency component
        phase_x = np.random.uniform(0, 2*np.pi)
        phase_y = np.random.uniform(0, 2*np.pi)
        amp_scale_x = np.random.uniform(0.5, 1.5)
        amp_scale_y = np.random.uniform(0.5, 1.5)
        
        # Create smooth perturbations
        wave_x = amp * amp_scale_x * np.sin(2*np.pi * freq * (t_samples - t_start) / duration + phase_x)
        wave_y = amp * amp_scale_y * np.cos(2*np.pi * freq * (t_samples - t_start) / duration + phase_y)
        
        perturbations_x += wave_x
        perturbations_y += wave_y
    
    # Scale perturbations by strength and trajectory size
    perturbations_x *= perturbation_strength * trajectory_scale
    perturbations_y *= perturbation_strength * trajectory_scale
    
    # Apply endpoint preservation
    if preserve_endpoints:
        # Create a tapering function that goes to 0 at endpoints
        # Use a smooth transition (raised cosine window)
        taper_fraction = 0.1  # Taper over 10% of trajectory at each end
        taper_length = int(taper_fraction * len(t_samples))
        
        if taper_length > 0:
            # Create tapering weights
            taper_weights = np.ones_like(t_samples)
            
            # Start tapering (cosine fade-in)
            for i in range(taper_length):
                weight = 0.5 * (1 - np.cos(np.pi * i / taper_length))
                taper_weights[i] = weight
            
            # End tapering (cosine fade-out)  
            for i in range(taper_length):
                weight = 0.5 * (1 - np.cos(np.pi * i / taper_length))
                taper_weights[-(i+1)] = weight
            
            # Apply tapering to perturbations
            perturbations_x *= taper_weights
            perturbations_y *= taper_weights
    
    # Create perturbed trajectories
    x_perturbed = x_original + perturbations_x
    y_perturbed = y_original + perturbations_y
    
    # Ensure exact endpoint preservation if requested
    if preserve_endpoints:
        x_perturbed[0] = x_original[0]
        x_perturbed[-1] = x_original[-1]
        y_perturbed[0] = y_original[0]
        y_perturbed[-1] = y_original[-1]
    
    # Fit new splines to the perturbed data
    if smoothing_factor is None:
        # Automatic smoothing based on perturbation level
        auto_smoothing = len(t_samples) * (perturbation_strength * trajectory_scale) * 0.1
    else:
        auto_smoothing = smoothing_factor
    
    try:
        # Create new splines
        x_spline_new = UnivariateSpline(t_samples, x_perturbed, s=auto_smoothing)
        y_spline_new = UnivariateSpline(t_samples, y_perturbed, s=auto_smoothing)
        
        # Verify endpoint preservation
        if preserve_endpoints:
            start_error_x = abs(x_spline_new(t_start) - x_spline(t_start))
            start_error_y = abs(y_spline_new(t_start) - y_spline(t_start))
            end_error_x = abs(x_spline_new(t_end) - x_spline(t_end))
            end_error_y = abs(y_spline_new(t_end) - y_spline(t_end))
            
            max_error = max(start_error_x, start_error_y, end_error_x, end_error_y)
            if max_error > 1.0:  # Error threshold in pixels
                print(f"Warning: Endpoint preservation error: {max_error:.2f} pixels")
        
        return x_spline_new, y_spline_new
        
    except Exception as e:
        print(f"Error creating perturbed splines: {e}")
        # Return original splines as fallback
        return x_spline, y_spline


def generate_perturbed_trajectory_variants(splines: Dict[int, Dict[str, Any]], 
                                         num_variants: int = 3,
                                         perturbation_strength: float = 0.1,
                                         preserve_endpoints: bool = True) -> Dict[int, List[Dict[str, Any]]]:
    """
    Generate multiple perturbed variants of each trajectory from fitted splines.
    
    Args:
        splines: Dictionary from fit_spline_to_trajectory
        num_variants: Number of perturbed variants to generate per trajectory
        perturbation_strength: Strength of perturbations (0.0-1.0)
        preserve_endpoints: Whether to preserve start/end points
        
    Returns:
        Dictionary mapping trajectory_id to list of variant spline dictionaries
    """
    variants = {}
    
    for traj_id, spline_info in splines.items():
        variants[traj_id] = []
        
        for variant_idx in range(num_variants):
            try:
                # Generate perturbed splines
                x_perturbed, y_perturbed = perturb_spline_trajectory(
                    spline_info['x_spline'],
                    spline_info['y_spline'], 
                    spline_info['time_range'],
                    perturbation_strength=perturbation_strength,
                    preserve_endpoints=preserve_endpoints,
                    random_seed=variant_idx + traj_id * 1000  # Reproducible but different seeds
                )
                
                # Create variant info dict
                variant_info = {
                    'x_spline': x_perturbed,
                    'y_spline': y_perturbed,
                    'time_range': spline_info['time_range'],
                    'original_trajectory_id': traj_id,
                    'variant_id': variant_idx,
                    'perturbation_strength': perturbation_strength,
                    'preserve_endpoints': preserve_endpoints
                }
                
                variants[traj_id].append(variant_info)
                
            except Exception as e:
                print(f"Error generating variant {variant_idx} for trajectory {traj_id}: {e}")
                continue
        
        print(f"Generated {len(variants[traj_id])} variants for trajectory {traj_id}")
    
    return variants


def plot_trajectory_variants(original_splines: Dict[int, Dict[str, Any]], 
                           variants: Dict[int, List[Dict[str, Any]]],
                           filename: str = "trajectory_variants.png",
                           figsize: tuple = (15, 10)) -> None:
    """
    Plot original trajectories alongside their perturbed variants.
    
    Args:
        original_splines: Original fitted splines
        variants: Generated variants from generate_perturbed_trajectory_variants
        filename: Output filename
        figsize: Figure size
    """
    import matplotlib.pyplot as plt
    
    fig, axes = plt.subplots(1, len(original_splines), figsize=figsize)
    if len(original_splines) == 1:
        axes = [axes]
    
    colors = plt.cm.Set3(np.linspace(0, 1, max(3, max(len(v) for v in variants.values()) + 1)))
    
    for idx, (traj_id, spline_info) in enumerate(original_splines.items()):
        ax = axes[idx] if len(original_splines) > 1 else axes[0]
        
        t_start, t_end = spline_info['time_range']
        t_plot = np.linspace(t_start, t_end, 300)
        
        # Plot original trajectory
        x_orig = spline_info['x_spline'](t_plot)
        y_orig = spline_info['y_spline'](t_plot)
        
        ax.plot(x_orig, y_orig, 'k-', linewidth=3, alpha=0.8, label='Original')
        ax.plot(x_orig[0], y_orig[0], 'go', markersize=10, markeredgecolor='darkgreen', 
                markeredgewidth=2, label='Start')
        ax.plot(x_orig[-1], y_orig[-1], 'ro', markersize=10, markeredgecolor='darkred', 
                markeredgewidth=2, label='End')
        
        # Plot variants
        if traj_id in variants:
            for var_idx, variant in enumerate(variants[traj_id]):
                x_var = variant['x_spline'](t_plot)
                y_var = variant['y_spline'](t_plot)
                
                ax.plot(x_var, y_var, '-', color=colors[var_idx + 1], 
                       linewidth=2, alpha=0.7, label=f'Variant {var_idx + 1}')
        
        ax.set_title(f'Trajectory {traj_id} Variants')
        ax.set_xlabel('X Position')
        ax.set_ylabel('Y Position')
        ax.grid(True, alpha=0.3)
        ax.legend()
        ax.set_aspect('equal')
    
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"Trajectory variants plot saved to {filename}")


# Example usage function
def perturbed_trajectory_example():
    """Example: Load trajectories, fit splines, and generate perturbed variants"""
    
    # This would typically be called from your MouseTracker class
    tracker = MouseTracker()
    
    # Load existing trajectory data
    data = tracker.load_trajectory_data("mouse_tracking.csv")
    
    if not data:
        print("No trajectory data found. Record some trajectories first!")
        return
    
    # Fit original splines
    original_splines = tracker.fit_spline_to_trajectory(data)
    
    if not original_splines:
        print("Could not fit splines to data")
        return
    
    # Generate perturbed variants
    variants = generate_perturbed_trajectory_variants(
        original_splines, 
        num_variants=5, 
        perturbation_strength=0.15,  # 15% perturbation
        preserve_endpoints=True
    )
    
    # Plot comparison
    plot_trajectory_variants(original_splines, variants, "perturbed_trajectories.png")
    
    # Generate synthetic data from one of the variants
    if variants:
        first_traj_id = next(iter(variants.keys()))
        first_variant = variants[first_traj_id][0]
        
        # Convert variant back to trajectory data format
        t_start, t_end = first_variant['time_range']
        t_synthetic = np.linspace(t_start, t_end, 100)
        
        synthetic_data = []
        for i, t in enumerate(t_synthetic):
            synthetic_point = {
                'trajectory_id': 999,  # Special ID for synthetic
                'timestamp': t + time.time(),
                'relative_time': t,
                'x_position': int(round(first_variant['x_spline'](t))),
                'y_position': int(round(first_variant['y_spline'](t)))
            }
            synthetic_data.append(synthetic_point)
        
        # Save synthetic variant
        tracker.save_tracking_data(synthetic_data, "perturbed_synthetic_trajectory", "csv")
        print("Saved synthetic perturbed trajectory data")


from scipy.interpolate import splprep, splev, UnivariateSpline, interp1d
def fit_time_based_splines_2d(times, x_points, y_points, smoothing=0, degree=3):
    """
    Fit separate splines for x(t) and y(t) as functions of time.
    Good when you have time-stamped trajectory data.
    
    Args:
        times: Array of time values
        x_points: Array of x coordinates
        y_points: Array of y coordinates
        smoothing: Smoothing factor
        degree: Degree of the splines
    
    Returns:
        x_spline, y_spline: Spline objects for x and y
    """
    x_spline = UnivariateSpline(times, x_points, s=smoothing, k=degree)
    y_spline = UnivariateSpline(times, y_points, s=smoothing, k=degree)
    
    return x_spline, y_spline


def generate_synthetic_trajectory_from_splines(splines: Dict[str, Any], points_per_second: float = 50, sigma: float=10) -> List[Dict[str, Any]]:
    """
    Generate synthetic trajectory data from fitted splines.
    
    Args:
        splines: Dictionary of spline data from fit_spline_to_trajectory
        points_per_second: Sampling rate for synthetic data
        
    Returns:
        List of synthetic trajectory points
    """
    synthetic_data = []
    
    for traj_id, spline_info in splines.items():
        t_start, t_end = spline_info['time_range']
        duration = t_end - t_start
        
        # Generate time points
        num_points = max(2, int(duration * points_per_second))
        time_points = np.linspace(t_start, t_end, num_points)
        
        # Generate positions from splines
        x_positions = spline_info['x_spline'](time_points)
        y_positions = spline_info['y_spline'](time_points)
        
        # Create synthetic data points
        for i, t in enumerate(time_points):

            # sample distribution for xy position
            xpos =  np.random.normal(x_positions[i], size=1, scale=sigma)
            ypos = np.random.normal(y_positions[i], size=1, scale=sigma)

            synthetic_point = {
                'trajectory_id': traj_id,
                'timestamp': t + time.time(),  # Fake absolute timestamp
                'relative_time': t,
                'x_position': int(xpos),
                'y_position': int(ypos)
            }
            synthetic_data.append(synthetic_point)
    
    return synthetic_data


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


def replay_example():
    """Example: Load and replay saved trajectories"""
    tracker = MouseTracker()
    
    # Load previously saved trajectory data
    print("Loading trajectory data from file...")
    data = tracker.load_trajectory_data("mouse_tracking.csv")  # or .json
    
    if data:
        print(f"Loaded {len(data)} data points")
        
        # Replay at original speed
        tracker.replay_trajectory(data, speed_multiplier=1.0)
        
        # Wait a moment, then replay at double speed
        print("\nReplaying at 2x speed in 5 seconds...")
        time.sleep(5)
        tracker.replay_trajectory(data, speed_multiplier=2.0)
    else:
        print("No data loaded - make sure to record some trajectories first!")


def track_and_replay_example():
    """Complete example: Record, save, plot, and replay"""
    tracker = MouseTracker(sampling_frequency=200.0)
    
    print("=== RECORDING PHASE ===")
    # Record trajectories
    all_data = tracker.track_multiple_trajectories(2)
    
    print("\n=== SAVING PHASE ===")
    # Save data
    tracker.save_tracking_data(format="csv")
    tracker.save_tracking_data(format="json")
    
    print("\n=== PLOTTING PHASE ===")
    # Plot trajectories
    tracker.plot_trajectories(filename="complete_workflow_plot.png")
    
    print("\n=== SUMMARY PHASE ===")
    # Print summary
    summary = tracker.get_trajectory_summary()
    print(f"Summary: {json.dumps(summary, indent=2)}")
    
    print("\n=== REPLAY PHASE ===")
    # Ask user if they want to replay
    try:
        response = input("\nWould you like to replay the trajectories? (y/n): ").lower()
        if response == 'y':
            print("Starting replay...")
            tracker.replay_trajectory(all_data, speed_multiplier=1, smooth=True)
    except KeyboardInterrupt:
        print("\nWorkflow completed")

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


def fit_spline_and_plot_example():

    # Load data and fit splines
    tracker = MouseTracker()
    data = tracker.load_trajectory_data("mouse_tracking.csv")

    # Fit cubic splines with automatic smoothing
    splines = tracker.fit_spline_to_trajectory(data, spline_degree=2)

    # Plot with splines
    tracker.plot_trajectories(data, show_splines=True, filename="trajectories_with_splines.png")


# Example usage function
def perturbed_trajectory_example():
    """Example: Load trajectories, fit splines, and generate perturbed variants"""
    
    # This would typically be called from your MouseTracker class
    tracker = MouseTracker()
    
    # Load existing trajectory data
    data = tracker.load_trajectory_data("mouse_tracking.csv")
    
    if not data:
        print("No trajectory data found. Record some trajectories first!")
        return
    
    # Fit original splines
    original_splines = tracker.fit_spline_to_trajectory(data)
    
    if not original_splines:
        print("Could not fit splines to data")
        return
    
    # Generate perturbed variants
    variants = generate_perturbed_trajectory_variants(
        original_splines, 
        num_variants=5, 
        perturbation_strength=0.10,  # 15% perturbation
        preserve_endpoints=True
    )
    
    # Plot comparison
    plot_trajectory_variants(original_splines, variants, "perturbed_trajectories.png")
    
    # Generate synthetic data from one of the variants
    if variants:
        first_traj_id = next(iter(variants.keys()))
        first_variant = variants[first_traj_id][0]
        
        # Convert variant back to trajectory data format
        t_start, t_end = first_variant['time_range']
        t_synthetic = np.linspace(t_start, t_end, 100)
        
        synthetic_data = []
        for i, t in enumerate(t_synthetic):
            synthetic_point = {
                'trajectory_id': 999,  # Special ID for synthetic
                'timestamp': t + time.time(),
                'relative_time': t,
                'x_position': int(np.round(first_variant['x_spline'](t))),
                'y_position': int(np.round(first_variant['y_spline'](t)))
            }
            synthetic_data.append(synthetic_point)
        
        # Save synthetic variant
        tracker.save_tracking_data(synthetic_data, "perturbed_synthetic_trajectory", "csv")
        print("Saved synthetic perturbed trajectory data")


if __name__ == "__main__":

    # Track click trajectories, then regenerate them
    # track_and_replay_example()
    
    # Uncomment to run other examples
    # single_trajectory_example() # track and save a trajectory()
    # multiple_trajectories_example() # track and save multiple trajectories
    # replay_example()
    # fit_spline_and_plot_example() # fit a spline to already-saved trajectories and plot it 
    # perturbed_trajectory_example()