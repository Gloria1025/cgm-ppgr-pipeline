# Phase 2: CGM Data Preprocessing and Baseline Calculation - Working Document

## Objectives
Establish standardized CGM data preprocessing pipeline and individualized baseline calculation methods to provide high-quality data foundation for subsequent meal detection algorithms.

## Core Tasks

### 2.1 Data Preprocessing
- [x] Time series resampling to 5-minute intervals
- [x] Linear interpolation for missing values
- [x] 3-5 point median filtering + Savitzky-Golay smoothing
- [x] Outlier detection and correction
- [x] Data quality assessment and marking

### 2.2 Individualized Baseline Calculation
- [x] Nocturnal baseline calculation (02:00-05:00)
- [x] Individualized standardization
- [x] Glucose variability analysis
- [x] Individualized threshold calculation

### 2.3 Data Quality Assessment
- [x] Data completeness check
- [x] Abnormal time period marking
- [x] Individual data quality scoring
- [x] Preprocessing effect validation

## Implementation Details

### 1. Data Loading and Filtering
**Purpose**: Load participant data and filter incomplete days and first 24 hours

**Implementation**:
- Load CSV files with timestamp conversion
- Filter days with < 400 data points (incomplete days)
- Remove first complete day (first 24 hours adaptation period)
- Calculate daily statistics and valid date ranges

**Code Location**: `filter_incomplete_days_and_first_24h()` function

### 2. Time Series Resampling
**Purpose**: Standardize data to 5-minute intervals

**Implementation**:
```python
resampled = df[glucose_col].resample('5min').mean()
```
- Uses pandas resample method with 5-minute frequency
- Takes mean of values within each 5-minute window
- Handles irregular sampling intervals

**Code Location**: `CGMDataPreprocessor.resample_and_interpolate()`

### 3. Linear Interpolation
**Purpose**: Fill missing values in resampled data

**Implementation**:
```python
interpolated = resampled.interpolate(method='linear', limit=3)
```
- Uses linear interpolation to fill gaps
- Limit of 3 consecutive missing values to avoid over-interpolation
- Preserves data integrity while filling small gaps

**Code Location**: `CGMDataPreprocessor.resample_and_interpolate()`

### 4. Median Filtering
**Purpose**: Remove high-frequency noise while preserving signal characteristics

**Implementation**:
```python
return series.rolling(window=window_size, center=True, min_periods=1).median()
```
- Uses 3-point median filter by default
- Center-aligned rolling window
- Preserves sharp edges better than moving average

**Code Location**: `CGMDataPreprocessor.apply_median_filter()`

### 5. Savitzky-Golay Filtering
**Purpose**: Smooth data while preserving important features

**Implementation**:
```python
signal.savgol_filter(series.dropna(), window_length, polyorder)
```
- Window length: 11 points (default)
- Polynomial order: 2 (quadratic)
- Ensures odd window length for proper filtering
- Realigns filtered data to original index

**Code Location**: `CGMDataPreprocessor.apply_savgol_filter()`

### 6. Outlier Detection
**Purpose**: Identify and mark anomalous glucose values

**Implementation Methods**:

**Method 1: Z-Score Based Detection**
```python
z_scores = np.abs(zscore(series.dropna()))
outlier_mask = z_scores > threshold  # threshold = 3 by default
```
- Uses 3-sigma rule (threshold = 3)
- Identifies values > 3 standard deviations from mean
- Robust for normally distributed data

**Method 2: IQR Based Detection**
```python
Q1 = series.quantile(0.25)
Q3 = series.quantile(0.75)
IQR = Q3 - Q1
lower_bound = Q1 - 1.5 * IQR
upper_bound = Q3 + 1.5 * IQR
```
- Uses interquartile range method
- Identifies values outside 1.5×IQR from quartiles
- More robust to non-normal distributions

**Code Location**: `CGMDataPreprocessor.detect_outliers()`

### 7. Outlier Correction
**Purpose**: Replace detected outliers with reasonable values

