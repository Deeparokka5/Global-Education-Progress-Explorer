"""Shared data preparation and Plotly charts for education indicators."""
from pathlib import Path
import pandas as pd
import pycountry
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent
INDICATOR = 'Enrollment'
APP_TITLE = 'Global Education Progress Explorer'
DEFAULT_COUNTRIES = ['NPL', 'GBR', 'GHA']
APP_SUBTITLE = 'Exploring Enrollment and Completion Rates Across Countries Over Time'
LEVELS = ['Primary', 'Lower secondary', 'Upper secondary', 'Tertiary']
UP, DOWN, NEUTRAL = '#2563A6', '#B91C1C', '#CBD5E1'
PALETTE = ['#0072B2', '#D55E00','#00845F','#CC79A7','#6B4C9A'   ]

def read_data(filename, indicator, levels):
    data = pd.read_csv(ROOT / 'Dataset' / filename)
    country_codes = {country.alpha_3 for country in pycountry.countries}
    data = data[data.Code.isin(country_codes)].copy()
    columns = [level + ' ' + indicator.lower() for level in levels]
    data = data.melt(id_vars=['Entity', 'Code', 'Year'], value_vars=columns,
                     var_name='Level', value_name='Rate')
    data['Level'] = data.Level.str.replace(' ' + indicator.lower(), '', regex=False)
    for col in ['Year', 'Rate']:
        data[col] = pd.to_numeric(data[col], errors='coerce')
    data = data.dropna(subset=['Entity', 'Year', 'Rate']).drop_duplicates()
    data['Year'] = data.Year.astype(int)
    if data.duplicated(['Code', 'Year', 'Level']).any():
        raise ValueError(f'Conflicting country-year-level observations in {filename}')
    return data.sort_values(['Code', 'Level', 'Year'])


def load_data():
    return read_data('enrollment_only_cleaned.csv', 'Enrollment', LEVELS)


def changes(data, start, end):
    keys = ['Code', 'Level']
    first = data[data.Year == start][keys + ['Rate']].rename(columns={'Rate': 'Start'})
    last = data[data.Year == end][keys + ['Entity', 'Rate']].rename(columns={'Rate': 'End'})
    result = first.merge(last, on=keys, validate='one_to_one')
    result['Change'] = (result.End - result.Start).round(8)
    return result


def style(fig):
    fig.update_layout(template='plotly_white', autosize=True, height=None,
                      margin=dict(l=58, r=24, t=22, b=44),
                      font=dict(family='Arial, sans-serif', size=18, color='#334155'),
                      paper_bgcolor='white', plot_bgcolor='white',
                      legend=dict(orientation='h', y=1.02, x=0, title_text='', font=dict(size=17)),
                      hoverlabel=dict(bgcolor='white', font_color='#172b40', font_size=16))
    fig.update_xaxes(tickfont=dict(size=17), title_font=dict(size=18), gridcolor='#edf1f5', automargin=True, zerolinecolor='#aab5c2')
    fig.update_yaxes(tickfont=dict(size=17), title_font=dict(size=18), gridcolor='#edf1f5', automargin=True, zerolinecolor='#aab5c2')
    return fig


def empty_chart(message='No comparable observations for this selection'):
    fig = go.Figure()
    fig.add_annotation(text=message, x=.5, y=.5, xref='paper', yref='paper', showarrow=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig)


def trend(data, countries, start, end):
    rows = data[data.Code.isin(countries or []) & data.Year.between(start, end)]
    if rows.empty:
        return empty_chart('Select countries with available data')
    # Reindex each country so absent years are explicit gaps, not interpolated values.
    fig = go.Figure()
    for i, code in enumerate(countries or []):
        group = rows[rows.Code == code]
        if group.empty:
            continue
        name = group.Entity.iloc[0]
        annual = group.set_index('Year').Rate.reindex(range(start, end + 1))
        fig.add_scatter(x=annual.index, y=annual, name=name, mode='lines+markers',
                        connectgaps=True, marker=dict(size=6),
                        line=dict(width=3, color=PALETTE[i % len(PALETTE)],
                                  dash='solid'),
                        hovertemplate='%{x}: %{y:.1f}%<extra>%{fullData.name}</extra>')
    fig.update_layout(showlegend=True, hovermode='closest', xaxis_title='Year', yaxis_title='Rate (%)')
    fig.update_xaxes(dtick=5 if end-start>15 else 2 if end-start>8 else 1, range=[start-.2, end+.2])

    # A line chart need not start at zero; use a clearly labelled observed-rate scale.
    low, high = rows.Rate.min(), rows.Rate.max()
    span = max(high-low, 10)
    mid = (low+high)/2
    fig.update_yaxes(range=[max(0, mid-span*.6), mid+span*.6], autorange=False)
    return style(fig)


