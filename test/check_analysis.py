"""Check dashboard calculations, figures, filters and linked-chart callbacks.

Run from the project directory: python test/check_analysis.py
Use real Dash when installed; otherwise provide a lightweight calculation stub.
"""

import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_START = 2000
DEFAULT_END = 2020
EXPECTED_COUNTRIES = ['NPL', 'GBR', 'GHA']
RANKING_MODES = ('Increasing', 'Declining')
SAMPLE_MODES = ('common', 'all')

sys.path.insert(0, str(ROOT / 'src'))


def install_dash_stub():
    """Allow calculation tests to run without a Dash installation."""
    dash = ModuleType('dash')

    class Component:
        def __init__(self, *children, **kwargs):
            self.children = children
            self.__dict__.update(kwargs)

    class Components:
        def __getattr__(self, name):
            return Component

    class Dash:
        def __init__(self, *args, **kwargs):
            pass

        def callback(self, *args, **kwargs):
            return lambda function: function

    dash.Dash = Dash
    dash.Input = dash.Output = dash.State = Component
    dash.dcc = dash.html = Components()
    dash.ctx = SimpleNamespace(triggered_id=None)
    sys.modules['dash'] = dash

    werkzeug = ModuleType('werkzeug')
    serving = ModuleType('werkzeug.serving')
    serving.make_server = lambda *args, **kwargs: None
    sys.modules['werkzeug'] = werkzeug
    sys.modules['werkzeug.serving'] = serving


try:
    import dash
except ImportError:
    install_dash_stub()

import dashboard as d


def set_trigger(component_id):
    """Simulate the triggering component for a direct callback test."""
    d.ctx = SimpleNamespace(triggered_id=component_id)


def check_four_figures(result, context):
    """Check callback output count and serialization of all four charts."""
    assert len(result) == 20, f'{context}: expected 20 callback outputs'
    for index, figure in enumerate(result[:4], start=1):
        assert figure.to_json(), f'{context}: chart {index} is not serializable'


def test_dashboard_figures():
    """Exercise both indicators, all levels, ranking modes and samples."""
    count = 0
    for indicator, levels in d.LEVELS.items():
        for level in levels:
            data = d.selected_data(indicator, level)
            ends = d.enrollment.valid_end_years(data, DEFAULT_START)
            end = d.choose_year(ends, DEFAULT_END, DEFAULT_END, last=True)

            for mode in RANKING_MODES:
                for sample in SAMPLE_MODES:
                    result = d.update_dashboard(
                        indicator, level, DEFAULT_START, end,
                        ['AUT', 'IND', 'NPL'], mode, sample, ['both'],
                    )
                    check_four_figures(
                        result, f'{indicator}/{level}/{mode}/{sample}',
                    )
                    count += 1

    # Known country counts for the two reference comparisons.
    for indicator, end, expected_count in (
        ('Enrollment', 2020, 116),
        ('Completion', 2024, 9),
    ):
        rows, _ = d.enrollment.comparison_rows(
            d.DATA[indicator], 'Primary', end, d.LEVELS[indicator],
            'common', start=DEFAULT_START,
        )
        assert len(rows) == expected_count, (
            f'{indicator}: expected {expected_count} countries, got {len(rows)}'
        )
        print(indicator, len(rows), round(rows.Change.mean(), 2),
              round(rows.Change.median(), 2))

    print(f'{count} dashboard figure cases passed')


def test_reference_titles_and_findings():
    """Check titles and findings for the reference comparisons."""
    for indicator, year in (('Enrollment', 2020), ('Completion', 2024)):
        result = d.update_dashboard(
            indicator, 'Primary', DEFAULT_START, year,
            ['AUT'], 'Increasing', 'common', [],
        )
        assert result[11] == f'Top 10 Countries by {indicator} Rate Increase'
        assert result[12] == f'{indicator} Rate Trends Across Countries Over Time'
        assert indicator.lower() in result[5], f'{indicator}: incorrect finding'
        print(result[5])


def test_donut_counts():
    """Compare donut categories with independently counted rate changes."""
    for indicator, levels in d.LEVELS.items():
        for level in levels:
            data = d.selected_data(indicator, level)
            for year in d.enrollment.valid_end_years(data, DEFAULT_START):
                rows, _ = d.enrollment.comparison_rows(
                    d.DATA[indicator], level, year, levels,
                    'common', start=DEFAULT_START,
                )
                figure = d.enrollment.change_distribution(rows)
                expected = {
                    'Increased': int((rows.Change > 0).sum()),
                    'Decreased': int((rows.Change < 0).sum()),
                    'Unchanged': int((rows.Change == 0).sum()),
                }
                # Zero-count categories are intentionally not displayed.
                expected = {label: n for label, n in expected.items() if n}
                trace = figure.data[0]
                actual = dict(zip(trace.labels, trace.values))
                context = f'{indicator}/{level}/{DEFAULT_START}-{year}'
                assert sum(trace.values) == len(rows), f'{context}: wrong total'
                assert actual == expected, (
                    f'{context}: expected {expected}, got {actual}'
                )

    print('Donut counts passed for every available year and level')


