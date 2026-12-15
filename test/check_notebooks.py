"""Verify saved notebook charts against the shared education analysis."""

import json
import sys
from pathlib import Path

import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import enrollment
import completion

START = 2000
LEVEL = 'Primary'
CHART_TYPES = ('scatter', 'pie', 'bar', 'bar')
CHART_NAMES = ('Trend', 'Distribution', 'Ranking', 'Education level')


def load_saved_figures(indicator):
    """Load four figures from an executed and saved notebook."""
    path = ROOT / 'notebook' / f'{indicator.lower()}.ipynb'
    notebook = json.loads(path.read_text(encoding='utf-8'))
    cells = [cell for cell in notebook['cells'] if cell['cell_type'] == 'code']

    for number, cell in enumerate(cells, start=1):
        assert cell['execution_count'] is not None, (
            f'{path.name}: code cell {number} has not been executed.'
        )
        for output in cell['outputs']:
            assert output['output_type'] != 'error', (
                f'{path.name}: code cell {number} contains an error: '
                f'{output.get("ename", "")}: {output.get("evalue", "")}'
            )

    figures = [
        go.Figure(output['data']['application/vnd.plotly.v1+json'])
        for cell in cells
        for output in cell['outputs']
        if 'application/vnd.plotly.v1+json' in output.get('data', {})
    ]
    assert len(figures) == 4, f'{path.name}: expected 4 figures, found {len(figures)}.'
    assert all(fig.data for fig in figures), f'{path.name}: empty figure.'
    assert tuple(fig.data[0].type for fig in figures) == CHART_TYPES, (
        f'{path.name}: unexpected chart types.'
    )
    titles = [fig.layout.title.text.split('<br>')[0] for fig in figures]
    assert titles == list(enrollment.chart_titles(indicator)), (
        f'{path.name}: chart titles differ from the shared analysis. Run All and save.'
    )
    return figures


def chart_traces(figure):
    """Compare all trace properties except notebook-specific text font styling."""
    traces = json.loads(figure.to_json())['data']
    for trace in traces:
        trace.pop('textfont', None)
    return traces


def compare_figures(saved, generated, indicator):
    """Keep strict comparison and report which chart property differs."""
    assert len(saved) == len(generated) == 4, f'{indicator}: expected four figures.'
    for name, old, new in zip(CHART_NAMES, saved, generated):
        old_traces = chart_traces(old)
        new_traces = chart_traces(new)
        assert len(old_traces) == len(new_traces), (
            f'{indicator} / {name}: trace count differs. '
            f'Saved: {len(old_traces)}; current: {len(new_traces)}.'
        )
        for number, (a, b) in enumerate(zip(old_traces, new_traces), start=1):
            if a != b:
                differences = []
                for key in sorted(set(a) | set(b)):
                    old_value = a.get(key, '<missing>')
                    new_value = b.get(key, '<missing>')
                    if old_value != new_value or (key in a) != (key in b):
                        differences.append(
                            f'  {key}:\n'
                            f'    Saved:   {str(old_value)[:250]}\n'
                            f'    Current: {str(new_value)[:250]}'
                        )
                raise AssertionError(
                    f'{indicator} / {name}, trace {number}: saved chart differs.\n'
                    + '\n'.join(differences)
                    + f'\nRestart the kernel, Run All and save {indicator.lower()}.ipynb.'
                )


def donut_counts(figure):
    """Return the number of countries in each donut category."""
    trace = figure.data[0]
    return dict(zip(trace.labels, trace.values))


def verify_ranking_and_samples(module, end, countries, expected_n):
    """Check both ranking directions and both country-sample options."""
    for direction in ('Increasing', 'Declining'):
        for sample in ('common', 'all'):
            _, level_rows, figures = module.analyze(
                LEVEL, START, end, countries, direction, sample
            )
            context = f'{module.INDICATOR} / {direction} / {sample}'
            assert sum(figures[1].data[0].values) == expected_n, (
                f'{context}: donut total differs from comparable country count.'
            )
            for trace in figures[2].data:
                assert len(trace.x) <= 10, f'{context}: more than ten ranked countries.'
                if direction == 'Increasing':
                    assert all(x > 0 for x in trace.x), f'{context}: invalid increase.'
                else:
                    assert all(x < 0 for x in trace.x), f'{context}: invalid decline.'
            if sample == 'common' and not level_rows.empty:
                counts = level_rows.groupby('Code').Level.nunique()
                assert counts.eq(len(module.LEVELS)).all(), (
                    f'{context}: countries do not match across education levels.'
                )


def check_notebook(module, end, expected_n):
    """Verify one notebook against the current shared analysis functions."""
    indicator = module.INDICATOR
    saved = load_saved_figures(indicator)
    data = module.load_data()
    selected = data[data.Level == LEVEL]
    countries = enrollment.default_countries(selected, START, end)

    rows, _, figures = module.analyze(LEVEL, START, end, countries)
    assert len(rows) == expected_n, (
        f'{indicator}: expected {expected_n} countries, found {len(rows)}.'
    )
    assert saved[1].data[0].hole > 0, f'{indicator}: expected a donut chart.'
    assert donut_counts(saved[1]) == donut_counts(figures[1]), (
        f'{indicator}: saved donut counts differ from the current analysis.'
    )
    assert sum(saved[1].data[0].values) == expected_n, (
        f'{indicator}: saved donut total is incorrect.'
    )

    print(f'{indicator}: selected country codes: {countries}', flush=True)
    compare_figures(saved, figures, indicator)
    verify_ranking_and_samples(module, end, countries, expected_n)
    print(f'{indicator}: four saved figures, shared traces, '
          'both ranking directions and both samples passed.', flush=True)


def main():
    check_notebook(enrollment, end=2020, expected_n=116)
    check_notebook(completion, end=2024, expected_n=9)
    print('Notebook consistency checks passed.')


if __name__ == '__main__':
    main()