def ranking(rows, mode='Increasing'):
    up = rows[rows.Change > 0].nlargest(10, 'Change')
    down = rows[rows.Change < 0].nsmallest(10, 'Change')
    ranked = pd.concat([up, down]) if mode == 'Both' else (up if mode in ('Increasing', 'Improving') else down)
    if ranked.empty:
        return empty_chart('No countries in this ranking')
    ranked = ranked.sort_values('Change', ascending=mode != 'Declining')
    fig = go.Figure(go.Bar(x=ranked.Change, y=list(range(len(ranked))), orientation='h', width=.65,
                           text=ranked.Change.map(lambda v: f'{v:+.1f}'), textposition='outside', textfont=dict(size=17), cliponaxis=False,
                           marker_color=[UP if v > 0 else DOWN for v in ranked.Change],
                           customdata=ranked[['Start', 'End', 'Code']].to_numpy(),
                           hovertext=ranked.Entity, hovertemplate='%{hovertext}<br>Start: %{customdata[0]:.1f}%<br>End: %{customdata[1]:.1f}%<br>Change: %{x:+.1f} pp<extra></extra>'))
    style(fig)
    fig.update_layout(xaxis_title='Change (pp)', margin=dict(l=110,r=50,t=15,b=45),
                      yaxis=dict(tickmode='array', tickvals=list(range(len(ranked))),
                                 ticktext=ranked.Entity.tolist(), tickfont=dict(size=17),
                                 range=[-.6, len(ranked)-.4], showgrid=False, zeroline=False, showline=False))
    low, high = min(0, ranked.Change.min()), max(0, ranked.Change.max())
    pad = max((high-low)*.15, .3)
    fig.update_xaxes(range=[low-pad, high+pad])
    return fig


def level_progress(rows):
    if rows.empty:
        return empty_chart()
    summary = rows.groupby('Level').Change.agg(['mean', 'count']).reindex(LEVELS).dropna().reset_index()
    fig = px.bar(summary, x='Level', y='mean', hover_data={'count': True, 'mean': ':+.2f'},
                 category_orders={'Level': LEVELS}, labels={'mean': 'Average change (pp)', 'count': 'Countries', 'Level': ''},
                 text=summary.apply(lambda r: f'{r["mean"]:+.1f}', axis=1))
    fig.update_traces(marker_color=[UP if v > 0 else DOWN if v < 0 else NEUTRAL for v in summary['mean']], textposition='outside', textfont=dict(size=17), cliponaxis=False)
    fig.update_traces(
        customdata=summary[['Level', 'count']].to_numpy(),
        hovertext=[
            f"<b>{r.Level}</b><br>"
            f"Average change: {r.mean:.2f} pp<br>"
            f"Countries: {int(r.count)}"
            for r in summary.itertuples()
        ],
        hovertemplate='%{hovertext}<extra></extra>'
    )
    style(fig)
    fig.update_layout(bargap=.42, uniformtext_minsize=16, uniformtext_mode='show')
    fig.update_xaxes(
        tickmode='array',
        tickvals=summary.Level.tolist(),
        ticktext=summary.Level.tolist()
    )
    lo, hi = min(0, summary['mean'].min()), max(0, summary['mean'].max())
    pad = max((hi-lo)*.18, .5)
    fig.update_yaxes(range=[lo-pad, hi+pad])
    return fig

def comparison_rows(data, level, end, levels, sample="common", *, start=2000):
    """Return exact selected-year country pairs and the sample used for level comparison."""
    all_changes = changes(data, int(start), int(end)).dropna(subset=["Change"])
    rows = all_changes[all_changes.Level == level]
    if sample == "common":
        counts = all_changes.groupby("Code").Level.nunique()
        common_codes = counts[counts == len(levels)].index
        level_rows = all_changes[all_changes.Code.isin(common_codes)]
    else:
        level_rows = all_changes
    return rows, level_rows


def valid_start_years(data):
    """Years with a later observation for at least one of the same countries."""
    return sorted(int(y) for y in data.loc[data.Year < data.groupby("Code").Year.transform("max"), "Year"].unique())

def valid_end_years(data, start):
    if start is None:
        return []
    codes = data.loc[data.Year == start, "Code"]
    return sorted(int(y) for y in data.loc[data.Code.isin(codes) & (data.Year > start), "Year"].unique())


def default_countries(data, start, end, preferred=DEFAULT_COUNTRIES, limit=3):
    """Select a small, reproducible comparison with exact endpoints where possible."""
    paired = set(data.loc[data.Year == start, 'Code']) & set(data.loc[data.Year == end, 'Code'])
    period = data[data.Year.between(start, end)]
    names = period[['Code', 'Entity']].drop_duplicates('Code').sort_values(['Entity', 'Code'])
    
    # Prefer named defaults; otherwise use countries with more observations, then ISO country-code order.
    observations = period.groupby('Code').Year.nunique()
    ordered = sorted(names.Code, key=lambda code: (-int(observations[code]), code))
    result = []
    for pool in (paired, set(period.Code)):
        for code in [*preferred, *ordered]:
            if code in pool and code not in result:
                result.append(code)
                if len(result) == limit:
                    return result
    return result


