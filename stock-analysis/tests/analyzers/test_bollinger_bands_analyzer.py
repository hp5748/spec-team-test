"""
Test cases for Bollinger Bands Analyzer.

This module contains comprehensive tests for the BollingerBandsAnalyzer class
following TDD principles. Tests are written before implementation.

Test Categories:
1. Normal calculation tests - Verify basic Bollinger Bands computation
2. Bandwidth calculation tests - Verify bandwidth indicator
3. %B indicator tests - Verify percent_b calculation
4. Boundary condition tests - Handle edge cases
5. Signal detection tests - Detect upper/lower band breakouts
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime

# Import test fixtures
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tests.fixtures.bollinger_test_data import (
    get_simple_test_data,
    get_constant_price_data,
    get_volatile_data,
    get_insufficient_data,
    get_empty_data,
    get_missing_close_data,
    get_nan_data,
    get_breakout_upper_data,
    get_breakout_lower_data,
    get_calculated_bollinger_values
)


class TestBollingerBandsAnalyzerImport:
    """Test that the analyzer can be imported."""

    def test_import_bollinger_bands_analyzer(self):
        """Test that BollingerBandsAnalyzer can be imported."""
        # This test will fail until the analyzer is implemented
        with pytest.raises(ImportError):
            from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
            analyzer = BollingerBandsAnalyzer()


class TestBollingerBandsAnalyzerBasic:
    """Basic tests for BollingerBandsAnalyzer."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test fixtures."""
        # This will fail until implementation exists
        pass

    def test_analyzer_name(self):
        """Test that analyzer has correct name."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        assert analyzer.name == "BollingerBands"

    def test_analyzer_description(self):
        """Test that analyzer has a description."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        assert analyzer.description is not None
        assert len(analyzer.description) > 0

    def test_default_params(self):
        """Test default parameters are correct."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        assert analyzer.default_params == {'n': 20, 'p': 2}


class TestBollingerBandsNormalCalculation:
    """Test normal Bollinger Bands calculation."""

    def test_calculate_returns_dataframe(self):
        """Test that calculate returns a DataFrame."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df)

        assert isinstance(result, pd.DataFrame)

    def test_calculate_returns_correct_columns(self):
        """Test that calculate returns correct columns."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df)

        expected_columns = ['upper_band', 'middle_band', 'lower_band', 'bandwidth', 'percent_b']
        for col in expected_columns:
            assert col in result.columns, f"Missing column: {col}"

    def test_calculate_middle_band(self):
        """Test middle band (SMA) calculation."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Middle band should be 20-period SMA
        # For period 20 (index 19), verify middle band calculation
        expected_middle = df['close'].iloc[:20].mean()
        actual_middle = result['middle_band'].iloc[19]

        assert np.isclose(actual_middle, expected_middle, rtol=1e-5), \
            f"Middle band mismatch: expected {expected_middle}, got {actual_middle}"

    def test_calculate_upper_band(self):
        """Test upper band calculation."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Upper band = middle + 2 * stddev
        window = df['close'].iloc[:20]
        expected_upper = window.mean() + 2 * window.std(ddof=0)
        actual_upper = result['upper_band'].iloc[19]

        assert np.isclose(actual_upper, expected_upper, rtol=1e-5), \
            f"Upper band mismatch: expected {expected_upper}, got {actual_upper}"

    def test_calculate_lower_band(self):
        """Test lower band calculation."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Lower band = middle - 2 * stddev
        window = df['close'].iloc[:20]
        expected_lower = window.mean() - 2 * window.std(ddof=0)
        actual_lower = result['lower_band'].iloc[19]

        assert np.isclose(actual_lower, expected_lower, rtol=1e-5), \
            f"Lower band mismatch: expected {expected_lower}, got {actual_lower}"

    def test_upper_band_greater_than_middle(self):
        """Test that upper band is always >= middle band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Skip NaN rows
        valid_mask = result['upper_band'].notna() & result['middle_band'].notna()
        assert (result.loc[valid_mask, 'upper_band'] >= result.loc[valid_mask, 'middle_band']).all()

    def test_middle_band_greater_than_lower(self):
        """Test that middle band is always >= lower band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Skip NaN rows
        valid_mask = result['middle_band'].notna() & result['lower_band'].notna()
        assert (result.loc[valid_mask, 'middle_band'] >= result.loc[valid_mask, 'lower_band']).all()

    def test_calculate_with_custom_n(self):
        """Test calculation with custom N parameter."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=10, p=2)

        # Verify calculation uses 10-period window
        window = df['close'].iloc[:10]
        expected_middle = window.mean()
        actual_middle = result['middle_band'].iloc[9]

        assert np.isclose(actual_middle, expected_middle, rtol=1e-5)

    def test_calculate_with_custom_p(self):
        """Test calculation with custom P parameter."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=3)

        # Upper band = middle + 3 * stddev (wider bands)
        window = df['close'].iloc[:20]
        expected_upper = window.mean() + 3 * window.std(ddof=0)
        actual_upper = result['upper_band'].iloc[19]

        assert np.isclose(actual_upper, expected_upper, rtol=1e-5)


