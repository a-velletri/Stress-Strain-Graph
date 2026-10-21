"""
Interactive Stress-Strain Analysis GUI
======================================
A comprehensive GUI application for analyzing tensile test data from Excel files.
Features include interactive plot selection, multiple linear region analysis,
detailed data point inspection, and export capabilities.

Author: GitHub Copilot
Date: January 2026
"""

import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from scipy import stats
from pathlib import Path
import warnings
import pickle
from datetime import datetime
warnings.filterwarnings('ignore')

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QFileDialog, QComboBox, QTextEdit, QSplitter,
    QGroupBox, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QDialogButtonBox, QListWidget, QListWidgetItem,
    QCheckBox, QSpinBox, QDoubleSpinBox, QLineEdit, QGridLayout, QRadioButton,
    QButtonGroup
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor


class LinearRegion:
    """Class to store information about a linear region."""
    
    def __init__(self, start_idx, end_idx, strain, stress, name="Region", color=None):
        self.start_idx = start_idx
        self.end_idx = end_idx
        self.name = name
        self.color = color  # Store the plot color for this region
        self.strain = strain[start_idx:end_idx+1]
        self.stress = stress[start_idx:end_idx+1]
        
        # Calculate linear regression
        self.slope, self.intercept, r_value, self.p_value, self.std_err = stats.linregress(
            self.strain, self.stress
        )
        self.r_squared = r_value ** 2
        self.elastic_modulus = self.slope
        
    def get_info_text(self):
        """Return formatted information about this region."""
        return (f"{self.name}:\n"
                f"  Points: {self.start_idx} to {self.end_idx} ({len(self.strain)} points)\n"
                f"  Sample Size: {len(self.strain)} points\n"
                f"  Elastic Modulus (E): {self.elastic_modulus:.2f} MPa\n"
                f"  R²: {self.r_squared:.6f}\n"
                f"  Intercept: {self.intercept:.4f} MPa\n"
                f"  Std Error: {self.std_err:.4f}\n"
                f"  P-value: {self.p_value:.4e}")


class InteractivePlotCanvas(FigureCanvas):
    """Interactive matplotlib canvas for plotting with click selection."""
    
    point_selected = pyqtSignal(int, float, float, str, int)  # idx, x, y, column, row
    selection_updated = pyqtSignal(int)  # sample_size
    selection_complete = pyqtSignal()  # Signal for automatic selection completion
    
    def __init__(self, parent=None):
        self.fig = Figure(figsize=(10, 6))
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
        self.strain = None
        self.stress = None
        self.force = None
        self.raw_data = None
        self.data_start_row = 2  # Excel data typically starts at row 3 (0-indexed: 2)
        
        self.selection_mode = False
        self.selected_points = []
        self.selection_markers = []
        self.target_sample_size = 0  # Store target size for selection feedback
        
        self.linear_regions = []
        self.region_plots = []
        self.region_annotations = []  # Store E value annotations
        self.region_endpoint_markers = []  # Store endpoint markers (circles/squares)
        self.show_e_values = False  # Toggle for showing E values
        
        # Connect click event
        self.mpl_connect('button_press_event', self.on_click)
        
        # Enable hover to show data points
        self.mpl_connect('motion_notify_event', self.on_hover)
        
    def plot_stress_strain(self, strain, stress, force=None, raw_data=None, title="Stress-Strain Curve"):
        """Plot stress-strain curve."""
        self.strain = strain
        self.stress = stress
        self.force = force
        self.raw_data = raw_data
        
        self.ax.clear()
        self.ax.plot(strain, stress, 'b-', linewidth=1.5, label='Stress-Strain', picker=5)
        self.ax.set_xlabel('Normalized Strain [-]', fontsize=11, fontweight='bold')
        self.ax.set_ylabel('Stress [MPa]', fontsize=11, fontweight='bold')
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.ax.grid(True, alpha=0.3, linestyle='--')
        self.ax.legend()
        
        self.draw()
        
    def plot_force_strain(self, strain, force, raw_data=None, title="Force-Strain Curve"):
        """Plot force-strain curve."""
        self.strain = strain
        self.force = force
        self.stress = None
        self.raw_data = raw_data
        
        self.ax.clear()
        self.ax.plot(strain, force, 'g-', linewidth=1.5, label='Force-Strain', picker=5)
        self.ax.set_xlabel('Normalized Strain [-]', fontsize=11, fontweight='bold')
        self.ax.set_ylabel('Force [N]', fontsize=11, fontweight='bold')
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.ax.grid(True, alpha=0.3, linestyle='--')
        self.ax.legend()
        
        self.draw()
        
    def start_selection_mode(self, target_size=0):
        """Start region selection mode."""
        self.selection_mode = True
        self.selected_points = []
        self.target_sample_size = target_size
        self.clear_selection_markers()
        
    def stop_selection_mode(self):
        """Stop region selection mode."""
        self.selection_mode = False
        self.target_sample_size = 0
        
    def clear_selection_markers(self):
        """Clear all selection markers."""
        for marker in self.selection_markers:
            marker.remove()
        self.selection_markers = []
        self.draw()
        
    def on_click(self, event):
        """Handle click events on the plot."""
        if not event.inaxes or self.strain is None:
            return
            
        if self.selection_mode:
            # Find closest data point
            if self.stress is not None:
                y_data = self.stress
            elif self.force is not None:
                y_data = self.force
            else:
                return
                
            distances = np.sqrt((self.strain - event.xdata)**2 + 
                              ((y_data - event.ydata) / np.max(y_data) * np.max(self.strain))**2)
            idx = np.argmin(distances)
            
            # Handle selection based on mode
            if self.target_sample_size > 0:
                # Target size mode: only keep one point (allow updating start point)
                self.selected_points = []
                self.clear_selection_markers()
                self.selected_points.append(idx)
            else:
                # Free selection mode: allow up to 2 points
                if len(self.selected_points) >= 2:
                    # Already have 2 points, clear and start over
                    self.selected_points = []
                    self.clear_selection_markers()
                self.selected_points.append(idx)
            
            # Plot marker
            color = 'red' if len(self.selected_points) == 1 else 'green'
            marker, = self.ax.plot(self.strain[idx], y_data[idx], 'o', 
                                  color=color, markersize=10, markeredgecolor='black', 
                                  markeredgewidth=2)
            self.selection_markers.append(marker)
            
            # Add label
            label = "START" if len(self.selected_points) == 1 else "END"
            text = self.ax.text(self.strain[idx], y_data[idx], f'  {label}',
                              fontsize=9, fontweight='bold')
            self.selection_markers.append(text)
            
            # If target size is set and we just selected the first point, show preview
            if self.target_sample_size > 0 and len(self.selected_points) == 1:
                end_idx = idx + self.target_sample_size - 1
                if end_idx < len(self.strain):
                    # Show end point preview
                    preview_marker, = self.ax.plot(self.strain[end_idx], y_data[end_idx], 's',
                                                   color='green', markersize=10, 
                                                   markeredgecolor='black', markeredgewidth=2,
                                                   alpha=0.5)
                    self.selection_markers.append(preview_marker)
                    
                    preview_text = self.ax.text(self.strain[end_idx], y_data[end_idx], '  END (preview)',
                                               fontsize=9, fontweight='bold', alpha=0.5)
                    self.selection_markers.append(preview_text)
                    
                    # Show region preview line
                    region_strain = self.strain[idx:end_idx+1]
                    region_y = y_data[idx:end_idx+1]
                    preview_line, = self.ax.plot(region_strain, region_y, 'g-', 
                                                 linewidth=2, alpha=0.3)
                    self.selection_markers.append(preview_line)
                    
                    self.selection_updated.emit(self.target_sample_size)
                    
                    # Auto-complete on double-click for target size mode
                    if event.dblclick:
                        self.selection_complete.emit()
            
            # Emit signal with current sample size if both points selected (free mode)
            elif len(self.selected_points) == 2:
                sample_size = abs(self.selected_points[1] - self.selected_points[0]) + 1
                self.selection_updated.emit(sample_size)
                
                # Auto-complete on double-click (second point) for free mode
                if event.dblclick:
                    self.selection_complete.emit()
            
            self.draw()
            
    def on_hover(self, event):
        """Handle hover events to show data point information."""
        if not event.inaxes or self.strain is None or self.selection_mode:
            return
            
        # Find closest data point
        if self.stress is not None:
            y_data = self.stress
            y_label = "Stress"
        elif self.force is not None:
            y_data = self.force
            y_label = "Force"
        else:
            return
            
        distances = np.sqrt((self.strain - event.xdata)**2 + 
                          ((y_data - event.ydata) / np.max(y_data) * np.max(self.strain))**2)
        idx = np.argmin(distances)
        
        # Only emit if close enough to a point
        if distances[idx] < 0.01 * np.max(self.strain):
            # Excel column: B for strain, C for force/stress (0-indexed: 1, 2)
            if self.stress is not None:
                column = "F"  # Stress is in column F in the processed data
            elif self.force is not None:
                column = "B"  # Force is in column B
            else:
                column = "E"  # Strain is in column E
                
            # Row in Excel (accounting for header rows)
            excel_row = idx + self.data_start_row + 1
            
            self.point_selected.emit(idx, self.strain[idx], y_data[idx], column, excel_row)
            
    def add_linear_region(self, region):
        """Add a linear region to the plot."""
        self.linear_regions.append(region)
        
        # Plot the region
        if self.stress is not None:
            y_data = self.stress
        elif self.force is not None:
            y_data = self.force
        else:
            return
            
        # Plot points
        color = plt.cm.tab10(len(self.linear_regions) - 1)
        # Store color in region if not already set
        if region.color is None:
            region.color = color
        else:
            color = region.color
        points, = self.ax.plot(region.strain, region.stress if self.stress is not None else y_data[region.start_idx:region.end_idx+1],
                              'o', color=color, markersize=4, alpha=0.6, label=region.name)
        
        # Plot fit line
        fit_strain = np.array([region.strain[0], region.strain[-1]])
        fit_y = region.slope * fit_strain + region.intercept
        line, = self.ax.plot(fit_strain, fit_y, '--', color=color, linewidth=2,
                           label=f'{region.name} Fit (R²={region.r_squared:.4f})')
        
        self.region_plots.append((points, line))
        
        # Add E value annotation (initially invisible)
        mid_strain = (region.strain[0] + region.strain[-1]) / 2
        mid_y = region.slope * mid_strain + region.intercept
        e_text = f"E{len(self.linear_regions)}: {region.elastic_modulus:.2f} MPa"
        annotation = self.ax.annotate(
            e_text,
            xy=(mid_strain, mid_y),
            xytext=(10, 10),
            textcoords='offset points',
            fontsize=10,
            fontweight='bold',
            color=color,
            bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor=color, alpha=0.8),
            visible=self.show_e_values
        )
        self.region_annotations.append(annotation)
        
        self.ax.legend()
        self.draw()
        
    def remove_linear_region(self, index):
        """Remove a linear region from the plot."""
        if 0 <= index < len(self.linear_regions):
            try:
                # Remove the region from all lists
                if index < len(self.region_endpoint_markers):
                    del self.region_endpoint_markers[index]
                if index < len(self.region_plots):
                    del self.region_plots[index]
                if index < len(self.region_annotations):
                    del self.region_annotations[index]
                
                # Remove the region itself
                removed_region = self.linear_regions.pop(index)
                
                # Replot everything to ensure clean display
                if self.strain is not None:
                    self._replot_with_regions()
                    
            except Exception as e:
                print(f"Error removing region: {e}")
                import traceback
                traceback.print_exc()
            
    def clear_all_regions(self):
        """Clear all linear regions."""
        try:
            # Clear all lists without trying to remove individual artists
            self.region_endpoint_markers = []
            self.region_plots = []
            self.region_annotations = []
            self.linear_regions = []
            
            # Replot the base data to clear everything cleanly
            if self.strain is not None:
                self._replot_base()
                
        except Exception as e:
            print(f"Error clearing regions: {e}")
            import traceback
            traceback.print_exc()
        
    def toggle_e_values(self, show):
        """Toggle visibility of E value annotations."""
        self.show_e_values = show
        for annotation in self.region_annotations:
            annotation.set_visible(show)
        self.draw()
    
    def _replot_base(self):
        """Replot only the base stress-strain curve."""
        self.ax.clear()
        
        if self.stress is not None:
            y_data = self.stress
            y_label = 'Stress [MPa]'
            label = 'Stress-Strain'
            title = self.ax.get_title() or 'Stress-Strain Curve'
        elif self.force is not None:
            y_data = self.force
            y_label = 'Force [N]'
            label = 'Force-Strain'
            title = self.ax.get_title() or 'Force-Strain Curve'
        else:
            return
        
        self.ax.plot(self.strain, y_data, 'b-', linewidth=1.5, label=label, picker=5)
        self.ax.set_xlabel('Normalized Strain [-]', fontsize=11, fontweight='bold')
        self.ax.set_ylabel(y_label, fontsize=11, fontweight='bold')
        self.ax.set_title(title, fontsize=12, fontweight='bold')
        self.ax.grid(True, alpha=0.3, linestyle='--')
        self.ax.legend()
        self.draw()
    
    def _replot_with_regions(self):
        """Replot base curve and all regions."""
        # First plot base
        self._replot_base()
        
        # Clear the plot lists
        self.region_plots = []
        self.region_annotations = []
        
        # Re-add all regions
        for region in self.linear_regions:
            if self.stress is not None:
                y_data = self.stress
            elif self.force is not None:
                y_data = self.force
            else:
                continue
            
            # Plot points
            color = region.color if region.color is not None else plt.cm.tab10(len(self.region_plots))
            points, = self.ax.plot(
                region.strain, 
                region.stress if self.stress is not None else y_data[region.start_idx:region.end_idx+1],
                'o', color=color, markersize=4, alpha=0.6, label=region.name
            )
            
            # Plot fit line
            fit_strain = np.array([region.strain[0], region.strain[-1]])
            fit_y = region.slope * fit_strain + region.intercept
            line, = self.ax.plot(fit_strain, fit_y, '--', color=color, linewidth=2,
                               label=f'{region.name} Fit (R²={region.r_squared:.4f})')
            
            self.region_plots.append((points, line))
            
            # Add E value annotation
            mid_strain = (region.strain[0] + region.strain[-1]) / 2
            mid_y = region.slope * mid_strain + region.intercept
            idx = len(self.region_annotations)
            e_text = f"E{idx+1}: {region.elastic_modulus:.2f} MPa"
            annotation = self.ax.annotate(
                e_text,
                xy=(mid_strain, mid_y),
                xytext=(10, 10),
                textcoords='offset points',
                fontsize=10,
                fontweight='bold',
                color=color,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor=color, alpha=0.8),
                visible=self.show_e_values
            )
            self.region_annotations.append(annotation)
        
        self.ax.legend()
        self.draw()
    
    def export_plot(self, filename, dpi=300):
        """Export the current plot to a file."""
        self.fig.savefig(filename, dpi=dpi, bbox_inches='tight')


