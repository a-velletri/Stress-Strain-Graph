# Stress-Strain Analysis GUI

A comprehensive graphical user interface for analyzing tensile test data from Excel files.

## Features

### ✨ Core Functionality
- **Dual Plot Display**: View both Force-Strain and Stress-Strain curves simultaneously
- **Excel File Import**: Load multi-sheet Excel files with automatic parameter extraction
- **Interactive Point Selection**: Hover over any data point to see:
  - Exact Excel column and row location
  - Strain, stress, and force values
  - Array index
  
### 📊 Linear Region Analysis
- **Multiple Linear Regions**: Define unlimited linear regions on the same graph
- **Interactive Selection**: Click two points to define each region's start and end
- **Comprehensive Statistics** for each region:
  - Elastic Modulus (E)
  - R² value
  - Intercept
  - Standard Error
  - P-value
  - Number of data points
  
### 💾 Export Capabilities
- **Excel Export**: Save analyzed data with calculated strain/stress columns and analysis results
- **Plot Export**: Save high-resolution plots (300 DPI) as PNG images
- **Batch Export**: Export all plots at once to a selected directory

### 🎨 User Interface
- **Split View**: Plots on the left, controls and information on the right
- **Real-time Updates**: See analysis results instantly
- **Region Management**: Add, remove, or clear linear regions with ease
- **Visual Feedback**: Color-coded regions with fit lines and statistics

## Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package installer)

### Install Required Packages

Open a terminal/command prompt and navigate to the Grafici folder, then run:

```bash
pip install -r requirements_gui.txt
```

Or install packages individually:

```bash
pip install pandas numpy matplotlib scipy openpyxl PyQt5
```

## Usage

### Starting the Application

Run the GUI application:

```bash
python stress_strain_gui.py
```

### Step-by-Step Guide

1. **Load Excel File**
   - Click "Load Excel File" button
   - Select your Excel file containing tensile test data
   - The application expects data in the format:
     - Row 3 (Excel): Geometry parameters in columns H, I, J (L0, Area, Thickness)
     - Row 2 (Excel): Column headers
     - Row 3+ (Excel): Data (strain in column A, force in column B)

2. **Select Sheet**
   - Use the dropdown menu to switch between different sheets
   - Each sheet will be automatically processed and displayed

3. **View Data**
   - **Force-Strain plot** (top): Shows raw force vs. normalized strain
   - **Stress-Strain plot** (bottom): Shows calculated stress vs. normalized strain
   - **Hover** over any point to see detailed information in the "Point Information" panel

4. **Define Linear Regions**
   - Click "Select Linear Region" button
   - Click on the stress-strain plot to select TWO points:
     - First click: START of linear region
     - Second click: END of linear region
   - Click "Finish Selection" to complete
   - The region will be highlighted with:
     - Colored markers on data points
     - Dashed line showing linear fit
     - Statistics displayed in the right panel
   - Repeat to add multiple regions

5. **Review Analysis Results**
   - Each region is listed in the "Linear Regions Analysis" panel
   - Double-click a region to view detailed statistics:
     - Elastic Modulus (E) in MPa
     - R² (coefficient of determination)
     - Intercept
     - Standard error
     - P-value
   - Remove unwanted regions using "Remove Selected Region"
   - Clear all regions with "Clear All Regions"

6. **Export Results**
   - **Export to Excel**: Saves analyzed data with:
     - Original data columns
     - Calculated normalized strain (column E)
     - Calculated stress in MPa (column F)
     - Analysis results for each region (columns K+)
   - **Save All Plots**: Exports Force-Strain and Stress-Strain plots as PNG images

## Excel File Format

### Expected Structure

Your Excel file should have the following structure for each sheet:

```
Row 1: Sample name or title
Row 2: Column headers
Row 3: Geometry parameters
  - H3: L0 [mm] (initial length)
  - I3: Area [mm²] (cross-sectional area)
  - J3: Thickness [mm]
  
Row 3+: Data
  - Column A: Strain [mm]
  - Column B: Force [N]
  - Column C: Time (optional)
```

### Output Format

After export, the Excel file will contain:

```
Columns A-C: Original data
Column D: Empty (reserved)
Column E: Normalized Strain [-]
Column F: Stress [MPa]

Columns K+: Analysis results for each linear region
  - Region name
  - Elastic Modulus (E) [MPa]
  - R² value
  - Intercept [MPa]
  - Start/End indices
```

## Tips and Best Practices

### Selecting Linear Regions
- Zoom in using the plot toolbar for more precise point selection
- The elastic region is typically in the initial linear portion of the curve (low strain)
- Look for R² values close to 1.0 (0.99+ is excellent)
- You can define multiple regions to compare different linear sections

### Point Information
- Hover over points to see their exact location in the Excel file
- This helps you verify data and locate specific measurements
- The Excel row/column information accounts for header rows

### Exporting
- Export Excel files regularly to save your analysis
- Plot exports are high-resolution (300 DPI) suitable for publications
- The analysis results are preserved in the Excel file for future reference

### Performance
- Large datasets (>10,000 points) may take a moment to load
- Hovering might be slightly delayed on very large datasets
- Consider filtering data in Excel if you have extremely large files

## Keyboard Shortcuts

- **Ctrl+O**: Load Excel file (when focused on main window)
- **Escape**: Cancel region selection
- **Delete**: Remove selected region from list

## Troubleshooting

### "Failed to load Excel file"
- Ensure the file is not open in Excel
- Check that the file format is .xlsx or .xls
- Verify the geometry parameters are in the correct cells (H3, I3, J3)

### "No data visible on plots"
- Check that your Excel file has data starting from row 3
- Ensure columns A and B contain numeric values
- Look for error messages in the terminal/console

### "Region selection not working"
- Make sure you clicked "Select Linear Region" first
- Verify you clicked exactly 2 points
- Try clicking closer to actual data points

### Missing dependencies
If you get import errors, install missing packages:
```bash
pip install <package-name>
```

## Comparison with Original Script

The GUI version provides:
- ✅ Visual interface (no code editing required)
- ✅ Real-time point information
- ✅ Multiple region analysis
- ✅ Better visualization and controls
- ✅ Interactive selection (no manual point counting)

The original command-line script is still useful for:
- Batch processing many files
- Automated workflows
- Running without GUI dependencies

## Technical Details

### Dependencies
- **pandas**: Excel file reading and data manipulation
- **numpy**: Numerical operations
- **matplotlib**: Plotting and visualization
- **scipy**: Statistical analysis (linear regression)
- **openpyxl**: Excel file writing
- **PyQt5**: GUI framework

### Calculations
- **Normalized Strain** = Raw Strain / L0
- **Stress** = Force / Cross-sectional Area
- **Linear Regression**: Using scipy.stats.linregress()
  - Provides slope (elastic modulus), R², p-value, standard error

## Support

For issues or questions:
1. Check that all data is in the correct format
2. Verify all required packages are installed
3. Look for error messages in the console
4. Review this README for common solutions

## Future Enhancements

Potential features for future versions:
- Automatic elastic region detection
- Export to other formats (PDF, SVG)
- Yield strength calculation
- Strain at break identification
- Batch processing multiple files
- Custom plot styling options
- Data filtering and smoothing

## License

This tool was created for academic/research use. Feel free to modify and distribute as needed.
