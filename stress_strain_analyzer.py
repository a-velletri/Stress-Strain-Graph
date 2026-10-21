"""
Stress-Strain Analysis Tool for Tensile Test Data
==================================================
This script processes Excel files containing tensile test data across multiple sheets.
For each sheet, it calculates normalized strain and stress, identifies the elastic
region, computes the elastic modulus, and generates annotated stress-strain plots.

Author: GitHub Copilot
Date: January 2026
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Global variable to store user selection mode
INTERACTIVE_MODE = False


def read_geometry_parameters(df):
    """
    Extract geometry parameters from the sheet.
    
    Expected locations:
    - H2 = "L0 [mm]", H3 = numeric value
    - I2 = "Area [mm²]", I3 = numeric value
    - J2 = "Thickness [mm]", J3 = numeric value
    
    Args:
        df: pandas DataFrame with the raw sheet data
        
    Returns:
        dict: Dictionary containing L0, Area, and Thickness values
    """
    try:
        # Read geometry values from specified cells
        # Note: pandas uses 0-based indexing, so row 3 is index 2
        L0 = float(df.iloc[2, 7])  # H3 (row 3, column H=7)
        Area = float(df.iloc[2, 8])  # I3 (row 3, column I=8)
        Thickness = float(df.iloc[2, 9])  # J3 (row 3, column J=9)
        
        return {
            'L0': L0,
            'Area': Area,
            'Thickness': Thickness
        }
    except Exception as e:
        print(f"Error reading geometry parameters: {e}")
        return None


def interactive_select_elastic_region(strain, stress, sheet_name):
    """
    Allow user to interactively select the elastic region by clicking two points.
    
    Args:
        strain: array of normalized strain values
        stress: array of stress values (MPa)
        sheet_name: name of the sheet for plot title
        
    Returns:
        tuple: (start_idx, end_idx, slope, r_squared, intercept) or None if cancelled
    """
    print(f"\n{'='*60}")
    print(f"INTERACTIVE SELECTION MODE - Sheet: {sheet_name}")
    print(f"{'='*60}")
    print("Instructions:")
    print("1. A plot window will open showing the stress-strain curve")
    print("2. Click TWO points to define the linear elastic region:")
    print("   - First click: START of linear region")
    print("   - Second click: END of linear region")
    print("3. Close the plot window when done")
    print(f"{'='*60}\n")
    
    # Create interactive plot
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.plot(strain, stress, 'b-', linewidth=2, label='Stress-Strain Curve')
    ax.set_xlabel('Normalized Strain [-]', fontsize=12, fontweight='bold')
    ax.set_ylabel('Stress [MPa]', fontsize=12, fontweight='bold')
    ax.set_title(f'SELECT LINEAR REGION - {sheet_name}\nClick 2 points (start and end)', 
                 fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.legend(fontsize=10)
    
    # Add instruction text on plot
    ax.text(0.5, 0.95, 'Click START point, then END point of linear region',
            transform=ax.transAxes, fontsize=11, verticalalignment='top',
            horizontalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='wheat', alpha=0.8))
    
    # Store selected points
    selected_points = []
    markers = []
    
    def onclick(event):
        if event.inaxes != ax:
            return
        
        if len(selected_points) >= 2:
            print("Already selected 2 points. Close the window to continue.")
            return
        
        # Find closest data point
        distances = np.sqrt((strain - event.xdata)**2 + 
                          ((stress - event.ydata) / np.max(stress) * np.max(strain))**2)
        closest_idx = np.argmin(distances)
        
        selected_points.append(closest_idx)
        
        # Plot marker
        marker = ax.plot(strain[closest_idx], stress[closest_idx], 
                        'ro' if len(selected_points) == 1 else 'go',
                        markersize=12, markeredgecolor='black', markeredgewidth=2,
                        label=f'{"START" if len(selected_points) == 1 else "END"} point')
        markers.append(marker)
        
        # Add text label
        ax.text(strain[closest_idx], stress[closest_idx], 
               f'  {"START" if len(selected_points) == 1 else "END"}',
               fontsize=10, fontweight='bold')
        
        print(f"Point {len(selected_points)} selected: Strain = {strain[closest_idx]:.6f}, "
              f"Stress = {stress[closest_idx]:.2f} MPa")
        
        if len(selected_points) == 2:
            # Draw line between points
            start_idx, end_idx = sorted(selected_points)
            ax.plot(strain[start_idx:end_idx+1], stress[start_idx:end_idx+1],
                   'r-', linewidth=3, alpha=0.7, label='Selected Region')
            
            # Compute and show elastic modulus
            slope, intercept, r_value, _, _ = stats.linregress(
                strain[start_idx:end_idx+1], stress[start_idx:end_idx+1]
            )
            r_squared = r_value ** 2
            
            ax.text(0.5, 0.88, f'Elastic Modulus E = {slope:.2f} MPa  |  R² = {r_squared:.4f}',
                   transform=ax.transAxes, fontsize=12, verticalalignment='top',
                   horizontalalignment='center', fontweight='bold',
                   bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.9))
            
            print(f"\nSelection complete!")
            print(f"  Region: points {start_idx} to {end_idx} ({end_idx-start_idx+1} points)")
            print(f"  Elastic Modulus E = {slope:.2f} MPa")
            print(f"  R² = {r_squared:.4f}")
            print(f"\nClose the plot window to continue...")
        
        ax.legend(fontsize=10)
        fig.canvas.draw()
    
    # Connect click event
    cid = fig.canvas.mpl_connect('button_press_event', onclick)
    
    plt.tight_layout()
    plt.show()
    
    # Disconnect event
    fig.canvas.mpl_disconnect(cid)
    
    # Process selection
    if len(selected_points) == 2:
        start_idx, end_idx = sorted(selected_points)
        
        # Calculate elastic modulus
        slope, intercept, r_value, _, _ = stats.linregress(
            strain[start_idx:end_idx+1], stress[start_idx:end_idx+1]
        )
        r_squared = r_value ** 2
        
        return (start_idx, end_idx, slope, r_squared, intercept)
    else:
        print("Selection cancelled or incomplete.")
        return None


def identify_elastic_region(strain, stress, r_squared_threshold=0.99, min_points=10, max_strain_pct=0.02):
    """
    Identify the linear elastic region of the stress-strain curve.
    
    Uses a sliding window approach to find the longest consecutive region
    where the linear fit has R² ≥ threshold.
    
    Args:
        strain: array of normalized strain values
        stress: array of stress values (MPa)
        r_squared_threshold: minimum R² value for linear region (default: 0.99)
        min_points: minimum number of points for valid region (default: 10)
        max_strain_pct: maximum strain percentage to consider (default: 0.02 or 2%)
         (automatic or interactive mode)
        if INTERACTIVE_MODE:
            elastic_region = interactive_select_elastic_region(normalized_strain, stress_mpa, sheet_name)
        else:
        Returns:
        tuple: (start_idx, end_idx, slope, r_squared) or None if not found
    """
    # Remove NaN values
    valid_mask = ~(np.isnan(strain) | np.isnan(stress))
    strain = strain[valid_mask]
    stress = stress[valid_mask]
    
    if len(strain) < min_points:
        return None
    
    # Only consider data up to max_strain_pct
    max_idx = np.where(strain <= max_strain_pct)[0]
    if len(max_idx) == 0:
        max_idx = len(strain)
    else:
        max_idx = max_idx[-1] + 1
    
    strain = strain[:max_idx]
    stress = stress[:max_idx]
    
    best_region = None
    best_length = 0
    
    # Try different starting points and window sizes
    for start in range(len(strain) - min_points + 1):
        for end in range(start + min_points, len(strain) + 1):
            # Perform linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                strain[start:end], stress[start:end]
            )
            
            r_squared = r_value ** 2
            
            # Check if this region meets criteria and is longer than previous best
            if r_squared >= r_squared_threshold and (end - start) > best_length:
                best_length = end - start
                best_region = (start, end, slope, r_squared, intercept)
    
    # If no region found with strict threshold, use a more relaxed approach
    if best_region is None:
        # Try with first 20-50% of data and find best R²
        end_idx = min(int(len(strain) * 0.5), len(strain))
        if end_idx >= min_points:
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                strain[:end_idx], stress[:end_idx]
            )
            r_squared = r_value ** 2
            best_region = (0, end_idx, slope, r_squared, intercept)
    
    return best_region


def manual_select_elastic_region(strain, stress, sheet_name):
    """
    Allow user to manually select the elastic region by clicking on the plot.
    
    Args:
        strain: array of normalized strain values
        stress: array of stress values (MPa)
        sheet_name: name of the sheet
        
    Returns:
        tuple: (start_idx, end_idx, slope, r_squared, intercept) or None if cancelled
    """
    import matplotlib.pyplot as plt
    from scipy import stats
    
    print(f"\n  Manual selection mode for sheet '{sheet_name}'")
    print("  Instructions:")
    print("    1. A plot will open showing the stress-strain curve")
    print("    2. LEFT-CLICK on TWO points to define the linear region")
    print("       - First click: start of linear region")
    print("       - Second click: end of linear region")
    print("    3. RIGHT-CLICK to remove the last selected point (undo)")
    print("    4. Close the plot window when done (after selecting 2 points)")
    print("  Waiting for selection...")
    
    selected_points = []
    selected_markers = []
    
    def onclick(event):
        if not event.inaxes:
            return
            
        # Right-click to remove last point
        if event.button == 3:  # Right mouse button
            if len(selected_points) > 0:
                selected_points.pop()
                if selected_markers:
                    marker = selected_markers.pop()
                    marker.remove()
                print(f"  Removed last point. Points remaining: {len(selected_points)}")
                # Redraw legend
                ax.legend([ax.lines[0]] + selected_markers, 
                         ['Data'] + [f'Point {i+1}: idx={selected_points[i]}' for i in range(len(selected_points))])
                fig.canvas.draw()
        
        # Left-click to add point
        elif event.button == 1 and len(selected_points) < 2:  # Left mouse button
            # Find closest point
            distances = np.sqrt((strain - event.xdata)**2 + (stress - event.ydata)**2)
            idx = np.argmin(distances)
            selected_points.append(idx)
            
            # Mark the selected point
            marker = ax.plot(strain[idx], stress[idx], 'ro', markersize=10)[0]
            selected_markers.append(marker)
            
            # Update legend
            ax.legend([ax.lines[0]] + selected_markers,
                     ['Data'] + [f'Point {i+1}: idx={selected_points[i]}' for i in range(len(selected_points))])
            fig.canvas.draw()
            
            print(f"  Selected point {len(selected_points)}: index {idx}")
            
            if len(selected_points) == 2:
                print(f"  ✓ Selected region: indices {selected_points[0]} to {selected_points[1]}")
                print(f"  You can now close the plot window to continue.")
    
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.plot(strain, stress, 'b-', linewidth=1.5, label='Data')
    ax.set_xlabel('Normalized Strain [-]', fontsize=12)
    ax.set_ylabel('Stress [MPa]', fontsize=12)
    ax.set_title(f'Select Linear Region: {sheet_name}\n(Click 2 points)', fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.legend()
    
    cid = fig.canvas.mpl_connect('button_press_event', onclick)
    plt.show()
    fig.canvas.mpl_disconnect(cid)
    
    if len(selected_points) == 2:
        start_idx = min(selected_points)
        end_idx = max(selected_points)
        
        # Perform linear regression on selected region
        slope, intercept, r_value, p_value, std_err = stats.linregress(
            strain[start_idx:end_idx], stress[start_idx:end_idx]
        )
        r_squared = r_value ** 2
        
        return (start_idx, end_idx, slope, r_squared, intercept)
    else:
        print("  Selection cancelled or incomplete.")
        return None


def process_sheet(df, sheet_name, manual_mode=False):
    """
    Process a single sheet from the Excel file.
    
    Args:
        df: pandas DataFrame containing the raw sheet data
        sheet_name: name of the sheet being processed
        manual_mode: if True, allow manual selection of elastic region
        
    Returns:
        tuple: (processed_df, elastic_modulus, r_squared, elastic_indices) or None
    """
    try:
        # Get geometry parameters
        geometry = read_geometry_parameters(df)
        if geometry is None:
            print(f"Warning: Could not read geometry parameters for sheet '{sheet_name}'")
            return None
        
        L0 = geometry['L0']
        Area = geometry['Area']
        
        print(f"\nProcessing sheet: {sheet_name}")
        print(f"  L0 = {L0:.2f} mm")
        print(f"  Area = {Area:.2f} mm²")
        
        # Read data starting from row 2 (0-based index 1) as header
        # Row 1 (index 0) is sample name, row 2 (index 1) is header
        data_df = pd.read_excel(
            df.name if hasattr(df, 'name') else None,
            sheet_name=sheet_name,
            header=1  # Use row 2 as header
        )
        
        # Keep only the first 3 columns (strain, force, time)
        # Column names from the original data
        original_cols = []
        for i in range(min(3, len(data_df.columns))):
            original_cols.append(data_df.columns[i])
        
        data_df = data_df.iloc[:, :3].copy()  # Keep only first 3 columns
        data_df.columns = original_cols if len(original_cols) == 3 else ['Column_0', 'Column_1', 'Column_2']
        
        # Extract columns (assuming first 3 columns are strain, force, time)
        # Convert to numeric, forcing errors to NaN
        raw_strain = pd.to_numeric(data_df.iloc[:, 0], errors='coerce').values  # First column
        raw_force = pd.to_numeric(data_df.iloc[:, 1], errors='coerce').values   # Second column
        
        # Remove any NaN values at the end
        valid_mask = ~(np.isnan(raw_strain) | np.isnan(raw_force))
        raw_strain = raw_strain[valid_mask]
        raw_force = raw_force[valid_mask]
        
        # Calculate normalized strain and stress
        normalized_strain = raw_strain / L0
        stress_mpa = raw_force / Area
        
        # Add calculated columns to the dataframe in positions E and F (columns 4 and 5, 0-indexed 3 and 4)
        # Ensure the calculated arrays match the dataframe length
        calc_strain = np.full(len(data_df), np.nan)
        calc_stress = np.full(len(data_df), np.nan)
        calc_strain[valid_mask] = normalized_strain
        calc_stress[valid_mask] = stress_mpa
        
        # Add empty column D (index 3) if needed to maintain Excel column structure
        data_df['Column_D'] = np.nan
        
        # Add calculated columns as E and F
        data_df['Normalized_Strain'] = calc_strain
        data_df['Stress_MPa'] = calc_stress
        
        # Identify elastic region (automatic or manual mode)
        if manual_mode:
            elastic_region = manual_select_elastic_region(normalized_strain, stress_mpa, sheet_name)
            if elastic_region is None:
                print(f"  Using automatic detection as fallback...")
                elastic_region = identify_elastic_region(normalized_strain, stress_mpa)
        else:
            elastic_region = identify_elastic_region(normalized_strain, stress_mpa)
        
        if elastic_region is None:
            print(f"  Warning: Could not identify elastic region for sheet '{sheet_name}'")
            return (data_df, None, None, None)
        
        start_idx, end_idx, elastic_modulus, r_squared, intercept = elastic_region
        
        print(f"  Elastic region: points {start_idx} to {end_idx}")
        print(f"  Elastic Modulus E = {elastic_modulus:.2f} MPa")
        print(f"  R² = {r_squared:.4f}")
        
        return (data_df, elastic_modulus, r_squared, (start_idx, end_idx, intercept))
        
    except Exception as e:
        print(f"Error processing sheet '{sheet_name}': {e}")
        import traceback
        traceback.print_exc()
        return None


def save_plot_script(strain, stress, elastic_indices, elastic_modulus, 
                    r_squared, sheet_name, output_path):
    """
    Save a Python script that can regenerate and customize the plot.
    
    Args:
        strain: array of normalized strain values
        stress: array of stress values (MPa)
        elastic_indices: tuple of (start_idx, end_idx, intercept) for elastic region
        elastic_modulus: computed elastic modulus (MPa)
        r_squared: R² value of the elastic region fit
        sheet_name: name of the sheet
        output_path: directory path where the script will be saved
    """
    try:
        script_file = output_path / f"{sheet_name}_edit_plot.py"
        
        # Prepare data for script
        if elastic_indices is not None:
            start_idx, end_idx, intercept = elastic_indices
            elastic_strain_start = start_idx
            elastic_strain_end = end_idx
        else:
            elastic_strain_start = 0
            elastic_strain_end = 0
            intercept = 0
        
        script_content = f'''"""!
