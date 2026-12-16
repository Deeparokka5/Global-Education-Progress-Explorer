"""Global Education Progress Explorer - interactive Python Dash dashboard."""
# ------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------
from pathlib import Path
from threading import Timer
import argparse
import sys
import webbrowser

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dcc, html, ctx
from werkzeug.serving import make_server

import enrollment
import completion

# Application setup and shared datasets

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
enrollment.ROOT = ROOT
DATA = {
    'Enrollment': enrollment.load_data(),
    'Completion': completion.load_data(),
}
LEVELS = {
    'Enrollment': enrollment.LEVELS,
    'Completion': completion.LEVELS,
}

app = Dash(__name__, assets_folder=str(ROOT / 'assets'))
APP_TITLE = enrollment.APP_TITLE
APP_SUBTITLE = enrollment.APP_SUBTITLE
INITIAL_TITLES = enrollment.chart_titles('Enrollment')
app.title = APP_TITLE

# Data and component helpers

def selected_data(indicator, level):
    data = DATA[indicator]
    return data[data['Level'] == level]


def country_options(data):
    names = data[['Code', 'Entity']].drop_duplicates('Code').sort_values('Entity')
    return [{'label': row.Entity, 'value': row.Code} for row in names.itertuples()]


def choose_year(years, current, default, last=False):
    if current in years:
        return current
    if default in years:
        return default
    if years:
        return years[-1] if last else years[0]
    return None


def dropdown(id, options, value, **kwargs):
    return dcc.Dropdown(id=id, options=options, value=value, clearable=False, **kwargs)


def control(label, component):
    return html.Div([html.Label(label, htmlFor=component.id), component], className='control')


def graph(id, title, extra=None):
    plot = dcc.Graph(
        id=id,
        config={
            'displaylogo': False,
            'responsive': True,
            'scrollZoom': True,
            'displayModeBar': 'hover',
            'modeBarButtonsToRemove': ['select2d', 'lasso2d'],
        },
        responsive=True,
        className='plot',
    )
    return html.Section(
        [
            html.Div([html.H3(title, id=id + '-title'), extra], className='panel-heading'),
            html.Div(id=id + '-subtitle', className='chart-subtitle'),
            (
                html.Div(
                    [
                        plot,
                        html.Div(id='distribution-summary', className='distribution-summary'),
                    ],
                    className='distribution-body',
                )
                if id == 'distribution'
                else plot
            ),
            html.Div(id=id + '-note', className='chart-note'),
            *(
                [html.Div(id=id + '-click-detail', className='click-detail', role='status')]
                if id in ('distribution', 'ranking')
                else []
            ),
        ],
        className='panel',
    )


# Initial filters and dashboard layout.
initial_data = selected_data('Enrollment', 'Primary')
start_years = enrollment.valid_start_years(initial_data)
initial_start = choose_year(start_years, 2000, 2000)
end_years = enrollment.valid_end_years(initial_data, initial_start)
initial_end = choose_year(end_years, 2020, 2020, last=True)
initial_countries = country_options(
    initial_data[initial_data.Year.between(initial_start, initial_end)],
)
initial_selection = enrollment.default_countries(initial_data, initial_start, initial_end)

