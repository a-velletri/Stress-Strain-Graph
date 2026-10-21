# Stress-Strain Analysis GUI - Features Overview

## 🎯 What This Application Does

This GUI application provides a complete solution for analyzing tensile test data from Excel files, with an intuitive graphical interface that eliminates the need for manual data processing.

---

## 📊 Main Features

### 1. Dual Plot Visualization

**Force-Strain Plot (Top)**
- Shows raw force measurements vs. normalized strain
- Useful for verifying data quality
- Can be exported as high-resolution image

**Stress-Strain Plot (Bottom)**
- Shows calculated stress vs. normalized strain
- Main plot for elastic modulus analysis
- Interactive region selection
- Multiple linear regions can be analyzed simultaneously

### 2. Interactive Data Inspection

**Point Information on Hover**
When you hover over any data point, you instantly see:
- **Index**: Position in the data array
- **Excel Location**: Exact column letter and row number where this data is in your Excel file
- **Strain Value**: Normalized strain (dimensionless)
- **Stress Value**: Calculated stress in MPa
- **Force Value**: Raw force measurement in N
- **Raw Strain**: Original strain measurement in mm

This makes it easy to:
- Locate problematic data points in your source file
- Verify calculations
- Cross-reference with lab notes
- Identify outliers

### 3. Multiple Linear Region Analysis

**Why Multiple Regions?**
Materials may have different elastic behaviors in different strain ranges. This app lets you:
- Define unlimited linear regions on the same curve
- Compare elastic moduli at different strain levels
- Identify transition points
- Analyze pre-yield and post-yield behavior

**How to Define Regions:**
1. Click "Select Linear Region"
2. Click on the graph to mark START point (red marker)
3. Click again to mark END point (green marker)
4. Click "Finish Selection"
5. The region is automatically analyzed and displayed

**What You Get for Each Region:**
- **Elastic Modulus (E)**: The slope of the linear fit (MPa)
- **R² Value**: Goodness of fit (closer to 1.0 = better fit)
- **Intercept**: Y-axis intercept of the fit line (MPa)
- **Standard Error**: Statistical uncertainty of the slope
- **P-value**: Statistical significance
- **Point Count**: Number of data points in the region
- **Index Range**: Start and end indices

### 4. Visual Feedback

Each linear region is displayed with:
- **Colored markers** on data points (different color per region)
- **Dashed fit line** showing the linear regression
- **Legend entry** with region name and R² value
- **Statistics panel** with complete analysis results

### 5. Excel Import/Export

**Import Features:**
- Load multi-sheet Excel files
- Switch between sheets with dropdown menu
- Automatic extraction of geometry parameters:
  - L0 (initial length) from cell H3
  - Cross-sectional area from cell I3
  - Thickness from cell J3
- Automatic calculation of normalized strain and stress

**Export Features:**
- Save analyzed data to new Excel file
- Original data preserved
- Added columns:
  - Column E: Normalized Strain
  - Column F: Stress (MPa)
- Analysis results for each linear region:
  - Columns K+: Region statistics
  - Easy to import into other software
  - Format compatible with GraphPad, Origin, etc.

### 6. Plot Export

**Save High-Quality Images:**
- 300 DPI resolution (publication quality)
- PNG format (widely compatible)
- Separate files for Force-Strain and Stress-Strain
- All regions and fit lines included
- Professional formatting with titles, labels, legends

**Batch Export:**
- "Save All Plots" button exports both plots at once
- Choose destination folder
- Automatic file naming based on sheet name

### 7. Region Management

**Easy Management:**
- List of all defined regions in right panel
- Double-click to view detailed statistics
- Remove individual regions
- Clear all regions at once
- Automatic renumbering when regions are removed

**Color Coding:**
- Each region gets a unique color
- Colors from matplotlib's professional color palette
- Easy visual distinction between overlapping regions

---