class TestBollingerBandsBandwidth:
    """Test bandwidth calculation."""

    def test_bandwidth_calculation(self):
        """Test bandwidth = (upper - lower) / middle * 100."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Calculate expected bandwidth for period 20
        upper = result['upper_band'].iloc[19]
        lower = result['lower_band'].iloc[19]
        middle = result['middle_band'].iloc[19]
        expected_bandwidth = (upper - lower) / middle * 100
        actual_bandwidth = result['bandwidth'].iloc[19]

        assert np.isclose(actual_bandwidth, expected_bandwidth, rtol=1e-5)

    def test_bandwidth_positive(self):
        """Test that bandwidth is always >= 0."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Skip NaN values
        valid_bandwidth = result['bandwidth'].dropna()
        assert (valid_bandwidth >= 0).all()

    def test_bandwidth_zero_for_constant_price(self):
        """Test that bandwidth is 0 for constant prices."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_constant_price_data(30)

        result = analyzer.calculate(df, n=20, p=2)

        # For constant prices, bandwidth should be 0
        actual_bandwidth = result['bandwidth'].iloc[19]
        assert np.isclose(actual_bandwidth, 0.0, atol=1e-10)

    def test_bandwidth_increases_with_volatility(self):
        """Test that bandwidth increases with price volatility."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        stable_df = get_simple_test_data()
        volatile_df = get_volatile_data()

        stable_result = analyzer.calculate(stable_df, n=20, p=2)
        volatile_result = analyzer.calculate(volatile_df, n=20, p=2)

        # Volatile data should have higher bandwidth
        stable_bandwidth = stable_result['bandwidth'].iloc[25]
        volatile_bandwidth = volatile_result['bandwidth'].iloc[25]

        assert volatile_bandwidth > stable_bandwidth


class TestBollingerBandsPercentB:
    """Test %B indicator calculation."""

    def test_percent_b_calculation(self):
        """Test %B = (close - lower) / (upper - lower)."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Calculate expected %B for period 20
        close = df['close'].iloc[19]
        upper = result['upper_band'].iloc[19]
        lower = result['lower_band'].iloc[19]
        expected_percent_b = (close - lower) / (upper - lower)
        actual_percent_b = result['percent_b'].iloc[19]

        assert np.isclose(actual_percent_b, expected_percent_b, rtol=1e-5)

    def test_percent_b_at_middle(self):
        """Test %B = 0.5 when price is at middle band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        # Create data where price equals middle band at period 20
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        close_prices = [100.0] * 30
        df = pd.DataFrame({
            'date': dates,
            'close': close_prices,
            'open': close_prices,
            'high': close_prices,
            'low': close_prices,
            'volume': [1000000] * 30
        })

        result = analyzer.calculate(df, n=20, p=2)

        # When price = middle, and all prices are same, %B should be 0.5
        # But with 0 stddev, this is undefined. Check it handles this case.
        # For constant prices, upper = lower = middle, so %B would be NaN or handled specially
        pass  # This test documents expected behavior

    def test_percent_b_above_one_for_breakout_upper(self):
        """Test %B > 1 when price breaks above upper band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_breakout_upper_data()

        result = analyzer.calculate(df, n=20, p=2)

        # At period 25, price should be above upper band
        percent_b = result['percent_b'].iloc[25]
        assert percent_b > 1.0, f"Expected %B > 1 for upper breakout, got {percent_b}"

    def test_percent_b_below_zero_for_breakout_lower(self):
        """Test %B < 0 when price breaks below lower band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_breakout_lower_data()

        result = analyzer.calculate(df, n=20, p=2)

        # At period 25, price should be below lower band
        percent_b = result['percent_b'].iloc[25]
        assert percent_b < 0.0, f"Expected %B < 0 for lower breakout, got {percent_b}"


