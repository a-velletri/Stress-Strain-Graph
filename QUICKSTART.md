# Quick Start Guide - Stress-Strain Analysis GUI

## Installation (One-Time Setup)

1. Open Command Prompt or PowerShell in this folder
2. Run:
   ```bash
   pip install -r requirements_gui.txt
   ```
3. Wait for installation to complete

## Running the Application

### Option 1: Double-click
- Simply double-click `run_gui.bat`

### Option 2: Command line
- Open terminal in this folder
- Run: `python stress_strain_gui.py`

## Quick Usage

### 1. Load Your Data
   - Click "Load Excel File"
   - Select your Excel file
   - Choose sheet from dropdown

### 2. Analyze Linear Regions
   - Click "Select Linear Region"
   - Click START point on the stress-strain curve
   - Click END point
   - Click "Finish Selection"
   - View results in the right panel

### 3. Add More Regions (Optional)
   - Repeat step 2 to add multiple regions
   - Each region gets a different color

### 4. Export Results
   - "Export to Excel" - Save analyzed data
   - "Save All Plots" - Export plot images

## Key Features

✅ **Hover over any point** to see:
   - Excel location (column & row)
   - Exact values (strain, stress, force)

✅ **Multiple linear regions** on one graph

✅ **Automatic calculations**:
   - Elastic Modulus (E)
   - R² value
   - Intercept
   - Statistics

✅ **High-quality exports**:
   - Excel with all calculations
   - 300 DPI images for papers

## Troubleshooting

**Problem**: App won't start
- **Solution**: Install packages: `pip install -r requirements_gui.txt`

**Problem**: Can't load Excel file
- **Solution**: Close the file in Excel first

**Problem**: No plots showing
- **Solution**: Check your Excel file has data in columns A & B, and geometry in H3, I3, J3

## Need Help?

See the full README_GUI.md for detailed documentation.
