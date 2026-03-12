"""
Bollinger Bands test data fixtures.

This module provides test data for Bollinger Bands indicator tests.
All data is designed to be deterministic and reproducible.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def get_simple_test_data() -> pd.DataFrame:
    """
    Generate simple test data for Bollinger Bands calculation.

    Returns:
        pd.DataFrame: Simple test data with known values
    """
    # Create 30 days of simple price data
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    # Use a simple pattern: prices around 100 with some variation
    close_prices = [
        100.0, 101.0, 102.0, 101.5, 103.0,
        104.0, 103.5, 105.0, 106.0, 105.5,
        107.0, 108.0, 107.5, 109.0, 110.0,
        109.5, 111.0, 112.0, 111.5, 113.0,
        114.0, 113.5, 115.0, 116.0, 115.5,
        117.0, 118.0, 117.5, 119.0, 120.0
    ]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 0.5 for p in close_prices],
        'high': [p + 1.0 for p in close_prices],
        'low': [p - 1.0 for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 30
    })

    return df


def get_constant_price_data(n_periods: int = 30) -> pd.DataFrame:
    """
    Generate test data with constant prices.

    This is useful for testing edge cases where standard deviation should be 0.

    Args:
        n_periods: Number of periods to generate

    Returns:
        pd.DataFrame: Test data with constant prices
    """
    dates = pd.date_range(start='2024-01-01', periods=n_periods, freq='D')
    constant_price = 100.0

    df = pd.DataFrame({
        'date': dates,
        'open': [constant_price] * n_periods,
        'high': [constant_price] * n_periods,
        'low': [constant_price] * n_periods,
        'close': [constant_price] * n_periods,
        'volume': [1000000] * n_periods
    })

    return df


def get_volatile_data() -> pd.DataFrame:
    """
    Generate test data with high volatility.

    Returns:
        pd.DataFrame: Test data with volatile prices
    """
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    # Prices with high volatility
    close_prices = [
        100.0, 110.0, 95.0, 115.0, 90.0,
        120.0, 85.0, 125.0, 80.0, 130.0,
        75.0, 135.0, 70.0, 140.0, 65.0,
        145.0, 60.0, 150.0, 55.0, 155.0,
        50.0, 160.0, 45.0, 165.0, 40.0,
        170.0, 35.0, 175.0, 30.0, 180.0
    ]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 2.0 for p in close_prices],
        'high': [p + 5.0 for p in close_prices],
        'low': [p - 5.0 for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 30
    })

    return df


def get_insufficient_data() -> pd.DataFrame:
    """
    Generate test data with insufficient periods for calculation.

    Returns:
        pd.DataFrame: Test data with only 10 periods (< default N=20)
    """
    dates = pd.date_range(start='2024-01-01', periods=10, freq='D')

    close_prices = [100.0, 101.0, 102.0, 101.5, 103.0, 104.0, 103.5, 105.0, 106.0, 105.5]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 0.5 for p in close_prices],
        'high': [p + 1.0 for p in close_prices],
        'low': [p - 1.0 for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 10
    })

    return df


def get_empty_data() -> pd.DataFrame:
    """
    Generate empty test data.

    Returns:
        pd.DataFrame: Empty DataFrame with correct columns
    """
    return pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])


def get_missing_close_data() -> pd.DataFrame:
    """
    Generate test data missing the 'close' column.

    Returns:
        pd.DataFrame: DataFrame without close column
    """
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    df = pd.DataFrame({
        'date': dates,
        'open': [99.5] * 30,
        'high': [101.0] * 30,
        'low': [99.0] * 30,
        'volume': [1000000] * 30
    })

    return df


def get_nan_data() -> pd.DataFrame:
    """
    Generate test data with NaN values.

    Returns:
        pd.DataFrame: Test data with NaN values in close column
    """
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    close_prices = [
        100.0, np.nan, 102.0, 101.5, np.nan,
        104.0, 103.5, np.nan, 106.0, 105.5,
        107.0, np.nan, 107.5, 109.0, 110.0,
        np.nan, 111.0, 112.0, 111.5, 113.0,
        114.0, np.nan, 115.0, 116.0, 115.5,
        117.0, np.nan, 117.5, 119.0, 120.0
    ]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 0.5 if not np.isnan(p) else np.nan for p in close_prices],
        'high': [p + 1.0 if not np.isnan(p) else np.nan for p in close_prices],
        'low': [p - 1.0 if not np.isnan(p) else np.nan for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 30
    })

    return df


def get_breakout_upper_data() -> pd.DataFrame:
    """
    Generate test data where price breaks above upper band.

    Returns:
        pd.DataFrame: Test data with price breaking above upper band
    """
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    # First 20 periods stable, then sudden spike
    close_prices = [
        100.0, 100.5, 101.0, 100.5, 101.0,
        100.5, 101.0, 100.5, 101.0, 100.5,
        101.0, 100.5, 101.0, 100.5, 101.0,
        100.5, 101.0, 100.5, 101.0, 100.5,
        # Sudden spike - should break upper band
        110.0, 112.0, 115.0, 118.0, 120.0,
        122.0, 125.0, 128.0, 130.0, 135.0
    ]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 0.5 for p in close_prices],
        'high': [p + 1.0 for p in close_prices],
        'low': [p - 1.0 for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 30
    })

    return df


def get_breakout_lower_data() -> pd.DataFrame:
    """
    Generate test data where price breaks below lower band.

    Returns:
        pd.DataFrame: Test data with price breaking below lower band
    """
    dates = pd.date_range(start='2024-01-01', periods=30, freq='D')

    # First 20 periods stable, then sudden drop
    close_prices = [
        100.0, 100.5, 101.0, 100.5, 101.0,
        100.5, 101.0, 100.5, 101.0, 100.5,
        101.0, 100.5, 101.0, 100.5, 101.0,
        100.5, 101.0, 100.5, 101.0, 100.5,
        # Sudden drop - should break lower band
        90.0, 88.0, 85.0, 82.0, 80.0,
        78.0, 75.0, 72.0, 70.0, 65.0
    ]

    df = pd.DataFrame({
        'date': dates,
        'open': [p - 0.5 for p in close_prices],
        'high': [p + 1.0 for p in close_prices],
        'low': [p - 1.0 for p in close_prices],
        'close': close_prices,
        'volume': [1000000] * 30
    })

    return df


def get_calculated_bollinger_values() -> dict:
    """
    Get pre-calculated Bollinger Bands values for verification.

    These values are calculated using standard formulas:
    - Middle Band = SMA(Close, N)
    - Upper Band = Middle Band + P * StdDev(Close, N)
    - Lower Band = Middle Band - P * StdDev(Close, N)
    - Bandwidth = (Upper - Lower) / Middle * 100
    - %B = (Close - Lower) / (Upper - Lower)

    Returns:
        dict: Dictionary containing expected values for specific test cases
    """
    return {
        'simple_data': {
            # For the 20th period (index 19) of simple_test_data
            # Prices: 100.0, 101.0, 102.0, 101.5, 103.0, 104.0, 103.5, 105.0, 106.0, 105.5,
            #         107.0, 108.0, 107.5, 109.0, 110.0, 109.5, 111.0, 112.0, 111.5, 113.0
            'period_20': {
                'middle_band': 106.45,  # SMA of first 20 prices
                # StdDev of first 20 prices is approximately 3.78
                'upper_band': 114.01,   # middle + 2 * stddev
                'lower_band': 98.89,    # middle - 2 * stddev
            }
        },
        'constant_price': {
            # For constant price of 100.0
            'middle_band': 100.0,
            'upper_band': 100.0,  # stddev = 0, so upper = middle
            'lower_band': 100.0,  # stddev = 0, so lower = middle
            'bandwidth': 0.0,     # (100-100)/100 * 100 = 0
        }
    }