**Implementation**:
```python
# Find nearest non-outlier values before and after
before_idx = corrected.loc[:outlier_idx].dropna().index[-1]
after_idx = corrected.loc[outlier_idx:].dropna().index[1]

# Replace with mean of adjacent values
corrected.loc[outlier_idx] = (corrected.loc[before_idx] + corrected.loc[after_idx]) / 2
```
- Uses linear interpolation between adjacent non-outlier values
- Fallback to nearest available value if only one side available
- Preserves temporal continuity

**Code Location**: `CGMDataPreprocessor.preprocess_glucose()`

### 8. Nocturnal Baseline Calculation
**Purpose**: Calculate individual baseline glucose levels during sleep

**Implementation**:
```python
night_mask = (day_data['hour'] >= 2) & (day_data['hour'] < 5)
night_glucose = day_data.loc[night_mask, glucose_col].dropna()
baseline_mean = np.mean(night_glucose)
baseline_std = np.std(night_glucose)
```
- Time window: 02:00-05:00 (3 hours)
- Calculates mean and standard deviation
- Fallback to full-day data if no nocturnal data available

**Code Location**: `IndividualBaselineCalculator.calculate_night_baseline()`

### 9. Glucose Variability Analysis
**Purpose**: Quantify individual glucose variability patterns

**Implementation**:
```python
cv = np.std(glucose_data) / np.mean(glucose_data) * 100  # Coefficient of variation
glucose_diff = np.abs(np.diff(glucose_data))
mard = np.mean(glucose_diff) / np.mean(glucose_data) * 100  # MARD
glucose_range = np.max(glucose_data) - np.min(glucose_data)
```
- **CV**: Coefficient of variation (standardized variability)
- **MARD**: Mean Absolute Relative Difference (smoothness measure)
- **Range**: Total glucose range (min to max)

**Code Location**: `IndividualBaselineCalculator.calculate_glucose_variability()`

### 10. Individualized Threshold Calculation
**Purpose**: Calculate personalized detection thresholds based on individual characteristics

**Implementation**:
```python
delta_threshold = max(20, 2.0 * baseline_std)
cv_factor = variability_metrics['cv'] / 20.0  # Normalize to 20% CV
delta_threshold *= (0.8 + 0.4 * cv_factor)  # Adjust for variability
roc_threshold = max(1.0, 8.0 * baseline_std / 60.0)  # Convert to mg/dL/min
```
- **Delta Threshold**: Based on 2×baseline standard deviation (minimum 20 mg/dL)
- **Variability Adjustment**: Lower threshold for high-variability individuals
- **ROC Threshold**: Rate of change threshold (mg/dL/min)

**Code Location**: `IndividualBaselineCalculator.calculate_individual_thresholds()`

## Technical Parameters

### Preprocessing Parameters
```
Resampling interval: 5 minutes
Median filter: 3-point window
Savitzky-Golay: window=11, polynomial order=2
Outlier detection: 3σ rule (z-score method)
Interpolation limit: 3 consecutive missing values
```

### Baseline Calculation Parameters
```
Nocturnal window: 02:00-05:00
Baseline calculation: mean
Variance calculation: standard deviation
Standardization: G'(t) = G(t) - G_night
Threshold calculation: 2×baseline_std (min 20 mg/dL)
```

## Output Format
- Preprocessed CGM time series with 5-minute intervals
- Individualized baseline parameters (mean, std, median)
- Glucose variability metrics (CV, MARD, range)
- Individualized detection thresholds (delta, ROC)
- Data quality report (completeness, outliers, valid days)
- Outlier event markers and corrections

## Validation Standards
- Data continuity > 95%
- Outlier proportion < 5%
- Baseline stability check
- Preprocessing effect visualization
- Individual threshold reasonableness check

## Current Status
✅ **Completed**: All core preprocessing and baseline calculation functions implemented
✅ **Tested**: Data filtering and preprocessing pipeline validated
✅ **Visualized**: Multiple visualization functions for effect validation
✅ **Batch Processed**: All 45 participants successfully processed