class TestBollingerBandsBoundaryConditions:
    """Test boundary conditions and edge cases."""

    def test_insufficient_data(self):
        """Test handling of insufficient data (less than N periods)."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_insufficient_data()  # Only 10 periods, less than default N=20

        result = analyzer.calculate(df, n=20, p=2)

        # With only 10 data points and N=20, all values should be NaN
        # Or the analyzer should raise an error
        assert result['middle_band'].isna().all() or len(result) < 20

    def test_empty_data(self):
        """Test handling of empty data."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_empty_data()

        with pytest.raises((ValueError, KeyError)):
            analyzer.calculate(df)

    def test_missing_close_column(self):
        """Test handling of missing 'close' column."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_missing_close_data()

        with pytest.raises(ValueError, match="缺少必需列|missing.*close"):
            analyzer.calculate(df)

    def test_nan_values_in_data(self):
        """Test handling of NaN values in input data."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_nan_data()

        # Should handle NaN values gracefully
        result = analyzer.calculate(df, n=20, p=2)

        # Result should exist, NaN handling is implementation-specific
        assert isinstance(result, pd.DataFrame)

    def test_single_row_data(self):
        """Test handling of single row data."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        df = pd.DataFrame({
            'date': [datetime(2024, 1, 1)],
            'close': [100.0],
            'open': [99.5],
            'high': [101.0],
            'low': [99.0],
            'volume': [1000000]
        })

        result = analyzer.calculate(df, n=20, p=2)

        # With only 1 row and N=20, should return NaN or handle gracefully
        assert isinstance(result, pd.DataFrame)

    def test_very_large_n(self):
        """Test with N larger than data."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()  # 30 periods

        result = analyzer.calculate(df, n=100, p=2)  # N=100 > 30

        # All values should be NaN when N > data length
        assert result['middle_band'].isna().all()

    def test_negative_p_value(self):
        """Test with negative P value (should raise error or handle)."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        # Negative P doesn't make sense for standard deviation multiplier
        with pytest.raises((ValueError, AssertionError)):
            analyzer.calculate(df, n=20, p=-2)

    def test_zero_n_value(self):
        """Test with N=0 (should raise error)."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        with pytest.raises((ValueError, ZeroDivisionError)):
            analyzer.calculate(df, n=0, p=2)


class TestBollingerBandsSignals:
    """Test signal detection for Bollinger Bands."""

    def test_detect_upper_band_breakout(self):
        """Test detection of price breaking above upper band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_breakout_upper_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Check that %B > 1 indicates upper breakout
        breakouts = result[result['percent_b'] > 1.0]
        assert len(breakouts) > 0, "Should detect upper band breakouts"

    def test_detect_lower_band_breakout(self):
        """Test detection of price breaking below lower band."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_breakout_lower_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Check that %B < 0 indicates lower breakout
        breakouts = result[result['percent_b'] < 0.0]
        assert len(breakouts) > 0, "Should detect lower band breakouts"

    def test_price_within_bands(self):
        """Test that normal price stays within bands."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # For stable data, most %B values should be between 0 and 1
        valid_percent_b = result['percent_b'].dropna()
        in_band_count = ((valid_percent_b >= 0) & (valid_percent_b <= 1)).sum()

        # Most values should be within bands
        assert in_band_count > len(valid_percent_b) * 0.5


class TestBollingerBandsDataTypes:
    """Test data type handling."""

    def test_output_series_types(self):
        """Test that output columns have correct data types."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # All output columns should be numeric
        for col in ['upper_band', 'middle_band', 'lower_band', 'bandwidth', 'percent_b']:
            assert pd.api.types.is_numeric_dtype(result[col]), f"{col} should be numeric"

    def test_index_preserved(self):
        """Test that input DataFrame index is preserved."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()
        df = df.set_index('date')

        result = analyzer.calculate(df, n=20, p=2)

        # Index should be preserved
        assert result.index.equals(df.index)

    def test_result_length_matches_input(self):
        """Test that result has same length as input."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        assert len(result) == len(df)