def test_chart_labels():
    """Verify distribution and progress titles and selected-year subtitles."""
    for indicator in d.LEVELS:
        result = d.update_dashboard(
            indicator, 'Primary', DEFAULT_START, DEFAULT_END,
            ['AUT'], 'Increasing', 'common', [],
        )
        assert result[13] == f'Distribution of Countries by {indicator} Rate Change'
        assert '2000–2020' in result[16] and '2000–2020' in result[17]
        assert result[14] == f'Average {indicator} Rate Change by Education Level'

    print('Updated chart labels and subtitles passed')


def test_click_details():
    """Verify explanatory details after donut and ranking clicks."""
    set_trigger('distribution')
    pie, rank = d.show_clicked_details(
        {'points': [{'label': 'Increased'}]}, None,
        'Enrollment', 'Primary', DEFAULT_START, DEFAULT_END, 'Increasing', 0,
    )
    assert '49 of 116' in pie and not rank, 'Incorrect donut click detail'

    set_trigger('ranking')
    pie, rank = d.show_clicked_details(
        None, {'points': [{'customdata': [0, 0, 'SLE']}]},
        'Enrollment', 'Primary', DEFAULT_START, DEFAULT_END, 'Increasing', 0,
    )
    assert 'Sierra Leone' in rank and '2000' in rank and '2020' in rank and not pie

    print('Click detail tests passed')