## 🎨 User Interface Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  [Load File] [Sheet: ▼] [Export Excel] [Save Plots]  File: ... │
├─────────────────────────────────┬───────────────────────────────┤
│                                 │   Geometry Parameters          │
│   Force-Strain Curve            │   L0: 50.00 mm                │
│   ┌─────────────────────────┐   │   Area: 10.00 mm²             │
│   │     [Plot Area]         │   │   Thickness: 2.00 mm          │
│   │                         │   ├───────────────────────────────┤
│   │                         │   │   Point Information            │
│   └─────────────────────────┘   │   Index: 125                  │
│                                 │   Excel: Column E, Row 128     │
├─────────────────────────────────┤   Strain: 0.002500            │
│                                 │   Stress: 250.00 MPa          │
│   Stress-Strain Curve           ├───────────────────────────────┤
│   ┌─────────────────────────┐   │   Linear Regions Analysis     │
│   │     [Plot Area]         │   │   ┌─────────────────────┐     │
│   │                         │   │   │ □ Region 1          │     │
│   │                         │   │   │ □ Region 2          │     │
│   └─────────────────────────┘   │   │ □ Region 3          │     │
│   [Select Region] [Finish]      │   └─────────────────────┘     │
│   [Cancel] [Clear All]          │   [Remove Selected]           │
│                                 │                               │
│                                 │   Region Details:              │
│                                 │   E = 200.50 MPa              │
│                                 │   R² = 0.999850               │
│                                 │   ...                         │
└─────────────────────────────────┴───────────────────────────────┘
```

---

## 💡 Usage Examples

### Example 1: Basic Single Region Analysis

**Scenario:** You want to find the elastic modulus of a steel specimen.

**Steps:**
1. Load Excel file with test data
2. Verify geometry parameters are displayed correctly
3. Click "Select Linear Region"
4. Click at strain ≈ 0.0005 (early elastic region)
5. Click at strain ≈ 0.002 (before yield)
6. Click "Finish Selection"
7. Check R² value (should be > 0.999 for steel)
8. Read elastic modulus (should be ≈ 200 GPa for steel)

### Example 2: Multi-Region Comparison

**Scenario:** You want to compare elastic behavior at different strain levels.

**Steps:**
1. Define Region 1: Very early elastic (0-0.001 strain)
2. Define Region 2: Mid elastic (0.001-0.003 strain)
3. Define Region 3: Pre-yield (0.003-0.005 strain)
4. Compare the three elastic moduli
5. Check R² values to see which region is most linear
6. Export results to Excel for further analysis

### Example 3: Finding Yield Point

**Scenario:** You want to identify where yielding begins.

**Steps:**
1. Define linear region in elastic zone
2. Observe where data deviates from the fit line
3. Use point hover to identify exact strain/stress values
4. Note the Excel location for reference
5. Export plot showing the transition

---

## 🔧 Advanced Features

### Zoom and Pan
- Use matplotlib toolbar to zoom into specific regions
- Pan to view different parts of the curve
- Reset view with home button
- These controls help with precise point selection

### Data Validation
- Hover over points to verify values
- Cross-reference with Excel using row/column info
- Check for data entry errors
- Identify outliers or measurement issues

### Presentation-Ready Exports
- Plots include proper axis labels and units
- Professional styling with grids
- Clear legends with R² values
- Suitable for papers, presentations, reports

---

## 📈 Typical Analysis Workflow

1. **Prepare Your Data**
   - Organize Excel file with correct format
   - Ensure geometry parameters are in H3, I3, J3
   - Data starts from row 3

2. **Load and Verify**
   - Open GUI and load Excel file
   - Check that plots look correct
   - Verify geometry parameters

3. **Identify Linear Regions**
   - Visually inspect the stress-strain curve
   - Zoom into elastic region if needed
   - Note where the curve is linear

4. **Select and Analyze**
   - Define one or more linear regions
   - Check R² values (aim for > 0.99)
   - Review elastic moduli
   - Compare with expected values

5. **Refine if Needed**
   - Remove regions with poor fit
   - Redefine with different boundaries
   - Try different strain ranges

6. **Export Results**
   - Save Excel file with all calculations
   - Export plots for documentation
   - Copy statistics for reports

---

## 🎓 Understanding the Output

### Elastic Modulus (E)
- **Units**: MPa (megapascals)
- **Meaning**: Material stiffness - resistance to elastic deformation
- **Typical Values**:
  - Steel: 190-210 GPa
  - Aluminum: 69-79 GPa
  - Copper: 110-130 GPa
  - Polymers: 0.01-5 GPa

### R² (R-squared)
- **Range**: 0 to 1
- **Meaning**: How well the linear fit matches the data
- **Interpretation**:
  - 0.999+: Excellent linear fit
  - 0.99-0.999: Good fit
  - 0.95-0.99: Acceptable
  - < 0.95: Poor fit - check region selection

### Intercept
- **Units**: MPa
- **Meaning**: Stress value when strain = 0
- **Expected**: Should be close to 0 for proper zeroing
- **If not zero**: May indicate sensor offset or preload

### Standard Error
- **Units**: MPa
- **Meaning**: Uncertainty in the elastic modulus
- **Lower is better**: Indicates more consistent measurements

---

## 🚀 Tips for Best Results

### Region Selection
1. **Choose the right range**: Select where the curve is visibly linear
2. **Avoid early noise**: Skip the first few points if they're noisy
3. **Stop before yield**: End before the curve starts to flatten
4. **Use zoom**: Zoom in for more precise clicking
5. **Check R²**: Should be > 0.99 for good linearity

### Data Quality
1. **Hover to verify**: Check that values make sense
2. **Look for outliers**: Points far from the curve
3. **Check spacing**: Even spacing indicates good data collection
4. **Verify geometry**: Confirm L0, Area, Thickness are correct

### Multiple Regions
1. **Start with one**: Get one good region first
2. **Compare**: Multiple regions should give similar E values
3. **Investigate differences**: Large differences indicate non-linearity
4. **Document**: Note why you chose specific ranges

---

## 🔍 Troubleshooting Guide

### Problem: Can't see data points on hover
**Solution**: Make sure you're not in selection mode. Cancel any active selection first.

### Problem: Poor R² value
**Solutions**:
- Try a smaller strain range
- Check for outliers in the data
- Verify sensor calibration
- Consider material may not be truly linear in that range

### Problem: Elastic modulus seems wrong
**Solutions**:
- Verify geometry parameters (L0, Area)
- Check units in Excel file
- Confirm force is in Newtons, not kN
- Compare with literature values for your material

### Problem: Can't select points precisely
**Solutions**:
- Use zoom tool first
- Click closer to actual data points
- Ensure you're clicking inside the plot area
- Try clicking directly on the curve

---

## 📝 Output File Structure

### Excel File Structure
```
Sheet1
├── Columns A-C: Original data
│   ├── A: Raw Strain (mm)
│   ├── B: Force (N)
│   └── C: Time (s)
├── Column D: (Empty/Reserved)
├── Column E: Normalized Strain (-)
├── Column F: Stress (MPa)
└── Columns K+: Analysis Results
    └── For each region:
        ├── Region Name
        ├── Elastic Modulus (MPa)
        ├── R² value
        ├── Intercept (MPa)
        ├── Start Index
        └── End Index
```

### Plot Files
- `SheetName_force_strain.png`: Force vs. Strain plot
- `SheetName_stress_strain.png`: Stress vs. Strain with regions

---

## 🎯 Key Advantages Over Manual Analysis

✅ **Speed**: Analyze in seconds, not minutes
✅ **Accuracy**: No manual calculation errors
✅ **Traceability**: Know exactly where each point came from
✅ **Reproducibility**: Same selection gives same results
✅ **Comparison**: Multiple regions side-by-side
✅ **Documentation**: Export everything for records
✅ **Professional**: Publication-quality outputs

---

## 📚 Additional Resources

- **QUICKSTART.md**: Quick installation and usage guide
- **README_GUI.md**: Comprehensive documentation
- **requirements_gui.txt**: List of required Python packages
- **install_requirements.bat**: Automated installation script

---

Enjoy analyzing your stress-strain data! 🔬📊