class TestBollingerBandsPrecision:
    """Test numerical precision of calculations."""

    def test_standard_deviation_precision(self):
        """Test standard deviation calculation precision."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        # Use known values for precise verification
        dates = pd.date_range(start='2024-01-01', periods=20, freq='D')
        close_prices = [100.0, 101.0, 102.0, 103.0, 104.0,
                        105.0, 106.0, 107.0, 108.0, 109.0,
                        110.0, 111.0, 112.0, 113.0, 114.0,
                        115.0, 116.0, 117.0, 118.0, 119.0]
        df = pd.DataFrame({
            'date': dates,
            'close': close_prices,
            'open': close_prices,
            'high': close_prices,
            'low': close_prices,
            'volume': [1000000] * 20
        })

        result = analyzer.calculate(df, n=20, p=2)

        # Expected middle band (mean of 100-119)
        expected_middle = 109.5
        actual_middle = result['middle_band'].iloc[19]

        assert np.isclose(actual_middle, expected_middle, rtol=1e-10), \
            f"Middle band precision error: expected {expected_middle}, got {actual_middle}"

    def test_band_calculation_consistency(self):
        """Test that bands are mathematically consistent."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=20, p=2)

        # Upper - Lower should equal 2P * StdDev
        # And Middle should be equidistant from Upper and Lower
        valid_mask = result['upper_band'].notna()

        for idx in result[valid_mask].index:
            upper = result.loc[idx, 'upper_band']
            lower = result.loc[idx, 'lower_band']
            middle = result.loc[idx, 'middle_band']

            # Upper - Middle should equal Middle - Lower
            assert np.isclose(upper - middle, middle - lower, rtol=1e-10), \
                f"Bands not symmetric at index {idx}"


class TestBollingerBandsIntegration:
    """Integration tests for BollingerBandsAnalyzer."""

    def test_multiple_calculations_same_result(self):
        """Test that multiple calculations produce same result."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result1 = analyzer.calculate(df, n=20, p=2)
        result2 = analyzer.calculate(df, n=20, p=2)

        pd.testing.assert_frame_equal(result1, result2)

    def test_analyzer_stateless(self):
        """Test that analyzer is stateless between calls."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        df1 = get_simple_test_data()
        df2 = get_volatile_data()

        result1 = analyzer.calculate(df1, n=20, p=2)
        result2 = analyzer.calculate(df2, n=20, p=2)

        # Results should be different for different inputs
        assert not np.isclose(
            result1['middle_band'].iloc[25],
            result2['middle_band'].iloc[25]
        )

    def test_get_min_periods(self):
        """Test get_min_periods returns correct value."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()

        assert analyzer.get_min_periods(n=20) == 20
        assert analyzer.get_min_periods(n=10) == 10


# Parametrized tests for different scenarios
class TestBollingerBandsParametrized:
    """Parametrized tests for various scenarios."""

    @pytest.mark.parametrize("n,p", [
        (5, 1),
        (5, 2),
        (10, 1.5),
        (10, 2),
        (20, 2),
        (20, 2.5),
        (30, 2),
    ])
    def test_various_parameters(self, n, p):
        """Test calculation with various N and P combinations."""
        from src.analyzers.bollinger_analyzer import BollingerBandsAnalyzer
        analyzer = BollingerBandsAnalyzer()
        df = get_simple_test_data()

        result = analyzer.calculate(df, n=n, p=p)

        # Verify basic properties
        assert isinstance(result, pd.DataFrame)
        assert 'upper_band' in result.columns
        assert 'middle_band' in result.columns
        assert 'lower_band' in result.columns

        # Verify band relationships
        valid_mask = result['upper_band'].notna()
        if valid_mask.any():
            assert (result.loc[valid_mask, 'upper_band'] >= result.loc[valid_mask, 'middle_band']).all()
            assert (result.loc[valid_mask, 'middle_band'] >= result.loc[valid_mask, 'lower_band']).all()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