def test_historical_ranges():
    """Validate year choices and rate differences using independent data pairs."""
    range_cases = 0
    for indicator, levels in d.LEVELS.items():
        for level in levels:
            data = d.selected_data(indicator, level)
            context = f'{indicator}/{level}'
            starts = d.enrollment.valid_start_years(data)
            last_year = data.groupby('Code').Year.transform('max')
            expected_starts = sorted(set(data.loc[data.Year < last_year, 'Year']))
            assert starts == expected_starts, f'{context}: wrong start years'

            for start in starts:
                ends = d.enrollment.valid_end_years(data, start)
                codes = set(data.loc[data.Year == start, 'Code'])
                matching = data.Code.isin(codes) & (data.Year > start)
                expected_ends = sorted(set(data.loc[matching, 'Year']))
                assert ends and ends == expected_ends, (
                    f'{context}/{start}: wrong end years'
                )

            # Test early, middle and late start years with boundary end years.
            sample_starts = sorted({starts[0], starts[len(starts) // 2], starts[-1]})
            for start in sample_starts:
                ends = d.enrollment.valid_end_years(data, start)
                for end in sorted({ends[0], ends[-1]}):
                    period = f'{context}/{start}-{end}'
                    rows, _ = d.enrollment.comparison_rows(
                        d.DATA[indicator], level, end, levels, 'all', start=start,
                    )
                    first = data[data.Year == start].set_index('Code').Rate
                    last = data[data.Year == end].set_index('Code').Rate
                    expected = (last - first).dropna().sort_index()
                    actual = rows.set_index('Code').Change.sort_index()
                    assert list(expected.index) == list(actual.index), (
                        f'{period}: mismatched countries'
                    )
                    assert (expected - actual).abs().max() < 1e-7, (
                        f'{period}: incorrect rate differences'
                    )

                    result = d.update_dashboard(
                        indicator, level, start, end,
                        ['AUT', 'NPL'], 'Increasing', 'common', [],
                    )
                    check_four_figures(result, period)
                    assert f'from {start} to {end}' in result[6], period
                    assert sum(result[1].data[0].values) == len(expected), period
                    range_cases += 1

    print(f'{range_cases} additional historical range/figure cases passed')


def test_filter_state_and_reset():
    """Check dependent selectors, invalid dates, indicator change and reset."""
    set_trigger('start')
    result = d.update_filters(
        0, 'Enrollment', 'Primary', 1970, None, None, None,
        1969, ['AUT'], 'Increasing', 'common', [],
    )
    assert result[4] == 1970 and result[6] in result[5] and result[6] > result[4]

    set_trigger('indicator')
    result = d.update_filters(
        0, 'Completion', 'Tertiary', 1970, None, None, None,
        2020, ['AUT'], 'Declining', 'all', ['both'],
    )
    assert result[2] == 'Primary' and result[4] in result[3] and result[6] in result[5]

    set_trigger('reset')
    result = d.update_filters(
        1, 'Completion', 'Upper secondary', 2010, None, None, None,
        2024, [], 'Declining', 'all', ['both'],
    )
    actual = tuple(result[index] for index in (0, 2, 4, 6, 8, 9, 10, 11))
    expected = (
        'Enrollment', 'Primary', DEFAULT_START, DEFAULT_END,
        d.enrollment.DEFAULT_COUNTRIES, 'Increasing', 'common', [],
    )
    assert actual == expected, f'Reset: expected {expected}, got {actual}'

    result = d.update_dashboard(
        'Enrollment', 'Primary', DEFAULT_END, DEFAULT_START,
        [], 'Increasing', 'all', [],
    )
    assert 'No comparison' in result[5], 'Invalid dates should not be compared'

    set_trigger('distribution')
    rows, _ = d.enrollment.comparison_rows(
        d.DATA['Enrollment'], 'Primary', 2020, d.LEVELS['Enrollment'],
        'all', start=1970,
    )
    pie, _ = d.show_clicked_details(
        {'points': [{'label': 'Increased'}]}, None,
        'Enrollment', 'Primary', 1970, 2020, 'Increasing', 0,
    )
    assert '1970–2020' in pie and f'{sum(rows.Change > 0)} of {len(rows)}' in pie

    print('Dependent filters, reset, invalid dates and historical click details passed')


def test_dynamic_titles():
    """Check every indicator, level, ranking direction and comparison mode."""
    label_cases = 0
    for indicator, levels in d.LEVELS.items():
        for level in levels:
            data = d.selected_data(indicator, level)
            start = d.choose_year(
                d.enrollment.valid_start_years(data), DEFAULT_START, DEFAULT_START,
            )
            end = d.choose_year(
                d.enrollment.valid_end_years(data, start),
                DEFAULT_END, DEFAULT_END, last=True,
            )
            for mode, direction in (('Increasing', 'Increase'), ('Declining', 'Decline')):
                for compare in ([], ['both']):
                    result = d.update_dashboard(
                        indicator, level, start, end,
                        ['AUT'], mode, 'common', compare,
                    )
                    measure = indicator
                    if compare and level in d.LEVELS['Completion']:
                        measure = 'Enrollment and Completion'
                    expected = (
                        f'Top 10 Countries by {indicator} Rate {direction}',
                        f'{measure} Rate Trends Across Countries Over Time',
                        f'Distribution of Countries by {indicator} Rate Change',
                        f'Average {indicator} Rate Change by Education Level',
                    )
                    context = f'{indicator}/{level}/{mode}/compare={compare}'
                    assert result[11:15] == expected, (
                        f'{context}: expected {expected}, got {result[11:15]}'
                    )
                    assert all(f'{start}–{end}' in sub for sub in result[15:19]), (
                        f'{context}: incorrect date subtitles'
                    )
                    label_cases += 1

    assert d.app.title == 'Global Education Progress Explorer'
    print(f'{label_cases} dynamic title cases passed')


def test_linked_charts_and_defaults():
    """Check chart-click callbacks, default countries and summary outputs."""
    for label, expected_mode in (
        ('Decreased', 'Declining'),
        ('Increased', 'Increasing'),
        ('Unchanged', 'Increasing'),
    ):
        set_trigger('distribution')
        result = d.update_filters(
            0, 'Enrollment', 'Primary', DEFAULT_START,
            None, {'points': [{'label': label}]}, None,
            DEFAULT_END, d.initial_selection, 'Increasing', 'common', [],
        )
        assert result[9] == expected_mode, f'{label}: wrong ranking mode'
        assert result[2] == 'Primary' and result[8] == d.initial_selection

    for level in d.LEVELS['Enrollment']:
        set_trigger('progress')
        result = d.update_filters(
            0, 'Enrollment', 'Primary', DEFAULT_START,
            None, None, {'points': [{'x': level}]},
            DEFAULT_END, d.initial_selection, 'Increasing', 'common', [],
        )
        assert result[2] == level and result[6] in result[5] and result[6] > result[4]

    set_trigger('ranking')
    result = d.update_filters(
        0, 'Enrollment', 'Primary', DEFAULT_START,
        {'points': [{'customdata': [0, 0, 'SLE']}]}, None, None,
        DEFAULT_END, d.initial_selection, 'Increasing', 'common', [],
    )
    assert result[8] == ['SLE'], 'Ranking click should select Sierra Leone'
    assert d.initial_selection == EXPECTED_COUNTRIES, (
        f'Expected {EXPECTED_COUNTRIES}, got {d.initial_selection}'
    )
    for code in d.initial_selection:
        years = set(d.initial_data.loc[d.initial_data.Code == code, 'Year'])
        assert {DEFAULT_START, DEFAULT_END}.issubset(years), (
            f'{code}: missing default comparison years'
        )

    result = d.update_dashboard(
        'Enrollment', 'Primary', DEFAULT_START, DEFAULT_END,
        d.initial_selection, 'Increasing', 'common', [],
    )
    assert len(result[0].data) == 3, 'Expected three country lines'
    assert 'Same 41 countries across all levels' in result[18], result[18]
    assert len(result[19]) == 2, 'Expected two nonzero donut summary categories'

    print('Linked chart events, default countries, summary and matched-sample tests passed')


def main():
    """Run all calculation and callback tests in their original order."""
    original_context = d.ctx
    try:
        test_dashboard_figures()
        test_reference_titles_and_findings()
        test_donut_counts()
        test_chart_labels()
        test_click_details()
        test_historical_ranges()
        test_filter_state_and_reset()
        test_dynamic_titles()
        test_linked_charts_and_defaults()
    finally:
        d.ctx = original_context

    print('All analysis checks passed.')


if __name__ == '__main__':
    main()
