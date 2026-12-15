"""Completion data and analysis; no tertiary completion series is supplied."""
from enrollment import read_data, prepare_analysis, chart_titles, default_countries

INDICATOR = 'Completion'
LEVELS = ['Primary', 'Lower secondary', 'Upper secondary']


def load_data():
    return read_data('completion_only_cleaned.csv', INDICATOR, LEVELS)


def analyze(level, start, end, countries, mode='Increasing', sample='common'):
    return prepare_analysis(load_data(), INDICATOR, LEVELS, level, start, end, countries, mode, sample)
