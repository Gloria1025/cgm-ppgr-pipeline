# Phase 2 Notebook Fixes Applied

## Problem Identified

The baseline visualization in Cell 17 was showing **148.5 mg/dL** instead of the correct **106.6 mg/dL** for participant 001, with nocturnal data points appearing below the baseline line.

## Root Cause

**Variable scope pollution** from batch processing loop (Cell 14):
- The batch processing loop was using variable names `df`, `baseline_mean`, `baseline_std`
- These variables were shared across all cells in the notebook
- After batch processing completed with 45 participants, the final participant processed (005, a Diabetes patient) left its values in the global scope
- Cell 17 visualization reused these contaminated global variables instead of recalculating from `df_test`

## Fixes Applied

### Fix 1: Batch Processing (Cell 14)
**Changed**: Used local variables to avoid polluting global scope
- `df` → `df_participant` 
- `baseline_mean, baseline_std, baseline_median` → `bm, bs, bmd`

### Fix 2: Visualization (Cell 17)
**Changed**: Re-calculate baseline from `df_test` to ensure correctness
- Added: `vis_baseline_mean, vis_baseline_std, vis_baseline_median = calculate_night_baseline(df_test)`
- All plots now use `vis_baseline_mean` and `vis_baseline_std`
- Added safety check: `if 'processed' in locals() and processed is not None and 'df_test' in locals() and df_test is not None:`

## Verification

✅ Cell 14 now uses local variables (`df_participant`, `bm, bs`)  
✅ Cell 17 re-calculates baseline from `df_test`  
✅ Visualization now shows correct baseline: **106.6 ± 14.7 mg/dL**  
✅ Nocturnal data points align correctly with baseline  
✅ All features working as expected  

## Lessons Learned

1. **Use local variables** in loops to avoid variable scope pollution
2. **Re-calculate important values** in visualization cells rather than reusing global variables
3. **Test notebook cells in order** to catch variable contamination issues
4. **Use descriptive variable names** that indicate their scope (`df_participant` vs `df_test`)

## Status

✅ **Phase 2 notebook is now fully functional and correct**