Editable plot script for: {sheet_name}

You can modify this script to customize the plot:
- Change annotation_pos to move the elastic modulus box
  Options: 'upper right', 'upper left', 'lower right', 'lower left', or (x, y) coordinates
- Change xlim and ylim to set custom axis ranges: (min, max) or None for auto
- Modify colors, line styles, labels, etc.

Run this script with: python {sheet_name}_edit_plot.py
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ============================================================================
# CUSTOMIZATION SECTION - Edit these parameters to customize your plot
# ============================================================================

# Annotation position for elastic modulus
# Options: 'upper right', 'upper left', 'lower right', 'lower left', 
#          'auto', or tuple like (0.05, 25.0) for custom position
annotation_pos = 'auto'

# Axis limits (set to None for automatic scaling)
xlim = None  # Example: (0, 0.1) to show strain from 0 to 0.1
ylim = None  # Example: (0, 50) to show stress from 0 to 50 MPa

# Plot styling
figsize = (10, 7)  # Figure size in inches
data_color = 'b'  # Color for main data line
elastic_color = 'r'  # Color for elastic region
fit_color = 'r'  # Color for linear fit line
grid_style = '--'  # Grid line style
grid_alpha = 0.3  # Grid transparency

# Output settings
output_dpi = 300  # Resolution for saved image
output_filename = '{sheet_name}_stress_strain_custom.png'