class StatisticsDialog(QDialog):
    """Dialog for displaying E value statistics across sheets."""
    
    def __init__(self, all_regions, parent=None):
        super().__init__(parent)
        self.setWindowTitle("E Value Statistics")
        self.setGeometry(200, 200, 1000, 700)
        
        self.all_regions = all_regions  # List of (sheet_name, region) tuples
        
        self.init_ui()
        
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout()
        
        # Instructions
        instructions = QLabel("Select the linear tracts to include in the statistics:")
        instructions.setStyleSheet("font-weight: bold; font-size: 11pt;")
        layout.addWidget(instructions)
        
        # Splitter for list and plot
        splitter = QSplitter(Qt.Horizontal)
        
        # Left: List with checkboxes
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        # Select/Deselect all buttons
        button_layout = QHBoxLayout()
        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(select_all_btn)
        
        deselect_all_btn = QPushButton("Deselect All")
        deselect_all_btn.clicked.connect(self.deselect_all)
        button_layout.addWidget(deselect_all_btn)
        
        list_layout.addLayout(button_layout)
        
        # Scrollable list
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout()
        
        self.checkboxes = []
        for sheet_name, region in self.all_regions:
            # Show E value with 2 decimal places in checkbox (can be changed later via control)
            checkbox = QCheckBox(f"{sheet_name} - {region.name}: E = {region.elastic_modulus:.2f} MPa")
            checkbox.setChecked(True)
            checkbox.stateChanged.connect(self.update_plot)
            checkbox.setToolTip(f"Precise value: {region.elastic_modulus:.6f} MPa")
            scroll_layout.addWidget(checkbox)
            self.checkboxes.append(checkbox)
        
        scroll_layout.addStretch()
        scroll_widget.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        list_layout.addWidget(scroll_area)
        
        list_widget.setLayout(list_layout)
        splitter.addWidget(list_widget)
        
        # Right: Plot
        plot_widget = QWidget()
        plot_layout = QVBoxLayout()
        
        # Plot type and rounding selection
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("Plot Type:"))
        self.plot_type_combo = QComboBox()
        self.plot_type_combo.addItems(["Bar Chart (Individual Values)", "Histogram (Distribution)"])
        self.plot_type_combo.currentIndexChanged.connect(self.update_plot)
        controls_layout.addWidget(self.plot_type_combo)
        
        controls_layout.addSpacing(20)
        
        controls_layout.addWidget(QLabel("Round E values to:"))
        self.rounding_spinbox = QSpinBox()
        self.rounding_spinbox.setRange(0, 6)
        self.rounding_spinbox.setValue(2)
        self.rounding_spinbox.setSuffix(" decimal places")
        self.rounding_spinbox.setToolTip("Number of decimal places for rounding E values.\nThis affects both display and actual bar heights.")
        self.rounding_spinbox.valueChanged.connect(self.update_plot)
        controls_layout.addWidget(self.rounding_spinbox)
        
        controls_layout.addStretch()
        plot_layout.addLayout(controls_layout)
        
        # Canvas
        self.figure = Figure(figsize=(8, 6))
        self.canvas = FigureCanvas(self.figure)
        plot_layout.addWidget(self.canvas)
        
        # Statistics text
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setMaximumHeight(120)
        plot_layout.addWidget(self.stats_text)
        
        plot_widget.setLayout(plot_layout)
        splitter.addWidget(plot_widget)
        
        # Set splitter sizes (30% list, 70% plot)
        splitter.setSizes([300, 700])
        
        layout.addWidget(splitter)
        
        # Export and Close buttons
        button_layout = QHBoxLayout()
        
        export_btn = QPushButton("Export Plot")
        export_btn.clicked.connect(self.export_plot)
        button_layout.addWidget(export_btn)
        
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Initial plot
        self.update_plot()
        
    def select_all(self):
        """Select all checkboxes."""
        for checkbox in self.checkboxes:
            checkbox.setChecked(True)
            
    def deselect_all(self):
        """Deselect all checkboxes."""
        for checkbox in self.checkboxes:
            checkbox.setChecked(False)
            
    def update_plot(self):
        """Update the plot based on selected regions."""
        # Get rounding precision
        rounding_decimals = self.rounding_spinbox.value()
        
        # Get selected E values with sheet names and regions
        selected_data = []
        
        for i, checkbox in enumerate(self.checkboxes):
            if checkbox.isChecked():
                sheet_name, region = self.all_regions[i]
                # Round the E value for consistency between display and bar height
                rounded_e = round(region.elastic_modulus, rounding_decimals)
                selected_data.append({
                    'sheet_name': sheet_name,
                    'region': region,
                    'e_value': rounded_e,  # Use rounded value
                    'original_e': region.elastic_modulus,  # Keep original for reference
                    'label': f"{sheet_name}\n{region.name}",
                    'index': i
                })
        
        if not selected_data:
            # Clear plot and show message
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, 'No regions selected', 
                   ha='center', va='center', fontsize=14, color='gray')
            ax.axis('off')
            self.stats_text.setText("No regions selected")
            self.canvas.draw()
            return
        
        # Sort by sheet name (natural sort to handle Sheet1, Sheet2, ..., Sheet10 correctly)
        import re
        def natural_sort_key(item):
            # Extract numbers from sheet name for proper sorting
            parts = re.split(r'(\d+)', item['sheet_name'])
            return [int(p) if p.isdigit() else p.lower() for p in parts]
        
        selected_data.sort(key=natural_sort_key)
        
        # Extract sorted data
        selected_e_values = [d['e_value'] for d in selected_data]
        selected_labels = [d['label'] for d in selected_data]
        colors = []
        for d in selected_data:
            region = d['region']
            if hasattr(region, 'color') and region.color is not None:
                colors.append(region.color)
            else:
                colors.append(plt.cm.tab10(len(colors)))
        
        # Calculate statistics using rounded values
        e_array = np.array(selected_e_values)
        mean_e = np.mean(e_array)
        median_e = np.median(e_array)
        std_e = np.std(e_array, ddof=1) if len(e_array) > 1 else 0
        min_e = np.min(e_array)
        max_e = np.max(e_array)
        
        # Update statistics text with dynamic formatting
        format_str = f"{{:.{rounding_decimals}f}}"
        stats_text = (f"Number of selected regions: {len(selected_e_values)}\n"
                     f"Rounding: {rounding_decimals} decimal places\n"
                     f"Mean E: {format_str.format(mean_e)} MPa\n"
                     f"Std Dev: {format_str.format(std_e)} MPa\n"
                     f"Median E: {format_str.format(median_e)} MPa\n"
                     f"Min E: {format_str.format(min_e)} MPa\n"
                     f"Max E: {format_str.format(max_e)} MPa")
        self.stats_text.setText(stats_text)
        
        # Get plot type
        plot_type = self.plot_type_combo.currentIndex()  # 0 = bar chart, 1 = histogram
        
        # Clear figure
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        if plot_type == 0:
            # Bar chart - each region gets its own bar
            x_pos = np.arange(len(selected_e_values))
            bars = ax.bar(x_pos, selected_e_values, color=colors, alpha=0.7, edgecolor='black')
            
            # Add mean line
            ax.axhline(mean_e, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_e:.2f} MPa')
            
            # Add standard deviation band
            ax.axhspan(mean_e - std_e, mean_e + std_e, alpha=0.2, color='orange', 
                      label=f'±1 Std Dev: {std_e:.2f} MPa')
            
            ax.set_xlabel('Linear Tract (Ordered by Sheet)', fontsize=11, fontweight='bold')
            ax.set_ylabel('E (MPa)', fontsize=11, fontweight='bold')
            ax.set_title('Elastic Modulus (E) Values - Bar Chart', fontsize=12, fontweight='bold')
            ax.set_xticks(x_pos)
            ax.set_xticklabels(selected_labels, rotation=45, ha='right', fontsize=8)
            ax.grid(True, alpha=0.3, axis='y')
            ax.legend(loc='best')
            
            # Add value labels on bars with consistent rounding
            format_str = f"{{:.{rounding_decimals}f}}"
            for i, (bar, val) in enumerate(zip(bars, selected_e_values)):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                        format_str.format(val),
                        ha='center', va='bottom', fontsize=8, fontweight='bold')
        
        else:
            # Histogram - group by bins
            # Determine number of bins (use Sturges' rule or max 20 bins)
            n_bins = min(int(np.ceil(np.log2(len(selected_e_values)) + 1)), 20)
            
            # Create histogram
            counts, bins, patches = ax.hist(selected_e_values, bins=n_bins, color='skyblue', 
                                           alpha=0.7, edgecolor='black')
            
            # Color bars by their range
            for i, patch in enumerate(patches):
                # Color based on whether bin is near mean
                bin_center = (bins[i] + bins[i+1]) / 2
                if abs(bin_center - mean_e) <= std_e:
                    patch.set_facecolor('lightgreen')
                else:
                    patch.set_facecolor('skyblue')
            
            # Add mean line
            ax.axvline(mean_e, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_e:.2f} MPa')
            
            # Add std dev lines
            ax.axvline(mean_e - std_e, color='orange', linestyle=':', linewidth=1.5, 
                      label=f'-1 Std Dev: {mean_e - std_e:.2f} MPa')
            ax.axvline(mean_e + std_e, color='orange', linestyle=':', linewidth=1.5,
                      label=f'+1 Std Dev: {mean_e + std_e:.2f} MPa')
            
            ax.set_xlabel('E (MPa)', fontsize=11, fontweight='bold')
            ax.set_ylabel('Frequency (Count)', fontsize=11, fontweight='bold')
            ax.set_title(f'Elastic Modulus Distribution - Histogram ({n_bins} bins)', 
                        fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            ax.legend(loc='best')
            
            # Add count labels on bars
            for i, (count, patch) in enumerate(zip(counts, patches)):
                if count > 0:
                    height = patch.get_height()
                    ax.text(patch.get_x() + patch.get_width()/2., height,
                            f'{int(count)}',
                            ha='center', va='bottom', fontsize=9, fontweight='bold')
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def export_plot(self):
        """Export the statistics plot to a file."""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export Statistics Plot",
            f"E_statistics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
            "PNG Files (*.png);;PDF Files (*.pdf);;SVG Files (*.svg);;All Files (*)"
        )
        
        if filename:
            try:
                self.figure.savefig(filename, dpi=300, bbox_inches='tight')
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Plot saved to:\n{filename}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export plot:\n{str(e)}")