app.layout = html.Main(
    [
        html.Header(
            [
                html.Div([html.H1(APP_TITLE), html.P(APP_SUBTITLE)]),
                html.Div(
                    [
                        html.Button('Reset filters', id='reset', n_clicks=0),
                        html.Button('Fullscreen', id='fullscreen', n_clicks=0),
                    ],
                    className='header-actions',
                ),
            ],
        ),
        html.Div(id='period', style={'display': 'none'}),
        html.Div(
            [
                control('Education Measure', dropdown('indicator', list(DATA), 'Enrollment')),
                control('Education Level', dropdown('level', LEVELS['Enrollment'], 'Primary')),
                     
        html.Div(
            [
                html.Label('Time Period', htmlFor='start'),
                html.Div(
                    [
                        dropdown('start', start_years, initial_start),
                        html.Span('to'),
                        dropdown('end', end_years, initial_end),
                    ],
                    className='year-range',
                ),
            ],
            className='control',
        ),

                control(
                    'Countries in Trend Chart',
                    dropdown('countries', initial_countries, initial_selection, multi=True),
                ),
            ],
            className='filters',
        ),
        html.Div(id='kpis', className='kpis'),
        html.Div(
            [html.Strong('Key Finding'), html.Div(id='insights', role='status')],
            className='insight',
        ),
        html.Div(
            [
                graph(
                    'trend',
                    INITIAL_TITLES[0],
                    dcc.Checklist(
                        id='compare',
                        options=[{'label':'Compare Enrollment and Completion', 'value': 'both'}],
                        value=[],
                    ),
                ),
                graph('distribution', INITIAL_TITLES[1]),
                graph(
                    'ranking',
                    INITIAL_TITLES[2],
                    dropdown(
                        'mode',
                        [
                            {'label': 'Largest increases', 'value': 'Increasing'},
                            {'label': 'Largest decreases', 'value': 'Declining'},
                        ],
                        'Increasing',
                    ),
                ),
                graph(
                    'progress',
                    INITIAL_TITLES[3],
                    dropdown(
                        'sample',
                        [
                            {'label': 'Same countries at every level', 'value': 'common'},
                            {'label': 'Available countries per level', 'value': 'all'},
                        ],
                        'common',
                    ),
                ),
            ],
            className='charts',
        ),
        html.Footer(
            [
                html.Span(
                    [
                        html.A(
                            'Data source: Our World in Data',
                            href=(
                                'https://ourworldindata.org/grapher/'
                                'primary-secondary-enrollment-completion-rates'
                            ),
                            target='_blank',
                            rel='noopener noreferrer',
                        ),
                        (
                            ' · pp = percentage points · '
                        ),
                    ],
                ),
                html.Details(
                    [
                        html.Summary('About the data'),
                        html.Div(
                            [
                                html.P(
                                    (
                                        'Data: two supplied cleaned CSV files, attributed'
                                        ' to Our World in Data (Primary, secondary and '
                                        'tertiary education enrollment and completion '
                                        'rates). The linked chart exists; the precise '
                                        'export version and original metadata were not '
                                        'supplied. Only ISO alpha-3 country/territory '
                                        'codes are included; regional aggregates are '
                                        'excluded. Available years vary by indicator and '
                                        'level.'
                                    ),
                                ),
                                html.P(
                                    (
                                        'Change = end-year rate minus start-year rate, in'
                                        ' percentage points. Only countries with '
                                        'observations in both years are compared. Means '
                                        'are unweighted country averages, not '
                                        'population-weighted global rates.'
                                    ),
                                ),
                                html.P(
                                    (
                                        'Common sample uses countries observed in both '
                                        'years across every available education level. '
                                        'Available countries per level uses each level’s '
                                        'own paired sample. The country filter affects '
                                        'only the line chart. Click an increase/decrease '
                                        'donut segment to change the ranking, a ranking '
                                        'bar to focus the trend, or a level bar to switch'
                                        ' levels. The donut chart shows the share of '
                                        'countries whose rates increased, decreased or '
                                        'stayed unchanged between the two years. Coverage'
                                        ' is relative to countries with any valid '
                                        'observation for the selected indicator and '
                                        'level, not all countries worldwide.'
                                    ),
                                ),
                                html.P(
                                    [
                                        html.A(
                                            (
                                                'UNESCO Institute for Statistics — '
                                                'indicator definitions'
                                            ),
                                            href='https://databrowser.uis.unesco.org/resources/glossary',
                                            target='_blank',
                                            rel='noopener noreferrer',
                                        ),
                                        (
                                            ' (general definitions; not the original CSV '
                                            'metadata).'
                                        ),
                                    ],
                                ),
                                html.P([
    html.Strong('Gross Enrollment Ratio (GER): '),
    'The total number of students enrolled at an education '
    'level, regardless of age, divided by the official '
    'school-age population and multiplied by 100. '
    'Values may exceed 100% due to early enrollment, '
    'late enrollment or grade repetition.'
]),

html.P([
    html.Strong('Completion Rate: '),
    'The percentage of the relevant population that has '
    'completed a particular education level. The exact '
    'completion-age cohort in this dataset is unconfirmed.'
]),

html.P([
    html.Strong('Percentage Points (pp): '),
    'The difference between two percentage rates. '
    'Changes are calculated by subtracting the starting-year '
    'rate from the ending-year rate.'
]),

html.P([
    html.Strong('Data Limitations: '),
    'Missing observations are not replaced with zeros or '
    'estimated. Results depend on available country data. '
    'Changes in enrollment and completion rates do not '
    'directly measure education quality or student dropout. '
    'Unusually high enrollment ratios should be interpreted '
    'with caution.'
]),
                            ],
                            className='method-box',
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# Filter and chart-selection callback

@app.callback(
    Output('indicator', 'value'),
    Output('level', 'options'),
    Output('level', 'value'),
    Output('start', 'options'),
    Output('start', 'value'),
    Output('end', 'options'),
    Output('end', 'value'),
    Output('countries', 'options'),
    Output('countries', 'value'),
    Output('mode', 'value'),
    Output('sample', 'value'),
    Output('compare', 'value'),
    Output('compare', 'options'),
    Input('reset', 'n_clicks'),
    Input('indicator', 'value'),
    Input('level', 'value'),
    Input('start', 'value'),
    Input('ranking', 'clickData'),
    Input('distribution', 'clickData'),
    Input('progress', 'clickData'),
    Input('end', 'value'),
    State('countries', 'value'),
    State('mode', 'value'),
    State('sample', 'value'),
    State('compare', 'value'),
)
def update_filters(
    reset,
    indicator,
    level,
    start,
    rank_click,
    pie_click,
    progress_click,
    end,
    countries,
    mode,
    sample,
    compare,
):
    # Keep dependent selections valid; reset restores the original view.
    trigger = ctx.triggered_id
    if trigger == 'reset':
        indicator, level, start, end = ('Enrollment', 'Primary', 2000, 2020)
        countries, mode, sample, compare = (
            enrollment.DEFAULT_COUNTRIES.copy(),
            'Increasing',
            'common',
            [],
        )
    levels = LEVELS[indicator]
    if trigger == 'progress' and progress_click and progress_click.get('points'):
        clicked = progress_click['points'][0].get('x')
        if clicked in levels:
            level = clicked
    if trigger == 'distribution' and pie_click and pie_click.get('points'):
        label = pie_click['points'][0].get('label')
        mode = {'Increased': 'Increasing', 'Decreased': 'Declining'}.get(label, mode)
    if level not in levels:
        level = levels[0]
    data = selected_data(indicator, level)
    starts = enrollment.valid_start_years(data)
    start = choose_year(starts, start, 2000)
    ends = enrollment.valid_end_years(data, start)
    end = choose_year(ends, end, 2020, last=True)
    period_data = data[data.Year.between(start, end)]
    available = set(period_data.Code)
    previous = countries or []
    countries = [code for code in previous if code in available]
    if (previous and not countries) or trigger == 'reset':
        countries = enrollment.default_countries(data, start, end)
    if trigger == 'ranking':
        clicked = rank_click
        if clicked and clicked.get('points'):
            point = clicked['points'][0]
            code = (point.get('customdata') or [None, None, None])[2]
            if code in available:
                countries = [code]
    can_compare = level in LEVELS['Completion']
    if not can_compare:
        compare = []
    compare_options = [
        {
            'label': (
    'Compare Enrollment and Completion'
    if can_compare
    else 'Completion unavailable'
),
            'value': 'both',
            'disabled': not can_compare,
        },
    ]
    return (
        indicator,
        levels,
        level,
        starts,
        start,
        ends,
        end,
        country_options(period_data),
        countries,
        mode,
        sample,
        compare,
        compare_options,
    )


# Trend figure and summary statistics

def trend_chart(indicator, level, countries, start, end, compare):
    data = selected_data(indicator, level)
    if not countries:
        return enrollment.empty_chart('Select countries')
    if 'both' not in compare or level not in LEVELS['Completion']:
        return enrollment.indicator_trend(data, countries, start, end, indicator)

    # Compare only country-years observed in both indicators.
    left = selected_data('Enrollment', level)
    right = selected_data('Completion', level)
    paired = left.merge(
        right,
        on=['Code', 'Year', 'Level'],
        suffixes=('_enrollment', '_completion'),
    )
    paired = paired.dropna(subset=['Rate_enrollment', 'Rate_completion'])
    fig = go.Figure()
    for code in countries:
        group = paired[paired.Code == code]
        if group.empty:
            continue
        name = group.Entity_enrollment.iloc[0]
        group = group.set_index('Year').reindex(range(start, end + 1))
        for measure in ['Enrollment', 'Completion']:
            values = group['Rate_' + measure.lower()]
            if values.notna().any():
                fig.add_scatter(
                    x=group.index,
                    y=values,
                    mode='lines+markers',
                    name=f'{name} - {measure}',
                    connectgaps=True,
                    line=dict(
                        width=3 if measure == 'Enrollment' else 2.5,
                        color=enrollment.PALETTE[countries.index(code) % len(enrollment.PALETTE)],
                        dash='solid' if measure == 'Enrollment' else 'dash',
                    ),
                    marker=dict(
                        size=6,
                        symbol='circle' if measure == 'Enrollment' else 'diamond-open',
                    ),
                )
    if not fig.data:
        return enrollment.empty_chart('No matched observations')
    fig.update_layout(
    xaxis_title='Year',
    yaxis_title='Enrollment and Completion (%)'
)
    return enrollment.style(fig)


def kpi(label, value, note, change=0):
    tone = 'up' if change > 0 else 'down' if change < 0 else 'neutral'
    return html.Div(
        [html.Small(label), html.H2(value), html.Small(note)],
        className='kpi ' + tone,
    )


def findings(rows, level_rows, mode, countries, indicator, level, start, end, sample, compare):
    changes = rows.Change
    rises = rows[changes > 0]
    falls = rows[changes < 0]
    best = rises.loc[rises.Change.idxmax()] if not rises.empty else None
    worst = falls.loc[falls.Change.idxmin()] if not falls.empty else None
    mean = changes.mean() if len(rows) else 0
    eligible = selected_data(indicator, level).Code.nunique()

    # Calculate countries with increases at all education levels
    all_changes = enrollment.changes(DATA[indicator], start, end)

    matched_levels = (
        all_changes.pivot(index='Code', columns='Level', values='Change')
        .reindex(columns=LEVELS[indicator])
        .dropna()
    )

    all_levels_total = len(matched_levels)
    all_levels_up = int((matched_levels > 0).all(axis=1).sum())

    # Calculate countries with increases in both indicators
    both_total = 0
    both_up = 0

    if level in LEVELS['Completion']:
        enr = enrollment.changes(DATA['Enrollment'], start, end)
        comp = enrollment.changes(DATA['Completion'], start, end)

        enr = enr[enr.Level == level]
        comp = comp[comp.Level == level]

        both = enr[['Code', 'Change']].merge(
            comp[['Code', 'Change']],
            on='Code',
            suffixes=('_enrollment', '_completion')
        )

        both_total = len(both)
        both_up = int((
            (both.Change_enrollment > 0) &
            (both.Change_completion > 0)
        ).sum())

    
    # Main KPI cards
    cards = [
        kpi(
            'Comparable Countries',
            str(len(rows)),
            'Data available in both selected years'
        ),
    
        kpi(
            f'Average {indicator} Rate Change',
            f'{mean:+.1f} percentage points' if len(rows) else 'N/A',
            'Each country weighted equally',
            mean
        ),
    ]

    # Generate a concise dynamic finding
    measure = f'{level.lower()} {indicator.lower()}'
    n = len(rows)

    if n == 0:
        insight = (
            'Insufficient comparable data for the selected period.'
        )

    elif mean > 0 and len(falls) > n / 2:
        insight = (
            f'Although average {measure} rates increased, '
            'most comparable countries experienced a decline.'
        )

    elif mean < 0 and len(rises) > n / 2:
        insight = (
            f'Although average {measure} rates declined, '
            'most comparable countries experienced an increase.'
        )

    elif len(rises) == 0 and len(falls) == 0:
        insight = (
            f'{measure.capitalize()} rates remained unchanged '
            'across all comparable countries.'
        )

    elif len(rises) > n / 2:
        insight = (
            f'{measure.capitalize()} rates increased '
            'across the majority of comparable countries.'
        )

    elif len(falls) > n / 2:
        insight = (
            f'{measure.capitalize()} rates declined '
            'across the majority of comparable countries.'
        )

    else:
        insight = (
            f'Changes in {measure} rates varied across countries, '
            'with no majority experiencing an increase or decrease.'
        )

    if n > 0 and (n < 20 or n < eligible / 2):
        insight += f' Limited data coverage: {n} of {eligible} countries.'

    
    # Summarize the selected countries' historical trends.
    notes = []
    data = selected_data(indicator, level)
    for code in (countries or []):
        group = data[(data.Code == code) & data.Year.between(start, end)].sort_values('Year')
        if group.empty:
            continue
        first, last = (group.iloc[0], group.iloc[-1])
        if first.Year == last.Year:
            notes.append(f'{first.Entity}: one observation ({first.Year})')
        else:
            availability = (
                ''
                if first.Year == start and last.Year == end
                else f' (data {first.Year}–{last.Year})'
            )
            notes.append(f'{first.Entity}: {last.Rate - first.Rate:+.1f} pp{availability}')
    trend_note = ' · '.join(notes[:3]) or 'No observations for the selected countries and period.'
    if len(notes) > 3:
        trend_note += f' · +{len(notes) - 3} more (hover for values)'
    if 'both' in (compare or []):
        if level in LEVELS['Completion']:
            notes = []
            for code in (countries or []):
                left = selected_data('Enrollment', level)
                right = selected_data('Completion', level)
                matched = left[left.Code == code].merge(
                    right[right.Code == code],
                    on='Year',
                    suffixes=('_enrollment', '_completion'),
                )
                matched = matched[matched.Year.between(start, end)].sort_values('Year')
                if len(matched) >= 2:
                    first, last = (matched.iloc[0], matched.iloc[-1])
                    notes.append(
                        (
                            f'{last.Entity_enrollment} ({first.Year}–{last.Year}): enrollment '
                            f'{last.Rate_enrollment - first.Rate_enrollment:+.1f}'
                            ' pp; completion '
                            f'{last.Rate_completion - first.Rate_completion:+.1f} pp.'
                        ),
                    )
            trend_note = (
                ' '.join(notes[:2])
                or 'Fewer than two shared observation years; change cannot be calculated.'
            )
            if len(notes) > 2:
                trend_note += (
                    f' Showing 2 of {len(notes)}'
                    ' country summaries; hover over lines for the others.'
                )
            trend_note += ' Only years with both indicators are plotted.'
        else:
            trend_note = 'Completion unavailable at this level; enrollment shown.'
    if indicator == 'Enrollment' or 'both' in (compare or []):
        trend_note += ' · Gross ratios may exceed 100%.'

    # Summarize the country ranking and education-level comparison.
    ranked = best if mode == 'Increasing' else worst
    rank_note = (
        f'{ranked.Entity}: {ranked.Change:+.1f} pp ({ranked.Start:.1f}% → {ranked.End:.1f}%).'
        if ranked is not None
        else 'No countries in this direction.'
    )
    progress_note = (
        'No countries meet this level-comparison rule. Try different years or different '
        'countries per level.'
    )
    if not level_rows.empty:
        stats = level_rows.groupby('Level').Change.agg(['mean', 'count'])
        top = stats['mean'].idxmax()
        scope = (
            'Same countries across levels.'
            if sample == 'common'
            else 'Country groups differ; averages are not directly comparable.'
        )
        bottom = stats['mean'].idxmin()
        progress_note = (
            f"Largest average change: {top} ({stats.loc[top, 'mean']:+.1f} pp). {scope}"
            if sample == 'common'
            else scope
        )

    return (cards, insight, trend_note, rank_note, progress_note)


# Donut chart labels and summaries

def distribution_note(rows):
    if rows.empty:
        return 'No countries have data in both years.'
    changes = rows.Change
    increased = int((changes > 0).sum())
    decreased = int((changes < 0).sum())
    unchanged = int((changes == 0).sum())
    return '' if increased or decreased else 'No rates changed in the selected period.'


def distribution_summary(rows):
    total = len(rows)
    result = []
    for label, count, tone in [
        ('Increased', int((rows.Change > 0).sum()), 'up'),
        ('Decreased', int((rows.Change < 0).sum()), 'down'),
        ('Unchanged', int((rows.Change == 0).sum()), 'neutral')
    ]:
        if label == 'Unchanged' and count == 0:
            continue

        result.append(
            html.Div(
                [
                    html.Strong(f'{count / total:.1%}' if total else '—'),
                    html.Span(f'{label} · {count} countries'),
                ],
                className=f'dist-stat {tone}',
            ),
        )
    return result



# Main dashboard update callback

@app.callback(
    Output('trend', 'figure'),
    Output('distribution', 'figure'),
    Output('ranking', 'figure'),
    Output('progress', 'figure'),
    Output('kpis', 'children'),
    Output('insights', 'children'),
    Output('period', 'children'),
    Output('trend-note', 'children'),
    Output('distribution-note', 'children'),
    Output('ranking-note', 'children'),
    Output('progress-note', 'children'),
    Output('ranking-title', 'children'),
    Output('trend-title', 'children'),
    Output('distribution-title', 'children'),
    Output('progress-title', 'children'),
    Output('trend-subtitle', 'children'),
    Output('distribution-subtitle', 'children'),
    Output('ranking-subtitle', 'children'),
    Output('progress-subtitle', 'children'),
    Output('distribution-summary', 'children'),
    Input('indicator', 'value'),
    Input('level', 'value'),
    Input('start', 'value'),
    Input('end', 'value'),
    Input('countries', 'value'),
    Input('mode', 'value'),
    Input('sample', 'value'),
    Input('compare', 'value'),
)
def update_dashboard(indicator, level, start, end, countries, mode, sample, compare):
    both = 'both' in (compare or []) and level in LEVELS['Completion']
    trend_title, distribution_title, title, progress_title = enrollment.chart_titles(
        indicator,
        mode,
        both,
    )

    trend_subtitle = ''
    distribution_subtitle = ''
    ranking_subtitle = ''
    progress_subtitle = ''

    if start is None or end is None or end <= start or level not in LEVELS[indicator]:
        return (
            *[enrollment.empty_chart('Select a valid period') for _ in range(4)],
            [],
            'No comparison available. Choose another year.',
            'Select a valid start and end year.',
            '',
            '',
            '',
            '',
            title,
            trend_title,
            distribution_title,
            progress_title,
            '',
            '',
            '',
            '',
            [],
        )
    countries = countries or []
    rows, level_rows = enrollment.comparison_rows(
        DATA[indicator],
        level,
        end,
        LEVELS[indicator],
        sample,
        start=start,
    )

    eligible_count = int(
        (rows.Change > 0).sum()
        if mode == 'Increasing'
        else (rows.Change < 0).sum()
    )

    if 0 < eligible_count < 10:
        ranking_subtitle = f'{eligible_count} countries available'

    if not level_rows.empty and sample == 'common':
        progress_subtitle = (
            f'Same {level_rows.Code.nunique()} countries across all levels'
        )

    elif sample == 'all':
        progress_subtitle = (
            'Country samples vary by level; compare with caution.'
        )

        
    # Build figures using the shared analysis functions.
    trend = trend_chart(indicator, level, countries, start, end, compare or [])
    distribution, ranking, progress = enrollment.comparison_charts(
        rows,
        level_rows,
        indicator,
        level,
        start,
        end,
        mode,
    )

    # Apply consistent styling, then adjust the individual chart layouts.
    for fig in (trend, distribution, ranking, progress):
        fig.update_layout(
            font=dict(size=13),
            margin=dict(l=46, r=18, t=8, b=34),
            hoverlabel=dict(font_size=13),
        )
        fig.update_xaxes(tickfont=dict(size=12), title_font=dict(size=13))
        fig.update_yaxes(tickfont=dict(size=12), title_font=dict(size=13))
        fig.update_traces(textfont=dict(size=12), selector=dict(type='bar'))
    ranking.update_layout(
        margin=dict(l=102, r=42, t=3, b=27),
        uniformtext_minsize=9,
        uniformtext_mode='show',
    )
    ranking.update_yaxes(tickfont=dict(size=12), automargin=True)
    
    distribution.update_layout(
        margin=dict(l=6, r=6, t=3, b=3),
        showlegend=False
    )

    distribution.update_traces(
        textinfo='none',
        texttemplate=None,
        textposition='none',
        hovertemplate=(
            f'<b>{level} {indicator.lower()}</b><br>'
            '%{label}: %{value} countries (%{percent:.1%})'
            '<extra></extra>'
        ),
        selector=dict(type='pie')
    )
    

    trend.update_layout(
        margin=dict(l=46, r=12, t=26, b=34),
        legend=dict(orientation='h', y=1.02, yanchor='bottom', x=0, font=dict(size=12)),
    )
    trend.update_xaxes(range=[start - 0.2, end + 0.2])
    progress.update_layout(uniformtext_minsize=10)
    progress.update_xaxes(tickfont=dict(size=12))
    
    progress.update_layout(margin=dict(l=48, r=12, t=8, b=42))

    # Clear and descriptive axis labels
    trend.update_xaxes(
        title_text='Year',
        automargin=True
    )

    trend.update_yaxes(
        title_text=(
            'Enrollment and Completion Rates (%)'
            if both else f'{indicator} Rate (%)'
        ),
        automargin=True
    )

    ranking.update_xaxes(
        title_text='Change (percentage points)',
        automargin=True
    )

    ranking.update_yaxes(
        title_text='Country',
        automargin=True
    )

    progress.update_xaxes(
        title_text='Education Level',
        automargin=True
    )

    progress.update_yaxes(
    title_text='Percentage points',
    automargin=True
    )

    if progress.data:
        progress.update_traces(
            marker_line_color=[
                '#243149' if value == level else 'rgba(0,0,0,0)'
                for value in progress.data[0].x
            ],
            marker_line_width=[2 if value == level else 0 for value in progress.data[0].x],
            selector=dict(type='bar'),
        )
    
    trend.update_layout(hovermode='closest')

    # Trend chart tooltips
    for trace in trend.data:
        if trace.type != 'scatter':
            continue

        observations = [
            (year, rate)
            for year, rate in zip(trace.x, trace.y)
            if rate is not None and rate == rate
        ]

        change_text = ''

        if len(observations) >= 2:
            first_year, first_rate = observations[0]
            last_year, last_rate = observations[-1]

            change_text = (
                f'<br>Change ({first_year}–{last_year}): '
                f'{last_rate - first_rate:+.1f} percentage points'
            )

        trace.hovertemplate = (
            '<b>%{fullData.name}</b><br>'
            'Year: %{x}<br>'
            'Rate: %{y:.1f}%'
            + change_text +
            '<extra></extra>'
        )

    # Education-level chart tooltips
    progress.update_traces(
        hovertemplate=(
            '<b>%{x}</b><br>'
            'Average change: %{y:+.1f} percentage points<br>'
            'Countries compared: %{customdata[1]}'
            '<extra></extra>'
        ),
        selector=dict(type='bar')
    )
    
    cards, insight, trend_note, rank_note, progress_note = findings(
        rows,
        level_rows,
        mode,
        countries,
        indicator,
        level,
        start,
        end,
        sample,
        compare,
    )

    # Keep only essential chart notes.
    trend_note = ''

    if indicator == 'Enrollment' or both:
        trend_note = 'Gross enrollment ratios may exceed 100%.'

    if both:
        trend_note += ' Only years with both indicators are plotted.'

    if eligible_count > 0:
        rank_note = ''

    if not level_rows.empty:
        progress_note = ''

    return (
        trend,
        distribution,
        ranking,
        progress,
        cards,
        insight,
        (
            f'{level} {indicator.lower()} · Changes from {start} to {end}'
            ' · Rates, not student counts'
        ),
        trend_note,
        distribution_note(rows),
        rank_note,
        progress_note,
        title,
        trend_title,
        distribution_title,
        progress_title,
        trend_subtitle,
        distribution_subtitle,
        ranking_subtitle,
        progress_subtitle,
        distribution_summary(rows),
    )

# Click details callback
@app.callback(
    Output('distribution-click-detail', 'children'),
    Output('ranking-click-detail', 'children'),
    Input('distribution', 'clickData'),
    Input('ranking', 'clickData'),
    Input('indicator', 'value'),
    Input('level', 'value'),
    Input('start', 'value'),
    Input('end', 'value'),
    Input('mode', 'value'),
    Input('reset', 'n_clicks'),
)
def show_clicked_details(pie_click, rank_click, indicator, level, start, end, mode, reset):
    # Show dates and precise values only when a chart is clicked.
    if start is None or end is None or end <= start or level not in LEVELS[indicator]:
        return ('', '')
    rows, _ = enrollment.comparison_rows(
        DATA[indicator],
        level,
        end,
        LEVELS[indicator],
        'all',
        start=start,
    )
    measure = f'{level} {indicator.lower()}'
    if ctx.triggered_id == 'distribution' and pie_click and pie_click.get('points'):
        label = pie_click['points'][0].get('label')
        masks = {
            'Increased': rows.Change > 0,
            'Decreased': rows.Change < 0,
            'Unchanged': rows.Change == 0,
        }
        if label in masks and len(rows):
            count = int(masks[label].sum())
            return (
                (
                    f'{start}–{end}: {measure} rates {label.lower()} in {count} of {len(rows)}'
                    f' countries ({count / len(rows):.1%}).'
                ),
                '',
            )
    if ctx.triggered_id == 'ranking' and rank_click and rank_click.get('points'):
        custom = rank_click['points'][0].get('customdata') or []
        if len(custom) >= 3:
            match = rows[rows.Code == custom[2]]
            if not match.empty:
                row = match.iloc[0]
                return (
                    '',
                    (
                        f'{row.Entity}: {measure} was {row.Start:.1f}% in {start} and '
                        f'{row.End:.1f}% in {end} ({row.Change:+.1f} percentage points).'
                    ),
                )
    return ('', '')

# Fullscreen control

if hasattr(app, 'clientside_callback'):
    app.clientside_callback(
        """function(n) {
            if (!n) return window.dash_clientside.no_update;
            if (document.fullscreenElement) {
                document.exitFullscreen().catch(() => {});
            } else if (document.documentElement.requestFullscreen) {
                document.documentElement.requestFullscreen().catch(() => {});
            }
            return 'Fullscreen';
        }""",
        Output('fullscreen', 'children'),
        Input('fullscreen', 'n_clicks'),
        prevent_initial_call=True,
    )

# Local application launcher

def run_dashboard():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()

    # Open a local server on an available port.
    server = make_server('127.0.0.1', 0, app.server, threaded=True)
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'{APP_TITLE}: {url}\nPress Ctrl+C to stop.', flush=True)
    if not args.no_browser:
        timer = Timer(0.5, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    run_dashboard()