def change_distribution(rows):
    """Share of countries with rising, falling or unchanged rates."""
    if rows.empty:
        return empty_chart('No countries with data in both years')
    changes = rows['Change']
    labels = ['Increased', 'Decreased', 'Unchanged']
    counts = [int((changes > 0).sum()), int((changes < 0).sum()),
              int((changes == 0).sum())]
    colors = [UP, DOWN, NEUTRAL]
    groups = [(label, count, color) for label, count, color in zip(labels, counts, colors) if count]
    labels, counts, colors = zip(*groups)
    fig = go.Figure(go.Pie(
        labels=labels, values=counts, hole=0.56, sort=False,
        marker=dict(colors=colors, line=dict(color='white', width=2)),
        texttemplate='%{percent}', textposition='inside',
        insidetextfont=dict(color=['#172b40' if label == 'Unchanged' else 'white' for label in labels], size=13),
        hovertemplate='%{label}: %{value} countries (%{percent})<extra></extra>'
    ))
    fig.add_annotation(text=f'<b>{len(rows)}</b><br>Countries', x=0.5, y=0.5,
                       xref='paper', yref='paper', showarrow=False,
                       font=dict(size=16, color='#203451'))
    style(fig)
    fig.update_layout(showlegend=False, clickmode='event+select')
    return fig


def chart_titles(indicator, mode='Increasing', compare=False):
    """Shared approved chart titles for dashboard and notebooks."""
    measure = 'Enrollment and Completion' if compare else indicator
    direction = 'Increase' if mode == 'Increasing' else 'Decline'
    return (f'{measure} Rate Trends Across Countries Over Time',
            f'Distribution of Countries by {indicator} Rate Change',
            f'Top 10 Countries by {indicator} Rate {direction}',
            f'Average {indicator} Rate Change by Education Level')


def indicator_trend(data, countries, start, end, indicator):
    fig = trend(data, countries, start, end)

    axis_title = (
        'Gross Enrollment Ratio (%)'
        if indicator == 'Enrollment'
        else 'Completion Rate (%)'
    )

    fig.update_yaxes(title_text=axis_title)

    return fig


def comparison_charts(rows, level_rows, indicator, level, start, end, mode):
    """Shared donut, ranking and education-level figures."""
    measure = f'{level} {indicator.lower()}'
    distribution = change_distribution(rows)
    rank = ranking(rows, mode)
    distribution.update_traces(hovertemplate=f'<b>{measure.capitalize()}</b><br>%{{label}}: %{{value}} countries (%{{percent}})<br>{start} to {end}<extra></extra>', selector=dict(type='pie'))
    rank.update_traces(hovertemplate=f'<b>%{{hovertext}}</b><br>{measure.capitalize()}<br>{start}: %{{customdata[0]:.1f}}%<br>{end}: %{{customdata[1]:.1f}}%<br>Change: %{{x:+.1f}} percentage points<extra></extra>', selector=dict(type='bar'))
    return distribution, rank, level_progress(level_rows)


def prepare_analysis(data, indicator, levels, level, start, end, countries, mode='Increasing', sample='common'):
    if level not in levels or mode not in ('Increasing','Declining') or sample not in ('common','all'):
        raise ValueError('Invalid education level, ranking direction or sample')
    selected = data[data.Level == level]
    if start not in valid_start_years(selected) or end not in valid_end_years(selected, start):
        raise ValueError('Select a valid pair of years with comparable countries')
    if any(code not in set(selected.Code) for code in countries):
        raise ValueError('Select available country codes for this level')
    rows, level_rows = comparison_rows(data, level, end, levels, sample, start=start)
    return rows, level_rows, (indicator_trend(selected, countries, start, end, indicator),
                            *comparison_charts(rows, level_rows, indicator, level, start, end, mode))


def analyze(level, start, end, countries, mode='Increasing', sample='common'):
    return prepare_analysis(load_data(), INDICATOR, LEVELS, level, start, end, countries, mode, sample)


def notebook_figure(fig, title, subtitle):
    """Add panel title and subtitle to a standalone notebook figure."""
    fig = go.Figure(fig)
    fig.update_layout(title=dict(text=f'{title}<br><sup>{subtitle}</sup>', x=.02, font=dict(size=19)),
                      height=440, margin=dict(t=95), font=dict(size=14), legend=dict(font=dict(size=12)))
    fig.update_xaxes(tickfont=dict(size=12), title_font=dict(size=14))
    fig.update_yaxes(tickfont=dict(size=12), title_font=dict(size=14))
    fig.update_traces(textfont=dict(size=12), selector=dict(type='bar'))
    if fig.data and fig.data[0].type == 'pie':
        fig.update_layout(showlegend=True, legend=dict(orientation='h',x=.5,xanchor='center',y=-.05,yanchor='top'), margin=dict(b=60))
    return fig