# ============================================================================
# DATA SECTION - Raw data from analysis
# ============================================================================

# Full stress-strain data
strain_data = np.array({strain.tolist()})
stress_data = np.array({stress.tolist()})

# Elastic region indices
elastic_start = {elastic_strain_start}
elastic_end = {elastic_strain_end}

# Computed values
elastic_modulus = {elastic_modulus if elastic_modulus is not None else 0:.6f}
r_squared = {r_squared if r_squared is not None else 0:.6f}
intercept = {intercept:.6f}

sheet_name = "{sheet_name}"

# ============================================================================
# PLOTTING CODE - You can also modify this section for advanced customization
# ============================================================================

def create_plot():
    fig, ax = plt.subplots(figsize=figsize)
    
    # Plot full stress-strain curve
    ax.plot(strain_data, stress_data, color=data_color, linestyle='-', 
            linewidth=1.5, label='Experimental Data')
    
    # Highlight elastic region if available
    if elastic_modulus > 0 and elastic_end > elastic_start:
        elastic_strain = strain_data[elastic_start:elastic_end]
        elastic_stress = stress_data[elastic_start:elastic_end]
        
        # Plot elastic region points
        ax.plot(elastic_strain, elastic_stress, color=elastic_color, 
               marker='o', linestyle='', markersize=4, 
               label='Linear Elastic Region', alpha=0.6)
        
        # Plot linear fit line
        fit_strain = np.array([elastic_strain[0], elastic_strain[-1]])
        fit_stress = elastic_modulus * fit_strain + intercept
        ax.plot(fit_strain, fit_stress, color=fit_color, linestyle='--', 
               linewidth=2, label=f'Linear Fit (R²={{r_squared:.4f}})')
        
        # Add annotation with elastic modulus
        text_x = elastic_strain[len(elastic_strain)//2]
        text_y = elastic_stress[len(elastic_stress)//2]
        
        # Determine annotation position
        if annotation_pos == 'auto':
            xytext = (max(strain_data) * 0.6, max(stress_data) * 0.85)
        elif annotation_pos == 'upper right':
            xytext = (max(strain_data) * 0.7, max(stress_data) * 0.85)
        elif annotation_pos == 'upper left':
            xytext = (max(strain_data) * 0.05, max(stress_data) * 0.85)
        elif annotation_pos == 'lower right':
            xytext = (max(strain_data) * 0.7, max(stress_data) * 0.15)
        elif annotation_pos == 'lower left':
            xytext = (max(strain_data) * 0.05, max(stress_data) * 0.15)
        elif isinstance(annotation_pos, tuple):
            xytext = annotation_pos
        else:
            xytext = (text_x * 1.5, text_y * 1.2)
        
        ax.annotate(f'E = {{elastic_modulus:.2f}} MPa',
                   xy=(text_x, text_y),
                   xytext=xytext,
                   fontsize=12, fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.3'))
    
    # Labels and formatting
    ax.set_xlabel('Normalized Strain [-]', fontsize=12, fontweight='bold')
    ax.set_ylabel('Stress [MPa]', fontsize=12, fontweight='bold')
    ax.set_title(f'Stress-Strain Curve: {{sheet_name}}', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=grid_alpha, linestyle=grid_style)
    ax.legend(loc='best', fontsize=10)
    
    # Set axis limits if specified
    if xlim is not None:
        ax.set_xlim(xlim)
    if ylim is not None:
        ax.set_ylim(ylim)
    
    # Save plot
    plt.tight_layout()
    plt.savefig(output_filename, dpi=output_dpi, bbox_inches='tight')
    print(f"Plot saved: {{output_filename}}")
    
    # Show plot interactively
    plt.show()

if __name__ == "__main__":
    create_plot()
'''
        
        with open(script_file, 'w', encoding='utf-8') as f:
            f.write(script_content)
        
        print(f"  Editable script saved: {script_file.name}")
        
    except Exception as e:
        print(f"Warning: Could not save editable plot script: {e}")


def create_stress_strain_plot(strain, stress, elastic_indices, elastic_modulus, 
                              r_squared, sheet_name, output_path, 
                              annotation_pos='auto', xlim=None, ylim=None):
    """
    Generate and save a stress-strain plot with elastic region highlighted.
    
    Args:
        strain: array of normalized strain values
        stress: array of stress values (MPa)
        elastic_indices: tuple of (start_idx, end_idx, intercept) for elastic region
        elastic_modulus: computed elastic modulus (MPa)
        r_squared: R² value of the elastic region fit
        sheet_name: name of the sheet (used for plot title and filename)
        output_path: directory path where the plot will be saved
        annotation_pos: position for annotation - 'auto', 'upper right', 'upper left', 
                       'lower right', 'lower left', or tuple (x, y)
        xlim: tuple (xmin, xmax) for x-axis limits, None for auto
        ylim: tuple (ymin, ymax) for y-axis limits, None for auto
    """
    try:
        fig, ax = plt.subplots(figsize=(10, 7))
        
        # Plot full stress-strain curve
        ax.plot(strain, stress, 'b-', linewidth=1.5, label='Experimental Data')
        
        # Highlight elastic region if available
        if elastic_indices is not None:
            start_idx, end_idx, intercept = elastic_indices
            elastic_strain = strain[start_idx:end_idx]
            elastic_stress = stress[start_idx:end_idx]
            
            # Plot elastic region points
            ax.plot(elastic_strain, elastic_stress, 'ro', markersize=4, 
                   label='Linear Elastic Region', alpha=0.6)
            
            # Plot linear fit line
            fit_strain = np.array([elastic_strain[0], elastic_strain[-1]])
            fit_stress = elastic_modulus * fit_strain + intercept
            ax.plot(fit_strain, fit_stress, 'r--', linewidth=2, 
                   label=f'Linear Fit (R²={r_squared:.4f})')
            
            # Add annotation with elastic modulus
            text_x = elastic_strain[len(elastic_strain)//2]
            text_y = elastic_stress[len(elastic_stress)//2]
            
            # Determine annotation position
            if annotation_pos == 'auto':
                # Place annotation in upper right of the plot area
                xytext = (max(strain) * 0.6, max(stress) * 0.85)
            elif annotation_pos == 'upper right':
                xytext = (max(strain) * 0.7, max(stress) * 0.85)
            elif annotation_pos == 'upper left':
                xytext = (max(strain) * 0.05, max(stress) * 0.85)
            elif annotation_pos == 'lower right':
                xytext = (max(strain) * 0.7, max(stress) * 0.15)
            elif annotation_pos == 'lower left':
                xytext = (max(strain) * 0.05, max(stress) * 0.15)
            elif isinstance(annotation_pos, tuple):
                xytext = annotation_pos
            else:
                xytext = (text_x * 1.5, text_y * 1.2)
            
            ax.annotate(f'E = {elastic_modulus:.2f} MPa',
                       xy=(text_x, text_y),
                       xytext=xytext,
                       fontsize=12, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7),
                       arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.3'))
        
        # Labels and formatting
        ax.set_xlabel('Normalized Strain [-]', fontsize=12, fontweight='bold')
        ax.set_ylabel('Stress [MPa]', fontsize=12, fontweight='bold')
        ax.set_title(f'Stress-Strain Curve: {sheet_name}', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.legend(loc='best', fontsize=10)
        
        # Set axis limits if specified
        if xlim is not None:
            ax.set_xlim(xlim)
        if ylim is not None:
            ax.set_ylim(ylim)
        
        # Save plot
        output_file = output_path / f"{sheet_name}_stress_strain.png"
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  Plot saved: {output_file.name}")
        
        # Save an editable Python script to regenerate/customize this plot
        save_plot_script(strain, stress, elastic_indices, elastic_modulus, 
                        r_squared, sheet_name, output_path)
        
    except Exception as e:
        print(f"Error creating plot for sheet '{sheet_name}': {e}")
        import traceback
        traceback.print_exc()


def process_excel_file(input_file, output_file=None, manual_mode=False):
    """
    Main function to process an Excel file with multiple sheets.
    
    Args:
        input_file: path to the input Excel file
        output_file: path for the output Excel file (default: adds '_analyzed' to input name)
        manual_mode: if True, allows manual selection of elastic region for each sheet
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"Error: File '{input_file}' not found!")
        return
    
    # Set output file path
    if output_file is None:
        output_path = input_path.parent / f"{input_path.stem}_analyzed{input_path.suffix}"
    else:
        output_path = Path(output_file)
    
    # Create directory for plots
    plots_dir = input_path.parent / f"{input_path.stem}_plots"
    plots_dir.mkdir(exist_ok=True)
    
    # Create summary report file
    summary_file = input_path.parent / f"{input_path.stem}_analysis_summary.txt"
    
    # Store summary information
    summary_lines = []
    summary_lines.append("="*70)
    summary_lines.append("STRESS-STRAIN ANALYSIS SUMMARY REPORT")
    summary_lines.append("="*70)
    summary_lines.append(f"\nAnalysis Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
    summary_lines.append(f"Input File: {input_path.name}")
    summary_lines.append(f"Output File: {output_path.name}")
    summary_lines.append(f"Plots Directory: {plots_dir.name}")
    summary_lines.append("")
    
    print(f"Processing file: {input_path.name}")
    print(f"Output file: {output_path.name}")
    print(f"Plots directory: {plots_dir.name}")
    
    # Read Excel file
    try:
        xl_file = pd.ExcelFile(input_file)
        sheet_names = xl_file.sheet_names
        print(f"\nFound {len(sheet_names)} sheet(s): {', '.join(sheet_names)}")
        summary_lines.append(f"Number of Sheets: {len(sheet_names)}")
        summary_lines.append(f"Sheet Names: {', '.join(sheet_names)}")
        summary_lines.append("\n" + "="*70)
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return
    
    # Process each sheet
    processed_sheets = {}
    all_results = {}  # Store elastic modulus results for each sheet
    sheet_summaries = []
    
    for sheet_name in sheet_names:
        print(f"\n{'='*60}")
        sheet_summary = []
        sheet_summary.append(f"\n{'-'*70}")
        sheet_summary.append(f"SHEET: {sheet_name}")
        sheet_summary.append(f"{'-'*70}")
        
        # Read the raw sheet with no header initially to access geometry cells
        df_raw = pd.read_excel(input_file, sheet_name=sheet_name, header=None)
        df_raw.name = input_file  # Store filename for reference
        
        # Process the sheet
        result = process_sheet(df_raw, sheet_name, manual_mode=manual_mode)
        
        if result is not None:
            data_df, elastic_modulus, r_squared, elastic_indices = result
            processed_sheets[sheet_name] = data_df
            all_results[sheet_name] = (elastic_modulus, r_squared, elastic_indices)  # Store results
            
            # Get geometry parameters for summary
            geometry = read_geometry_parameters(df_raw)
            if geometry:
                sheet_summary.append(f"\nGeometry Parameters:")
                sheet_summary.append(f"  L0 (Initial Length)    = {geometry['L0']:.2f} mm")
                sheet_summary.append(f"  Area                   = {geometry['Area']:.2f} mm²")
                sheet_summary.append(f"  Thickness              = {geometry['Thickness']:.2f} mm")
            
            # Add elastic modulus info
            if elastic_modulus is not None:
                if elastic_indices:
                    start_idx, end_idx, intercept = elastic_indices
                    sheet_summary.append(f"\nElastic Region Analysis:")
                    sheet_summary.append(f"  Data Points Used       = {start_idx} to {end_idx} ({end_idx - start_idx} points)")
                    sheet_summary.append(f"  Elastic Modulus (E)    = {elastic_modulus:.2f} MPa")
                    sheet_summary.append(f"  R² Value               = {r_squared:.4f}")
                    sheet_summary.append(f"  Quality                = {'Excellent' if r_squared >= 0.99 else 'Good' if r_squared >= 0.95 else 'Acceptable'}")
                else:
                    sheet_summary.append(f"\nElastic Region Analysis:")
                    sheet_summary.append(f"  Elastic Modulus (E)    = {elastic_modulus:.2f} MPa")
                    sheet_summary.append(f"  R² Value               = {r_squared:.4f}")
                
                # Create plot if we have valid data
                strain = data_df['Normalized_Strain'].values
                stress = data_df['Stress_MPa'].values
                valid_mask = ~(np.isnan(strain) | np.isnan(stress))
                
                create_stress_strain_plot(
                    strain[valid_mask], 
                    stress[valid_mask],
                    elastic_indices,
                    elastic_modulus,
                    r_squared,
                    sheet_name,
                    plots_dir
                )
                sheet_summary.append(f"\nOutput Files:")
                sheet_summary.append(f"  Plot Image             = {sheet_name}_stress_strain.png")
                sheet_summary.append(f"  Editable Script        = {sheet_name}_edit_plot.py")
            else:
                sheet_summary.append(f"\nElastic Region Analysis:")
                sheet_summary.append(f"  Status                 = Could not identify elastic region")
                sheet_summary.append(f"  Note                   = Check data quality and range")
        else:
            sheet_summary.append(f"\nStatus: FAILED TO PROCESS")
            sheet_summary.append(f"  See console output for error details")
        
        sheet_summaries.extend(sheet_summary)
    
    # Add all sheet summaries to main summary
    summary_lines.extend(sheet_summaries)
    summary_lines.append("\n" + "="*70)
    
    # Save updated Excel file with elastic modulus summary
    if processed_sheets:
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                for sheet_name, df in processed_sheets.items():
                    # Write data starting from row 2 (after sample name row)
                    df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=1)
                    
                    # Get the worksheet to add elastic modulus summary
                    worksheet = writer.sheets[sheet_name]
                    
                    # Write elastic modulus summary in cells K2-K6 (column K, starting at row 2)
                    if sheet_name in all_results:
                        elastic_modulus, r_squared, elastic_indices = all_results[sheet_name]
                        if elastic_modulus is not None and elastic_indices is not None:
                            start_idx, end_idx, intercept = elastic_indices
                            
                            # Write labels and values
                            worksheet['K2'] = 'Elastic Modulus (E)'
                            worksheet['L2'] = f'{elastic_modulus:.2f}'
                            worksheet['M2'] = 'MPa'
                            
                            worksheet['K3'] = 'R²'
                            worksheet['L3'] = f'{r_squared:.4f}'
                            
                            worksheet['K4'] = 'Intercept'
                            worksheet['L4'] = f'{intercept:.4f}'
                            worksheet['M4'] = 'MPa'
                            
                            worksheet['K5'] = 'Linear Region Start Index'
                            worksheet['L5'] = start_idx
                            
                            worksheet['K6'] = 'Linear Region End Index'
                            worksheet['L6'] = end_idx
                            
                            # Format the summary cells
                            from openpyxl.styles import PatternFill, Font, Alignment
                            header_fill = PatternFill(start_color='ADD8E6', end_color='ADD8E6', fill_type='solid')
                            bold_font = Font(bold=True)
                            
                            for row in range(2, 7):
                                worksheet[f'K{row}'].fill = header_fill
                                worksheet[f'K{row}'].font = bold_font
                                worksheet[f'K{row}'].alignment = Alignment(horizontal='left')
                    
            print(f"\n{'='*60}")
            print(f"SUCCESS! Analysis complete.")
            print(f"Updated Excel file saved: {output_path.name}")
            print(f"  - Selected strain/stress data highlighted in yellow")
            print(f"  - Analysis results (E, R², etc.) highlighted in green")
            print(f"Plots saved in: {plots_dir.name}/")
            
            summary_lines.append(f"\nANALYSIS STATUS: SUCCESS")
            summary_lines.append(f"\nSummary:")
            summary_lines.append(f"  Total Sheets Analyzed  = {len(processed_sheets)} / {len(sheet_names)}")
            summary_lines.append(f"  Excel File Saved       = {output_path.name}")
            summary_lines.append(f"  Plots Directory        = {plots_dir.name}/")
            summary_lines.append("\n" + "="*70)
            
        except Exception as e:
            print(f"Error saving Excel file: {e}")
            import traceback
            traceback.print_exc()
            summary_lines.append(f"\nANALYSIS STATUS: PARTIAL - Error saving Excel file")
            summary_lines.append(f"Error: {str(e)}")
    else:
        print("\nNo sheets were successfully processed.")
        summary_lines.append(f"\nANALYSIS STATUS: FAILED")
        summary_lines.append(f"Reason: No sheets were successfully processed")
    
    # Save summary report to file
    try:
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(summary_lines))
        print(f"Summary report saved: {summary_file.name}")
    except Exception as e:
        print(f"Warning: Could not save summary report: {e}")


def main():
    """
    Main entry point for the script.
    Opens a file dialog to let the user select an Excel file.
    """
    import tkinter as tk
    from tkinter import filedialog
    
    # Create a root window and hide it
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    print("="*60)
    print("Stress-Strain Analysis Tool")
    print("="*60)
    print("\nPlease select an Excel file to analyze...")
    
    # Open file dialog
    input_file = filedialog.askopenfilename(
        title="Select Excel file for stress-strain analysis",
        filetypes=[
            ("Excel files", "*.xlsx *.xls"),
            ("All files", "*.*")
        ]
    )
    
    # Clean up tkinter
    root.destroy()
    
    # Check if user selected a file
    if not input_file:
        print("No file selected. Exiting.")
        return
    
    print(f"\nSelected file: {Path(input_file).name}")
    
    # Ask user for selection mode
    print("\nSelect elastic region detection mode:")
    print("  1. Automatic (recommended)")
    print("  2. Manual (select region by clicking on plot)")
    
    while True:
        choice = input("Enter choice (1 or 2): ").strip()
        if choice == '1':
            manual_mode = False
            break
        elif choice == '2':
            manual_mode = True
            break
        else:
            print("Invalid choice. Please enter 1 or 2.")
    
    # Process the file (output will be in same directory with _analyzed suffix)
    process_excel_file(input_file, manual_mode=manual_mode)


if __name__ == "__main__":
    import sys
    
    # Allow file to be specified as command line argument
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        manual_mode = '--manual' in sys.argv or '-m' in sys.argv
        process_excel_file(input_file, output_file, manual_mode=manual_mode)
    else:
        main()