class StressStrainGUI(QMainWindow):
    """Main GUI application for stress-strain analysis."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Stress-Strain Analysis Tool")
        self.setGeometry(100, 100, 1600, 900)
        
        # Data storage
        self.excel_file = None
        self.sheet_names = []
        self.current_sheet = None
        self.raw_data = None
        self.geometry_params = {}
        
        self.strain = None
        self.force = None
        self.stress = None
        self.raw_strain = None
        
        # Store regions per sheet
        self.sheet_regions = {}  # Dictionary: sheet_name -> list of LinearRegion objects
        
        # Store geometry parameters per sheet
        self.sheet_geometry = {}  # Dictionary: sheet_name -> dict of geometry params
        
        # Track last sample size for consistency
        self.last_sample_size = 0
        
        # Create UI
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Top control panel
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
        # Splitter for plots and info
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # Left side: Plots
        plots_widget = self.create_plots_widget()
        splitter.addWidget(plots_widget)
        
        # Right side: Info and controls
        info_widget = self.create_info_widget()
        splitter.addWidget(info_widget)
        
        # Set splitter sizes (70% plots, 30% info)
        splitter.setSizes([1100, 500])
        
    def create_control_panel(self):
        """Create the top control panel."""
        panel = QGroupBox("File Controls")
        layout = QHBoxLayout()
        
        # Load button
        self.load_btn = QPushButton("Load Excel File")
        self.load_btn.clicked.connect(self.load_excel_file)
        layout.addWidget(self.load_btn)
        
        # Close file button
        self.close_file_btn = QPushButton("Close File")
        self.close_file_btn.clicked.connect(self.close_current_file)
        self.close_file_btn.setEnabled(False)
        self.close_file_btn.setToolTip("Close current file and clear all data")
        layout.addWidget(self.close_file_btn)
        
        # Save/Load Session buttons
        self.save_session_btn = QPushButton("Save Session")
        self.save_session_btn.clicked.connect(self.save_session)
        self.save_session_btn.setEnabled(False)
        layout.addWidget(self.save_session_btn)
        
        self.load_session_btn = QPushButton("Load Session")
        self.load_session_btn.clicked.connect(self.load_session)
        layout.addWidget(self.load_session_btn)
        
        # Sheet selector
        layout.addWidget(QLabel("Sheet:"))
        self.sheet_combo = QComboBox()
        self.sheet_combo.currentTextChanged.connect(self.on_sheet_changed)
        layout.addWidget(self.sheet_combo)
        
        # Export buttons
        self.export_excel_btn = QPushButton("Export to Excel")
        self.export_excel_btn.clicked.connect(self.export_to_excel)
        self.export_excel_btn.setEnabled(False)
        layout.addWidget(self.export_excel_btn)
        
        self.export_plots_btn = QPushButton("Export Current Plots")
        self.export_plots_btn.clicked.connect(self.export_current_plots)
        self.export_plots_btn.setEnabled(False)
        layout.addWidget(self.export_plots_btn)
        
        self.export_all_sheets_btn = QPushButton("Export All Sheets")
        self.export_all_sheets_btn.clicked.connect(self.export_all_sheets_plots)
        self.export_all_sheets_btn.setEnabled(False)
        layout.addWidget(self.export_all_sheets_btn)
        
        # Statistics button
        self.stats_btn = QPushButton("E Statistics")
        self.stats_btn.clicked.connect(self.open_statistics_window)
        self.stats_btn.setEnabled(False)
        layout.addWidget(self.stats_btn)
        
        layout.addStretch()
        
        # File info label
        self.file_label = QLabel("No file loaded")
        self.file_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(self.file_label)
        
        panel.setLayout(layout)
        return panel
        
    def create_plots_widget(self):
        """Create the widget containing both plots."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Force-Strain plot
        force_group = QGroupBox("Force-Strain Curve")
        force_layout = QVBoxLayout()
        self.force_canvas = InteractivePlotCanvas()
        self.force_toolbar = NavigationToolbar(self.force_canvas, self)
        force_layout.addWidget(self.force_toolbar)
        force_layout.addWidget(self.force_canvas)
        force_group.setLayout(force_layout)
        layout.addWidget(force_group)
        
        # Stress-Strain plot with controls
        stress_group = QGroupBox("Stress-Strain Curve")
        stress_layout = QVBoxLayout()
        
        # Canvas
        self.stress_canvas = InteractivePlotCanvas()
        self.stress_toolbar = NavigationToolbar(self.stress_canvas, self)
        stress_layout.addWidget(self.stress_toolbar)
        
        self.stress_canvas.point_selected.connect(self.on_point_selected)
        self.stress_canvas.selection_updated.connect(self.on_selection_updated)
        self.stress_canvas.selection_complete.connect(self.finish_region_selection)
        stress_layout.addWidget(self.stress_canvas)
        
        # Region selection controls
        region_controls = QHBoxLayout()
        
        self.select_region_btn = QPushButton("Select Linear Region")
        self.select_region_btn.clicked.connect(self.start_region_selection)
        self.select_region_btn.setEnabled(False)
        region_controls.addWidget(self.select_region_btn)
        
        self.finish_selection_btn = QPushButton("Finish Selection")
        self.finish_selection_btn.clicked.connect(self.finish_region_selection)
        self.finish_selection_btn.setEnabled(False)
        region_controls.addWidget(self.finish_selection_btn)
        
        self.cancel_selection_btn = QPushButton("Cancel")
        self.cancel_selection_btn.clicked.connect(self.cancel_region_selection)
        self.cancel_selection_btn.setEnabled(False)
        region_controls.addWidget(self.cancel_selection_btn)
        
        # Selection mode controls
        region_controls.addWidget(QLabel("Selection Mode:"))
        self.selection_mode_group = QButtonGroup()
        
        self.freehand_radio = QRadioButton("Freehand (2 clicks)")
        self.freehand_radio.setToolTip("Click start point, then click end point manually")
        self.freehand_radio.setChecked(True)
        self.freehand_radio.toggled.connect(self.on_selection_mode_changed)
        self.selection_mode_group.addButton(self.freehand_radio)
        region_controls.addWidget(self.freehand_radio)
        
        self.target_size_radio = QRadioButton("Target Size")
        self.target_size_radio.setToolTip("Specify number of points, then click start point")
        self.target_size_radio.toggled.connect(self.on_selection_mode_changed)
        self.selection_mode_group.addButton(self.target_size_radio)
        region_controls.addWidget(self.target_size_radio)
        
        # Sample size controls
        self.sample_size_spin = QSpinBox()
        self.sample_size_spin.setMinimum(2)
        self.sample_size_spin.setMaximum(100000)
        self.sample_size_spin.setValue(400)
        self.sample_size_spin.setPrefix("Points: ")
        self.sample_size_spin.setEnabled(False)  # Disabled by default since freehand is selected
        region_controls.addWidget(self.sample_size_spin)
        
        self.use_last_size_btn = QPushButton("Use Last Size")
        self.use_last_size_btn.clicked.connect(self.use_last_sample_size)
        self.use_last_size_btn.setEnabled(False)
        region_controls.addWidget(self.use_last_size_btn)
        
        self.sample_size_label = QLabel("")
        self.sample_size_label.setStyleSheet("font-weight: bold; color: blue;")
        region_controls.addWidget(self.sample_size_label)
        
        self.clear_regions_btn = QPushButton("Clear All Regions")
        self.clear_regions_btn.clicked.connect(self.clear_all_regions)
        self.clear_regions_btn.setEnabled(False)
        region_controls.addWidget(self.clear_regions_btn)
        
        # E values toggle
        self.show_e_checkbox = QCheckBox("Show E values on graph")
        self.show_e_checkbox.setChecked(False)
        self.show_e_checkbox.stateChanged.connect(self.toggle_e_display)
        self.show_e_checkbox.setEnabled(False)
        region_controls.addWidget(self.show_e_checkbox)
        
        region_controls.addStretch()
        
        stress_layout.addLayout(region_controls)
        stress_group.setLayout(stress_layout)
        layout.addWidget(stress_group)
        
        widget.setLayout(layout)
        return widget
        
    def create_info_widget(self):
        """Create the right-side info widget."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Geometry parameters
        geom_group = QGroupBox("Geometry Parameters (Editable)")
        geom_layout = QVBoxLayout()
        
        # Create input fields for geometry parameters
        geom_inputs_layout = QGridLayout()
        
        # L0 input
        geom_inputs_layout.addWidget(QLabel("L0 (Initial Length):"), 0, 0)
        self.l0_input = QDoubleSpinBox()
        self.l0_input.setDecimals(3)
        self.l0_input.setRange(0.001, 10000.0)
        self.l0_input.setValue(1.0)
        self.l0_input.setSuffix(" mm")
        self.l0_input.setMinimumWidth(120)
        self.l0_input.valueChanged.connect(self.on_geometry_changed)
        geom_inputs_layout.addWidget(self.l0_input, 0, 1)
        
        # Width input
        geom_inputs_layout.addWidget(QLabel("Width:"), 1, 0)
        self.width_input = QDoubleSpinBox()
        self.width_input.setDecimals(3)
        self.width_input.setRange(0.001, 10000.0)
        self.width_input.setValue(1.0)
        self.width_input.setSuffix(" mm")
        self.width_input.setMinimumWidth(120)
        self.width_input.valueChanged.connect(self.on_geometry_changed)
        geom_inputs_layout.addWidget(self.width_input, 1, 1)
        
        # Thickness input
        geom_inputs_layout.addWidget(QLabel("Thickness:"), 2, 0)
        self.thickness_input = QDoubleSpinBox()
        self.thickness_input.setDecimals(3)
        self.thickness_input.setRange(0.001, 10000.0)
        self.thickness_input.setValue(1.0)
        self.thickness_input.setSuffix(" mm")
        self.thickness_input.setMinimumWidth(120)
        self.thickness_input.valueChanged.connect(self.on_geometry_changed)
        geom_inputs_layout.addWidget(self.thickness_input, 2, 1)
        
        # Calculated area (read-only display)
        geom_inputs_layout.addWidget(QLabel("Cross-sectional Area:"), 3, 0)
        self.area_display = QLineEdit()
        self.area_display.setReadOnly(True)
        self.area_display.setText("1.000 mm²")
        self.area_display.setMinimumWidth(120)
        geom_inputs_layout.addWidget(self.area_display, 3, 1)
        
        # Recalculate button
        self.recalc_btn = QPushButton("Recalculate with Current Values")
        self.recalc_btn.clicked.connect(self.recalculate_with_gui_params)
        self.recalc_btn.setEnabled(False)
        
        geom_layout.addLayout(geom_inputs_layout)
        geom_layout.addWidget(self.recalc_btn)
        
        geom_group.setLayout(geom_layout)
        layout.addWidget(geom_group)
        
        # Point info (on hover)
        point_group = QGroupBox("Point Information")
        point_layout = QVBoxLayout()
        self.point_info_text = QTextEdit()
        self.point_info_text.setReadOnly(True)
        self.point_info_text.setMaximumHeight(120)
        self.point_info_text.setText("Hover over data points to see details...")
        point_layout.addWidget(self.point_info_text)
        point_group.setLayout(point_layout)
        layout.addWidget(point_group)
        
        # Linear regions info
        regions_group = QGroupBox("Linear Regions Analysis")
        regions_layout = QVBoxLayout()
        
        # List of regions
        self.regions_list = QListWidget()
        self.regions_list.itemDoubleClicked.connect(self.on_region_double_clicked)
        regions_layout.addWidget(self.regions_list)
        
        # Remove region button
        remove_region_btn = QPushButton("Remove Selected Region")
        remove_region_btn.clicked.connect(self.remove_selected_region)
        regions_layout.addWidget(remove_region_btn)
        
        # Detailed info for selected region
        self.region_detail_text = QTextEdit()
        self.region_detail_text.setReadOnly(True)
        regions_layout.addWidget(self.region_detail_text)
        
        regions_group.setLayout(regions_layout)
        layout.addWidget(regions_group)
        
        widget.setLayout(layout)
        return widget
        
    def close_current_file(self):
        """Close the current file and reset all data."""
        reply = QMessageBox.question(
            self,
            "Close File",
            "Are you sure you want to close the current file?\n\nAll unsaved data will be lost.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Clear all data
                self.excel_file = None
                self.sheet_names = []
                self.current_sheet = None
                self.raw_data = None
                self.geometry_params = {}
                
                self.strain = None
                self.force = None
                self.stress = None
                self.raw_strain = None
                
                # Clear sheet-specific data
                self.sheet_regions = {}
                self.sheet_geometry = {}
                self.last_sample_size = 0
                
                # Clear UI elements
                self.sheet_combo.clear()
                self.regions_list.clear()
                self.region_detail_text.clear()
                self.point_info_text.clear()
                
                # Clear geometry inputs
                self.l0_input.setValue(0)
                self.width_input.setValue(0)
                self.thickness_input.setValue(0)
                self.area_display.setText("0.000 mm²")
                
                # Clear plot
                self.stress_canvas.ax.clear()
                self.stress_canvas.draw()
                
                # Reset canvas state
                self.stress_canvas.strain = None
                self.stress_canvas.stress = None
                self.stress_canvas.force = None
                self.stress_canvas.raw_data = None
                self.stress_canvas.selected_points = []
                self.stress_canvas.clear_all_regions()
                
                # Disable buttons that require data
                self.close_file_btn.setEnabled(False)
                self.export_excel_btn.setEnabled(False)
                self.export_plots_btn.setEnabled(False)
                self.export_all_sheets_btn.setEnabled(False)
                self.stats_btn.setEnabled(False)
                self.save_session_btn.setEnabled(False)
                self.select_region_btn.setEnabled(False)
                self.clear_regions_btn.setEnabled(False)
                self.show_e_checkbox.setEnabled(False)
                self.recalc_btn.setEnabled(False)
                self.use_last_size_btn.setEnabled(False)
                
                # Reset selection mode
                self.finish_selection_btn.setEnabled(False)
                self.cancel_selection_btn.setEnabled(False)
                self.sample_size_label.setText("")
                
                # Reset file label
                self.file_label.setText("No file loaded")
                self.file_label.setStyleSheet("color: gray; font-style: italic;")
                
                self.setWindowTitle("Stress-Strain Analysis Tool")
                QMessageBox.information(self, "File Closed", "File closed successfully. You can now load a new file.")
                
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Error Closing File",
                    f"An error occurred while closing the file:\n{str(e)}\n\nThe application may need to be restarted."
                )
    
    def load_excel_file(self):
        """Load an Excel file."""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select Excel File",
            "",
            "Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        
        if filename:
            try:
                self.excel_file = filename
                xl_file = pd.ExcelFile(filename)
                self.sheet_names = xl_file.sheet_names
                
                # Update UI
                self.sheet_combo.clear()
                self.sheet_combo.addItems(self.sheet_names)
                
                self.file_label.setText(f"Loaded: {Path(filename).name}")
                self.file_label.setStyleSheet("color: green; font-weight: bold;")
                
                self.close_file_btn.setEnabled(True)
                self.export_excel_btn.setEnabled(True)
                self.export_plots_btn.setEnabled(True)
                self.export_all_sheets_btn.setEnabled(True)
                self.stats_btn.setEnabled(True)
                self.save_session_btn.setEnabled(True)
                
                # Load first sheet
                if self.sheet_names:
                    self.load_sheet(self.sheet_names[0])
                    
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load Excel file:\n{str(e)}")
                
    def load_sheet(self, sheet_name):
        """Load and process a specific sheet."""
        if not self.excel_file:
            return
        
        # Save current sheet's regions and geometry before switching
        if self.current_sheet is not None:
            if self.stress_canvas.linear_regions:
                self.sheet_regions[self.current_sheet] = self.stress_canvas.linear_regions.copy()
            # Save current geometry parameters
            if hasattr(self, 'geometry_params'):
                self.sheet_geometry[self.current_sheet] = self.geometry_params.copy()
            
        try:
            # Read raw data
            self.raw_data = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=None)
            self.current_sheet = sheet_name
            
            # Check if we have saved geometry for this sheet
            if sheet_name in self.sheet_geometry:
                # Use previously saved geometry
                saved_geom = self.sheet_geometry[sheet_name]
                self.l0_input.setValue(saved_geom['L0'])
                self.width_input.setValue(saved_geom['Width'])
                self.thickness_input.setValue(saved_geom['Thickness'])
            else:
                # Extract geometry parameters from Excel (H3, I3, J3 in 0-indexed: [2, 7], [2, 8], [2, 9])
                try:
                    excel_l0 = float(self.raw_data.iloc[2, 7])  # H3
                    excel_area = float(self.raw_data.iloc[2, 8])  # I3
                    excel_thickness = float(self.raw_data.iloc[2, 9])  # J3
                    
                    # Calculate width from area and thickness (Area = Width × Thickness)
                    excel_width = excel_area / excel_thickness if excel_thickness > 0 else 1.0
                    
                    # Update GUI inputs with Excel values
                    self.l0_input.setValue(excel_l0)
                    self.width_input.setValue(excel_width)
                    self.thickness_input.setValue(excel_thickness)
                    
                except (IndexError, ValueError, KeyError):
                    # If Excel doesn't have geometry data, keep default values
                    QMessageBox.warning(self, "Missing Geometry", 
                                      "Geometry parameters not found in Excel. Using default values.")
            
            # Store current geometry from GUI inputs
            self.update_geometry_params()
            
            # Read data starting from row 2 (header)
            data_df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=1)
            
            # Extract strain and force (first two columns)
            self.raw_strain = pd.to_numeric(data_df.iloc[:, 0], errors='coerce').values
            self.force = pd.to_numeric(data_df.iloc[:, 1], errors='coerce').values
            
            # Remove NaN values
            valid_mask = ~(np.isnan(self.raw_strain) | np.isnan(self.force))
            self.raw_strain = self.raw_strain[valid_mask]
            self.force = self.force[valid_mask]
            
            # Calculate normalized strain and stress using GUI values
            self.strain = self.raw_strain / self.geometry_params['L0']
            self.stress = self.force / self.geometry_params['Area']
            
            # Enable recalculate button
            self.recalc_btn.setEnabled(True)
            
            # Clear previous regions BEFORE plotting (to avoid artist removal issues)
            self.regions_list.clear()
            self.region_detail_text.clear()
            # Clear region data without trying to remove artists (plot will be cleared anyway)
            self.stress_canvas.region_plots = []
            self.stress_canvas.linear_regions = []
            
            # Plot data
            self.force_canvas.plot_force_strain(
                self.strain, 
                self.force, 
                self.raw_data,
                f"Force-Strain: {sheet_name}"
            )
            
            self.stress_canvas.plot_stress_strain(
                self.strain, 
                self.stress, 
                self.force,
                self.raw_data,
                f"Stress-Strain: {sheet_name}"
            )
            
            # Enable region selection
            self.select_region_btn.setEnabled(True)
            self.clear_regions_btn.setEnabled(True)
            self.show_e_checkbox.setEnabled(True)
            
            # Restore saved regions for this sheet if any exist
            if sheet_name in self.sheet_regions:
                saved_regions = self.sheet_regions[sheet_name]
                reconstructed_regions = []
                
                for region_data in saved_regions:
                    # Recreate the region with current data
                    # Handle both dict (from saved session) and LinearRegion objects (from runtime)
                    if isinstance(region_data, dict):
                        new_region = LinearRegion(
                            region_data['start_idx'],
                            region_data['end_idx'],
                            self.strain,
                            self.stress,
                            region_data['name']
                        )
                    else:
                        new_region = LinearRegion(
                            region_data.start_idx,
                            region_data.end_idx,
                            self.strain,
                            self.stress,
                            region_data.name
                        )
                    
                    reconstructed_regions.append(new_region)
                    
                    # Add to plot and list
                    self.stress_canvas.add_linear_region(new_region)
                    
                    # Add to list widget
                    item = QListWidgetItem(new_region.name)
                    self.regions_list.addItem(item)
                
                # Update with reconstructed objects
                self.sheet_regions[sheet_name] = reconstructed_regions
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load sheet:\n{str(e)}")
            import traceback
            traceback.print_exc()
            
    def on_sheet_changed(self, sheet_name):
        """Handle sheet selection change."""
        if sheet_name:
            self.load_sheet(sheet_name)
    
    def update_geometry_params(self):
        """Update geometry parameters from GUI inputs."""
        l0 = self.l0_input.value()
        width = self.width_input.value()
        thickness = self.thickness_input.value()
        
        # Calculate area
        area = width * thickness
        
        # Update geometry params dictionary
        self.geometry_params = {
            'L0': l0,
            'Width': width,
            'Thickness': thickness,
            'Area': area
        }
        
        # Update area display
        self.area_display.setText(f"{area:.3f} mm²")
        
        # Save geometry for current sheet
        if self.current_sheet:
            self.sheet_geometry[self.current_sheet] = self.geometry_params.copy()
    
    def on_geometry_changed(self):
        """Handle changes to geometry input fields."""
        # Update calculated area
        width = self.width_input.value()
        thickness = self.thickness_input.value()
        area = width * thickness
        self.area_display.setText(f"{area:.3f} mm²")
    
    def recalculate_with_gui_params(self):
        """Recalculate strain and stress using current GUI geometry values."""
        if self.raw_strain is None or self.force is None:
            return
        
        # Update geometry params from GUI
        self.update_geometry_params()
        
        # Recalculate normalized strain and stress
        self.strain = self.raw_strain / self.geometry_params['L0']
        self.stress = self.force / self.geometry_params['Area']
        
        # Clear regions (they will be invalid with new calculations)
        self.clear_all_regions()
        
        # Replot with new calculations
        self.force_canvas.plot_force_strain(
            self.strain, 
            self.force, 
            self.raw_data,
            f"Force-Strain: {self.current_sheet}"
        )
        
        self.stress_canvas.plot_stress_strain(
            self.strain, 
            self.stress, 
            self.force,
            self.raw_data,
            f"Stress-Strain: {self.current_sheet}"
        )
        
        QMessageBox.information(
            self,
            "Recalculation Complete",
            f"Data recalculated with:\n"
            f"L0 = {self.geometry_params['L0']:.3f} mm\n"
            f"Width = {self.geometry_params['Width']:.3f} mm\n"
            f"Thickness = {self.geometry_params['Thickness']:.3f} mm\n"
            f"Area = {self.geometry_params['Area']:.3f} mm²"
        )
    
    def on_selection_mode_changed(self):
        """Handle selection mode change between freehand and target size."""
        is_target_mode = self.target_size_radio.isChecked()
        self.sample_size_spin.setEnabled(is_target_mode)
        if is_target_mode:
            self.sample_size_label.setText(f"Will select {self.sample_size_spin.value()} points")
        else:
            self.sample_size_label.setText("")
    
    def on_selection_updated(self, sample_size):
        """Handle selection update to show current sample size."""
        self.sample_size_label.setText(f"Current: {sample_size} points")
            
    def on_point_selected(self, idx, x, y, column, row):
        """Handle point selection (hover) event."""
        info_text = (f"Index: {idx}\n"
                    f"Excel Location: Column {column}, Row {row}\n"
                    f"Strain: {x:.6f}\n"
                    f"Stress: {y:.2f} MPa")
        
        if self.force is not None and idx < len(self.force):
            info_text += f"\nForce: {self.force[idx]:.2f} N"
        if self.raw_strain is not None and idx < len(self.raw_strain):
            info_text += f"\nRaw Strain: {self.raw_strain[idx]:.4f} mm"
            
        self.point_info_text.setText(info_text)
        
    def start_region_selection(self):
        """Start interactive region selection."""
        # Determine mode and target size
        if self.target_size_radio.isChecked():
            target_size = self.sample_size_spin.value()
        else:
            target_size = 0  # Freehand mode
        
        self.stress_canvas.start_selection_mode(target_size)
        self.select_region_btn.setEnabled(False)
        self.finish_selection_btn.setEnabled(True)
        self.cancel_selection_btn.setEnabled(True)
        
        if target_size > 0:
            msg = (f"Target Sample Size: {target_size} points\n\n"
                  "Click on ONE point to define the START of the region.\n"
                  "The region will automatically extend to the target size.\n\n"
                  "Double-click to auto-complete or click 'Finish Selection'.")
        else:
            msg = ("Freehand Selection Mode\n\n"
                  "Click on TWO points to define the linear region:\n"
                  "1. First click: START of region\n"
                  "2. Second click: END of region\n\n"
                  "Double-click on the second point to auto-complete\n"
                  "or click 'Finish Selection'.")
        
        QMessageBox.information(self, "Region Selection", msg)
        
    def finish_region_selection(self):
        """Finish region selection and add to list."""
        try:
            # Determine mode and target size
            if self.target_size_radio.isChecked():
                target_size = self.sample_size_spin.value()
            else:
                target_size = 0  # Freehand mode
            
            # Debug: Check actual state
            num_points = len(self.stress_canvas.selected_points)
            
            # Check if we have the right number of points
            if target_size > 0:
                # With target size, need only 1 point
                if num_points != 1:
                    QMessageBox.warning(
                        self,
                        "Invalid Selection",
                        f"With target sample size set to {target_size}, please select exactly ONE point (the start).\n\n"
                        f"Currently you have {num_points} point(s) selected.\n"
                        f"Please click on the graph to select a start point."
                    )
                    return
                start_idx = self.stress_canvas.selected_points[0]
                end_idx = start_idx + target_size - 1
                
                # Check bounds
                if end_idx >= len(self.strain):
                    QMessageBox.warning(
                        self,
                        "Invalid Sample Size",
                        f"Target sample size {target_size} exceeds available data from start point.\n"
                        f"Maximum available: {len(self.strain) - start_idx} points."
                    )
                    return
                
                actual_size = target_size
            else:
                # Without target size, need 2 points
                if num_points != 2:
                    QMessageBox.warning(
                        self,
                        "Invalid Selection",
                        f"Please select exactly TWO points before finishing.\n\n"
                        f"Currently you have {num_points} point(s) selected."
                    )
                    return
                
                start_idx = min(self.stress_canvas.selected_points)
                end_idx = max(self.stress_canvas.selected_points)
                actual_size = end_idx - start_idx + 1
            
            # Store this sample size for "Use Last Size" button
            self.last_sample_size = actual_size
            self.use_last_size_btn.setEnabled(True)
            
            # Create region
            region_num = len(self.stress_canvas.linear_regions) + 1
            region = LinearRegion(
                start_idx, end_idx,
                self.strain, self.stress,
                f"Region {region_num}"
            )
            
            # Add visual markers for the actual endpoints before adding to plot
            color = plt.cm.tab10(len(self.stress_canvas.linear_regions))
            start_marker, = self.stress_canvas.ax.plot([self.strain[start_idx]], [self.stress[start_idx]], 
                                      'o', color=color, markersize=8, 
                                      markeredgecolor='black', markeredgewidth=2, zorder=5)
            end_marker, = self.stress_canvas.ax.plot([self.strain[end_idx]], [self.stress[end_idx]], 
                                      's', color=color, markersize=8, 
                                      markeredgecolor='black', markeredgewidth=2, zorder=5)
            
            # Store endpoint markers
            self.stress_canvas.region_endpoint_markers.append((start_marker, end_marker))
            
            # Add to plot and list
            self.stress_canvas.add_linear_region(region)
            
            # Add to list widget
            item = QListWidgetItem(region.name)
            self.regions_list.addItem(item)
            
            # Show info
            self.region_detail_text.setText(region.get_info_text())
            
            # Update sample size label
            self.sample_size_label.setText(f"Last: {actual_size} points")
            
            # Clean up
            self.stress_canvas.stop_selection_mode()
            self.stress_canvas.clear_selection_markers()
            self.select_region_btn.setEnabled(True)
            self.finish_selection_btn.setEnabled(False)
            self.cancel_selection_btn.setEnabled(False)
            
            # Update E values display if checkbox is checked
            if self.show_e_checkbox.isChecked():
                self.stress_canvas.toggle_e_values(True)
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error Creating Region",
                f"An error occurred while creating the region:\n\n{str(e)}\n\nPlease try again."
            )
            import traceback
            traceback.print_exc()
    
    def use_last_sample_size(self):
        """Set the sample size spinner to the last used sample size."""
        if self.last_sample_size > 0:
            self.sample_size_spin.setValue(self.last_sample_size)
    
    def cancel_region_selection(self):
        """Cancel region selection."""
        self.stress_canvas.stop_selection_mode()
        self.stress_canvas.clear_selection_markers()
        self.select_region_btn.setEnabled(True)
        self.finish_selection_btn.setEnabled(False)
        self.cancel_selection_btn.setEnabled(False)
        
    def on_region_double_clicked(self, item):
        """Handle double-click on region in list."""
        idx = self.regions_list.row(item)
        if idx < len(self.stress_canvas.linear_regions):
            region = self.stress_canvas.linear_regions[idx]
            self.region_detail_text.setText(region.get_info_text())
            
    def toggle_e_display(self, state):
        """Toggle display of E values on the graph."""
        show = state == Qt.Checked
        self.stress_canvas.toggle_e_values(show)
    
    def remove_selected_region(self):
        """Remove the selected region from the list."""
        current_row = self.regions_list.currentRow()
        if current_row >= 0:
            try:
                # Remove from canvas (this updates the regions list)
                self.stress_canvas.remove_linear_region(current_row)
                
                # Remove from UI list
                self.regions_list.takeItem(current_row)
                
                # Clear detail text
                self.region_detail_text.clear()
                
                # Rebuild the entire list with correct numbering
                self.regions_list.clear()
                for i, region in enumerate(self.stress_canvas.linear_regions):
                    region.name = f"Region {i + 1}"
                    item = QListWidgetItem(region.name)
                    self.regions_list.addItem(item)
                    
            except Exception as e:
                QMessageBox.warning(
                    self,
                    "Error Removing Region",
                    f"An error occurred while removing the region:\n{str(e)}"
                )
        else:
            QMessageBox.information(
                self,
                "No Selection",
                "Please select a region to remove."
            )
                
    def clear_all_regions(self):
        """Clear all linear regions."""
        reply = QMessageBox.question(
            self,
            "Clear All Regions",
            "Are you sure you want to clear all linear regions?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Remove saved regions for current sheet
            if self.current_sheet in self.sheet_regions:
                del self.sheet_regions[self.current_sheet]
            
            self.stress_canvas.clear_all_regions()
            self.regions_list.clear()
            self.region_detail_text.clear()
            
    def export_to_excel(self):
        """Export analysis results to Excel."""
        if not self.excel_file or not self.current_sheet:
            QMessageBox.warning(self, "No Data", "Please load an Excel file first.")
            return
            
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export to Excel",
            f"{Path(self.excel_file).stem}_analyzed.xlsx",
            "Excel Files (*.xlsx)"
        )
        
        if filename:
            try:
                # Import openpyxl styles for formatting
                from openpyxl.styles import PatternFill, Font, Alignment
                
                # Read all sheets
                with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                    xl_file = pd.ExcelFile(self.excel_file)
                    
                    for sheet_name in xl_file.sheet_names:
                        # Read data
                        raw_data = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=None)
                        data_df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=1)
                        
                        # Get geometry - use GUI values if this is the current sheet, otherwise use Excel values
                        if sheet_name == self.current_sheet and hasattr(self, 'geometry_params'):
                            # Use current GUI values for the active sheet
                            L0 = self.geometry_params['L0']
                            Area = self.geometry_params['Area']
                            Width = self.geometry_params['Width']
                            Thickness = self.geometry_params['Thickness']
                        elif sheet_name in self.sheet_geometry:
                            # Use saved GUI values for other sheets
                            L0 = self.sheet_geometry[sheet_name]['L0']
                            Area = self.sheet_geometry[sheet_name]['Area']
                            Width = self.sheet_geometry[sheet_name]['Width']
                            Thickness = self.sheet_geometry[sheet_name]['Thickness']
                        else:
                            # Fall back to Excel values if GUI values not available
                            try:
                                L0 = float(raw_data.iloc[2, 7])
                                Area = float(raw_data.iloc[2, 8])
                                Thickness = float(raw_data.iloc[2, 9])
                                Width = Area / Thickness if Thickness > 0 else 1.0
                            except:
                                L0 = 1.0
                                Area = 1.0
                                Width = 1.0
                                Thickness = 1.0
                        
                        # Get strain and force
                        raw_strain = pd.to_numeric(data_df.iloc[:, 0], errors='coerce').values
                        force = pd.to_numeric(data_df.iloc[:, 1], errors='coerce').values
                        
                        valid_mask = ~(np.isnan(raw_strain) | np.isnan(force))
                        
                        # Calculate normalized strain and stress
                        calc_strain = np.full(len(data_df), np.nan)
                        calc_stress = np.full(len(data_df), np.nan)
                        calc_strain[valid_mask] = raw_strain[valid_mask] / L0
                        calc_stress[valid_mask] = force[valid_mask] / Area
                        
                        # Keep only first 3 columns (A, B, C) and add E, F
                        # Create new dataframe with proper column structure
                        result_df = data_df.iloc[:, :3].copy()  # Columns A, B, C
                        result_df[''] = ''  # Column D (empty)
                        result_df['Normalized_Strain'] = calc_strain  # Column E
                        result_df['Stress_MPa'] = calc_stress  # Column F
                        
                        # Write to Excel
                        result_df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=1)
                        
                        # Get worksheet to add geometry parameters and regions
                        worksheet = writer.sheets[sheet_name]
                        
                        # Write geometry parameters used for calculations (in first row, starting at column H)
                        # This ensures we know what values were used for the analysis
                        geom_start_col = 8  # Column H
                        worksheet.cell(1, geom_start_col, "Geometry Parameters Used:")
                        worksheet.cell(1, geom_start_col).font = Font(bold=True, size=11)
                        
                        worksheet.cell(1, geom_start_col + 1, "L0:")
                        worksheet.cell(1, geom_start_col + 2, L0)
                        worksheet.cell(1, geom_start_col + 3, "mm")
                        
                        worksheet.cell(1, geom_start_col + 4, "Width:")
                        worksheet.cell(1, geom_start_col + 5, Width)
                        worksheet.cell(1, geom_start_col + 6, "mm")
                        
                        worksheet.cell(1, geom_start_col + 7, "Thickness:")
                        worksheet.cell(1, geom_start_col + 8, Thickness)
                        worksheet.cell(1, geom_start_col + 9, "mm")
                        
                        worksheet.cell(1, geom_start_col + 10, "Area:")
                        worksheet.cell(1, geom_start_col + 11, Area)
                        worksheet.cell(1, geom_start_col + 12, "mm²")
                        
                        # Determine which regions to export for this sheet
                        regions_to_export = []
                        if sheet_name == self.current_sheet:
                            # For current sheet, use current regions
                            regions_to_export = self.stress_canvas.linear_regions
                        elif sheet_name in self.sheet_regions:
                            # For other sheets, use saved regions
                            regions_to_export = self.sheet_regions[sheet_name]
                        
                        # Add analysis results if there are any regions
                        if regions_to_export:
                            # Write results for each region starting at column H (index 8), row 3 onwards
                            # Row 1 has geometry parameters
                            # Columns: A=Strain, B=Force, C=Time, D=Empty, E=Norm.Strain, F=Stress, G=Empty, H+=Results
                            start_col = 8  # Column H (1-indexed for openpyxl)
                            for i, region in enumerate(regions_to_export):
                                col = start_col + i * 4  # Each region takes 4 columns (label, value, unit, space)
                                row_start = 3  # Start at row 3 (row 1 has geometry)
                                
                                worksheet.cell(row_start, col, f"{region.name}")
                                worksheet.cell(row_start, col).font = Font(bold=True, size=11)
                                
                                worksheet.cell(row_start + 1, col, "Elastic Modulus (E)")
                                worksheet.cell(row_start + 1, col + 1, float(f"{region.elastic_modulus:.2f}"))
                                worksheet.cell(row_start + 1, col + 2, "MPa")
                                
                                worksheet.cell(row_start + 2, col, "R²")
                                worksheet.cell(row_start + 2, col + 1, float(f"{region.r_squared:.6f}"))
                                
                                worksheet.cell(row_start + 3, col, "Intercept")
                                worksheet.cell(row_start + 3, col + 1, float(f"{region.intercept:.4f}"))
                                worksheet.cell(row_start + 3, col + 2, "MPa")
                                
                                worksheet.cell(row_start + 4, col, "Start Index")
                                worksheet.cell(row_start + 4, col + 1, region.start_idx)
                                
                                worksheet.cell(row_start + 5, col, "End Index")
                                worksheet.cell(row_start + 5, col + 1, region.end_idx)
                                
                                # Add formatting
                                header_fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
                                for row in range(row_start, row_start + 6):
                                    worksheet.cell(row, col).fill = header_fill
                                    worksheet.cell(row, col).font = Font(bold=True)
                                    worksheet.cell(row, col).alignment = Alignment(horizontal='left')
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Data exported successfully to:\n{filename}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export Excel:\n{str(e)}")
                import traceback
                traceback.print_exc()
                
    def open_statistics_window(self):
        """Open the statistics window for E value analysis."""
        if not self.excel_file:
            QMessageBox.warning(self, "No Data", "Please load an Excel file first.")
            return
        
        # Collect all regions from all sheets
        all_regions = []
        
        # Add regions from current sheet
        if self.current_sheet and self.stress_canvas.linear_regions:
            for region in self.stress_canvas.linear_regions:
                all_regions.append((self.current_sheet, region))
        
        # Add regions from other sheets
        for sheet_name, regions in self.sheet_regions.items():
            if sheet_name != self.current_sheet:
                for region in regions:
                    all_regions.append((sheet_name, region))
        
        if not all_regions:
            QMessageBox.warning(self, "No Regions", "Please define at least one linear region first.")
            return
        
        # Open statistics dialog
        dialog = StatisticsDialog(all_regions, self)
        dialog.exec_()
    
    def export_current_plots(self):
        """Export current sheet plots to image files."""
        if not self.excel_file or not self.current_sheet:
            QMessageBox.warning(self, "No Data", "Please load an Excel file first.")
            return
            
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Directory for Current Sheet Plots",
            str(Path(self.excel_file).parent)
        )
        
        if directory:
            try:
                # Export force-strain plot
                force_file = Path(directory) / f"{self.current_sheet}_force_strain.png"
                self.force_canvas.export_plot(str(force_file))
                
                # Export stress-strain plot
                stress_file = Path(directory) / f"{self.current_sheet}_stress_strain.png"
                self.stress_canvas.export_plot(str(stress_file))
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Plots saved to:\n{directory}\n\n"
                    f"Files:\n- {force_file.name}\n- {stress_file.name}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export plots:\n{str(e)}")
    
    def export_all_sheets_plots(self):
        """Export stress-strain plots for all sheets."""
        if not self.excel_file:
            QMessageBox.warning(self, "No Data", "Please load an Excel file first.")
            return
            
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Directory for All Sheets Plots",
            str(Path(self.excel_file).parent)
        )
        
        if directory:
            try:
                # Save current sheet state
                original_sheet = self.current_sheet
                
                # Create a temporary canvas for plotting
                temp_figure = Figure(figsize=(10, 6))
                temp_ax = temp_figure.add_subplot(111)
                
                exported_files = []
                
                # Iterate through all sheets
                for sheet_name in self.sheet_names:
                    # Read and process sheet data
                    raw_data = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=None)
                    data_df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=1)
                    
                    # Get geometry
                    L0 = float(raw_data.iloc[2, 7])
                    Area = float(raw_data.iloc[2, 8])
                    
                    # Get strain and force
                    raw_strain = pd.to_numeric(data_df.iloc[:, 0], errors='coerce').values
                    force = pd.to_numeric(data_df.iloc[:, 1], errors='coerce').values
                    
                    valid_mask = ~(np.isnan(raw_strain) | np.isnan(force))
                    raw_strain = raw_strain[valid_mask]
                    force = force[valid_mask]
                    
                    # Calculate normalized strain and stress
                    strain = raw_strain / L0
                    stress = force / Area
                    
                    # Clear and plot
                    temp_ax.clear()
                    temp_ax.plot(strain, stress, 'b-', linewidth=1.5, label='Stress-Strain')
                    
                    # Add regions if they exist for this sheet
                    if sheet_name in self.sheet_regions:
                        for idx, region in enumerate(self.sheet_regions[sheet_name]):
                            color = plt.cm.tab10(idx)
                            
                            # Recreate region with current data
                            region_strain = strain[region.start_idx:region.end_idx+1]
                            region_stress = stress[region.start_idx:region.end_idx+1]
                            
                            # Plot points
                            temp_ax.plot(region_strain, region_stress, 'o', 
                                       color=color, markersize=4, alpha=0.6, label=region.name)
                            
                            # Plot fit line
                            fit_strain = np.array([region_strain[0], region_strain[-1]])
                            fit_y = region.slope * fit_strain + region.intercept
                            temp_ax.plot(fit_strain, fit_y, '--', color=color, linewidth=2,
                                       label=f'{region.name} Fit (R²={region.r_squared:.4f})')
                            
                            # Add E value annotation if show_e_values is enabled
                            if self.stress_canvas.show_e_values:
                                mid_x = region_strain[len(region_strain)//2]
                                mid_y = region_stress[len(region_stress)//2]
                                temp_ax.annotate(f'E = {region.elastic_modulus:.2f} MPa',
                                               xy=(mid_x, mid_y),
                                               xytext=(mid_x * 1.3, mid_y * 1.1),
                                               fontsize=10, fontweight='bold',
                                               bbox=dict(boxstyle='round,pad=0.4', facecolor='yellow', alpha=0.7),
                                               arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))
                    
                    # Add regions from current sheet if it matches
                    elif sheet_name == original_sheet and self.stress_canvas.linear_regions:
                        for idx, region in enumerate(self.stress_canvas.linear_regions):
                            color = plt.cm.tab10(idx)
                            temp_ax.plot(region.strain, region.stress, 'o', 
                                       color=color, markersize=4, alpha=0.6, label=region.name)
                            
                            fit_strain = np.array([region.strain[0], region.strain[-1]])
                            fit_y = region.slope * fit_strain + region.intercept
                            temp_ax.plot(fit_strain, fit_y, '--', color=color, linewidth=2,
                                       label=f'{region.name} Fit (R²={region.r_squared:.4f})')
                            
                            # Add E value annotation if show_e_values is enabled
                            if self.stress_canvas.show_e_values:
                                mid_x = region.strain[len(region.strain)//2]
                                mid_y = region.stress[len(region.stress)//2]
                                temp_ax.annotate(f'E = {region.elastic_modulus:.2f} MPa',
                                               xy=(mid_x, mid_y),
                                               xytext=(mid_x * 1.3, mid_y * 1.1),
                                               fontsize=10, fontweight='bold',
                                               bbox=dict(boxstyle='round,pad=0.4', facecolor='yellow', alpha=0.7),
                                               arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))
                    
                    temp_ax.set_xlabel('Normalized Strain [-]', fontsize=11, fontweight='bold')
                    temp_ax.set_ylabel('Stress [MPa]', fontsize=11, fontweight='bold')
                    temp_ax.set_title(f'Stress-Strain: {sheet_name}', fontsize=12, fontweight='bold')
                    temp_ax.grid(True, alpha=0.3, linestyle='--')
                    temp_ax.legend()
                    
                    # Save plot
                    plot_file = Path(directory) / f"{sheet_name}_stress_strain.png"
                    temp_figure.savefig(str(plot_file), dpi=300, bbox_inches='tight')
                    exported_files.append(plot_file.name)
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Exported {len(exported_files)} plots to:\n{directory}\n\n"
                    f"Files: {', '.join(exported_files[:3])}{'...' if len(exported_files) > 3 else ''}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export plots:\n{str(e)}")
                import traceback
                traceback.print_exc()
    
    def save_session(self):
        """Save the current session to a file."""
        if not self.excel_file:
            QMessageBox.warning(self, "No Data", "Please load an Excel file first.")
            return
        
        # Save current sheet's regions and geometry before saving session
        if self.current_sheet is not None:
            if self.stress_canvas.linear_regions:
                self.sheet_regions[self.current_sheet] = self.stress_canvas.linear_regions.copy()
            if hasattr(self, 'geometry_params'):
                self.sheet_geometry[self.current_sheet] = self.geometry_params.copy()
        
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Session",
            f"{Path(self.excel_file).stem}_session.pkl",
            "Session Files (*.pkl);;All Files (*)"
        )
        
        if filename:
            try:
                session_data = {
                    'excel_file': self.excel_file,
                    'current_sheet': self.current_sheet,
                    'sheet_regions': {},
                    'sheet_geometry': self.sheet_geometry,  # Save all geometry parameters
                    'version': '1.1',  # Updated version
                    'saved_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Save regions data (not the full objects, just the essential info)
                for sheet_name, regions in self.sheet_regions.items():
                    session_data['sheet_regions'][sheet_name] = [
                        {
                            'name': region.name,
                            'start_idx': region.start_idx,
                            'end_idx': region.end_idx,
                            'elastic_modulus': region.elastic_modulus,
                            'r_squared': region.r_squared,
                            'intercept': region.intercept,
                            'slope': region.slope,
                            'std_err': region.std_err,
                            'p_value': region.p_value
                        }
                        for region in regions
                    ]
                
                with open(filename, 'wb') as f:
                    pickle.dump(session_data, f)
                
                QMessageBox.information(
                    self,
                    "Save Successful",
                    f"Session saved to:\n{filename}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save session:\n{str(e)}")
                import traceback
                traceback.print_exc()
    
    def load_session(self):
        """Load a previously saved session."""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Load Session",
            "",
            "Session Files (*.pkl);;All Files (*)"
        )
        
        if filename:
            try:
                with open(filename, 'rb') as f:
                    session_data = pickle.load(f)
                
                # Check if the Excel file exists
                excel_file = session_data['excel_file']
                if not Path(excel_file).exists():
                    # Ask user to locate the file
                    QMessageBox.warning(
                        self,
                        "File Not Found",
                        f"The original Excel file was not found:\n{excel_file}\n\nPlease locate it."
                    )
                    excel_file, _ = QFileDialog.getOpenFileName(
                        self,
                        "Locate Excel File",
                        str(Path(excel_file).parent),
                        "Excel Files (*.xlsx *.xls);;All Files (*)"
                    )
                    if not excel_file:
                        return
                
                # Load the Excel file
                self.excel_file = excel_file
                xl_file = pd.ExcelFile(excel_file)
                self.sheet_names = xl_file.sheet_names
                
                # Update UI
                self.sheet_combo.clear()
                self.sheet_combo.addItems(self.sheet_names)
                
                self.file_label.setText(f"Loaded: {Path(excel_file).name}")
                self.file_label.setStyleSheet("color: green; font-weight: bold;")
                
                self.export_excel_btn.setEnabled(True)
                self.export_plots_btn.setEnabled(True)
                self.export_all_sheets_btn.setEnabled(True)
                self.stats_btn.setEnabled(True)
                self.save_session_btn.setEnabled(True)
                
                # Load saved geometry parameters for all sheets
                if 'sheet_geometry' in session_data:
                    self.sheet_geometry = session_data['sheet_geometry']
                else:
                    self.sheet_geometry = {}
                
                # Reconstruct regions from saved data for ALL sheets
                self.sheet_regions = {}
                for sheet_name, regions_data in session_data['sheet_regions'].items():
                    if sheet_name in self.sheet_names:
                        # Read data for this sheet to reconstruct regions
                        try:
                            raw_data_sheet = pd.read_excel(excel_file, sheet_name=sheet_name, header=None)
                            data_df_sheet = pd.read_excel(excel_file, sheet_name=sheet_name, header=1)
                            
                            # Get geometry for this sheet
                            L0_sheet = float(raw_data_sheet.iloc[2, 7])
                            Area_sheet = float(raw_data_sheet.iloc[2, 8])
                            
                            # Get strain and force for this sheet
                            raw_strain_sheet = pd.to_numeric(data_df_sheet.iloc[:, 0], errors='coerce').values
                            force_sheet = pd.to_numeric(data_df_sheet.iloc[:, 1], errors='coerce').values
                            
                            valid_mask_sheet = ~(np.isnan(raw_strain_sheet) | np.isnan(force_sheet))
                            raw_strain_sheet = raw_strain_sheet[valid_mask_sheet]
                            force_sheet = force_sheet[valid_mask_sheet]
                            
                            # Calculate normalized strain and stress for this sheet
                            strain_sheet = raw_strain_sheet / L0_sheet
                            stress_sheet = force_sheet / Area_sheet
                            
                            # Reconstruct regions for this sheet
                            reconstructed_regions = []
                            for region_data in regions_data:
                                new_region = LinearRegion(
                                    region_data['start_idx'],
                                    region_data['end_idx'],
                                    strain_sheet,
                                    stress_sheet,
                                    region_data['name']
                                )
                                reconstructed_regions.append(new_region)
                            
                            self.sheet_regions[sheet_name] = reconstructed_regions
                        except Exception as e:
                            print(f"Warning: Could not reconstruct regions for sheet {sheet_name}: {e}")
                
                # Load the saved current sheet or first sheet
                target_sheet = session_data.get('current_sheet')
                if target_sheet and target_sheet in self.sheet_names:
                    self.sheet_combo.setCurrentText(target_sheet)
                    self.load_sheet_with_saved_regions(target_sheet)
                elif self.sheet_names:
                    self.load_sheet_with_saved_regions(self.sheet_names[0])
                
                QMessageBox.information(
                    self,
                    "Load Successful",
                    f"Session loaded successfully!\n\nSaved: {session_data.get('saved_date', 'Unknown date')}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load session:\n{str(e)}")
                import traceback
                traceback.print_exc()
    
    def load_sheet_with_saved_regions(self, sheet_name):
        """Load sheet and restore saved regions from session data."""
        if not self.excel_file:
            return
        
        try:
            # Read raw data
            self.raw_data = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=None)
            self.current_sheet = sheet_name
            
            # Check if we have saved geometry for this sheet
            if sheet_name in self.sheet_geometry:
                # Use previously saved geometry
                saved_geom = self.sheet_geometry[sheet_name]
                self.l0_input.setValue(saved_geom['L0'])
                self.width_input.setValue(saved_geom['Width'])
                self.thickness_input.setValue(saved_geom['Thickness'])
            else:
                # Extract geometry parameters from Excel
                try:
                    excel_l0 = float(self.raw_data.iloc[2, 7])
                    excel_area = float(self.raw_data.iloc[2, 8])
                    excel_thickness = float(self.raw_data.iloc[2, 9])
                    excel_width = excel_area / excel_thickness if excel_thickness > 0 else 1.0
                    
                    self.l0_input.setValue(excel_l0)
                    self.width_input.setValue(excel_width)
                    self.thickness_input.setValue(excel_thickness)
                except:
                    pass  # Keep default values
            
            # Update geometry params from GUI
            self.update_geometry_params()
            
            # Read data starting from row 2
            data_df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=1)
            
            # Extract strain and force
            self.raw_strain = pd.to_numeric(data_df.iloc[:, 0], errors='coerce').values
            self.force = pd.to_numeric(data_df.iloc[:, 1], errors='coerce').values
            
            # Remove NaN values
            valid_mask = ~(np.isnan(self.raw_strain) | np.isnan(self.force))
            self.raw_strain = self.raw_strain[valid_mask]
            self.force = self.force[valid_mask]
            
            # Calculate normalized strain and stress using GUI values
            self.strain = self.raw_strain / self.geometry_params['L0']
            self.stress = self.force / self.geometry_params['Area']
            
            # Enable recalculate button
            self.recalc_btn.setEnabled(True)
            
            # Clear previous regions
            self.regions_list.clear()
            self.region_detail_text.clear()
            self.stress_canvas.region_plots = []
            self.stress_canvas.linear_regions = []
            self.stress_canvas.region_annotations = []
            
            # Plot data
            self.force_canvas.plot_force_strain(
                self.strain, 
                self.force, 
                self.raw_data,
                f"Force-Strain: {sheet_name}"
            )
            
            self.stress_canvas.plot_stress_strain(
                self.strain, 
                self.stress, 
                self.force,
                self.raw_data,
                f"Stress-Strain: {sheet_name}"
            )
            
            # Enable region selection
            self.select_region_btn.setEnabled(True)
            self.clear_regions_btn.setEnabled(True)
            self.show_e_checkbox.setEnabled(True)
            
            # Restore saved regions if they exist (from session data as dicts)
            if sheet_name in self.sheet_regions:
                saved_regions_data = self.sheet_regions[sheet_name]
                reconstructed_regions = []
                
                for region_data in saved_regions_data:
                    # Recreate the region with current data
                    if isinstance(region_data, dict):
                        # From saved session (dict format)
                        new_region = LinearRegion(
                            region_data['start_idx'],
                            region_data['end_idx'],
                            self.strain,
                            self.stress,
                            region_data['name']
                        )
                    else:
                        # From runtime (LinearRegion object)
                        new_region = LinearRegion(
                            region_data.start_idx,
                            region_data.end_idx,
                            self.strain,
                            self.stress,
                            region_data.name
                        )
                    
                    reconstructed_regions.append(new_region)
                    
                    # Add to plot and list
                    self.stress_canvas.add_linear_region(new_region)
                    
                    # Add to list widget
                    item = QListWidgetItem(new_region.name)
                    self.regions_list.addItem(item)
                
                # Update sheet_regions with reconstructed objects
                self.sheet_regions[sheet_name] = reconstructed_regions
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load sheet:\n{str(e)}")
            import traceback
            traceback.print_exc()


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern look
    
    window = StressStrainGUI()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
