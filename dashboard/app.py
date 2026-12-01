
import sqlite3
from contextlib import closing

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, dcc, html, Input, Output, dash_table
from src.config import ROOT, CITIES


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

NAVY = "#142B46"
BLUE = "#2563EB"
BACKGROUND = "#F1F5F9"
WHITE = "#FFFFFF"
TEXT = "#334155"
MUTED = "#64748B"
BORDER = "#E2E8F0"

CITY_ORDER = ["Beirut", "Sidon", "Tripoli", "Zahle"]

CITY_COLORS = {
    "Beirut": "#2563EB",
    "Sidon": "#EA580C",
    "Tripoli": "#059669",
    "Zahle": "#9333EA"
}

WIND_ORDER = ["0–5", ">5–10", ">10–20", ">20"]

CARD_STYLE = {
    "backgroundColor": WHITE,
    "borderRadius": "12px",
    "padding": "22px",
    "border": f"1px solid {BORDER}",
    "boxShadow": "0 2px 8px rgba(15,23,42,0.05)"
}


# ==========================================================
# 2. DATABASE CONNECTION
# ==========================================================

def read(path=ROOT / "data/warehouse.sqlite"):

    if not path.exists():
        raise FileNotFoundError(
            f"Warehouse not found: {path}. "
            "Run run_pipeline.py first."
        )

    with closing(sqlite3.connect(path)) as db:

        return pd.read_sql_query("""
            SELECT
                c.city,
                d.month,
                d.time_local,
                f.*
            FROM fact_city_hour f
            JOIN dim_city c USING (geonameid)
            JOIN dim_datetime d USING (time_utc)
        """, db)


# ==========================================================
# 3. VISUALIZATION HELPERS
# ==========================================================

def style_figure(fig, height=380):

    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(
            family="Arial",
            size=12,
            color=TEXT
        ),
        title_font=dict(
            size=18,
            color=NAVY
        ),
        margin=dict(
            l=55, r=25, t=75, b=65
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            title_text=""
        ),
        hoverlabel=dict(
            bgcolor=WHITE,
            font_size=13
        )
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor=BORDER
    )

    fig.update_yaxes(
        gridcolor=BORDER,
        zerolinecolor=BORDER
    )

    return fig


def empty_figure(title):

    fig = go.Figure()

    fig.add_annotation(
        text="Select at least one city to display results.",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=15, color=MUTED)
    )

    fig.update_layout(title=title)

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return style_figure(fig)


def kpi_card(label, value, description):

    return html.Div(
        [
            html.Div(
                label,
                style={
                    "fontSize": "13px",
                    "color": MUTED,
                    "fontWeight": "600"
                }
            ),
            html.Div(
                value,
                style={
                    "fontSize": "29px",
                    "fontWeight": "bold",
                    "color": NAVY,
                    "margin": "12px 0"
                }
            ),
            html.Div(
                description,
                style={
                    "fontSize": "12px",
                    "color": MUTED
                }
            )
        ],
        style={
            **CARD_STYLE,
            "borderTop": f"4px solid {BLUE}"
        }
    )


def graph_card(graph_id):

    return html.Div(
        dcc.Graph(
            id=graph_id,
            config={
                "displaylogo": False,
                "responsive": True
            }
        ),
        style=CARD_STYLE
    )


# ==========================================================
# 4. ANALYTICAL FIGURES
# ==========================================================

def figures(df):

    if df.empty:

        return [
            empty_figure("Monthly PM2.5 trends"),
            empty_figure("Annual PM2.5 comparison"),
            empty_figure("PM2.5 by wind speed"),
            empty_figure("Wet versus dry hours"),
            empty_figure("Weather correlations")
        ]

    # ------------------------------------------------------
    # Monthly averages
    # ------------------------------------------------------

    monthly = df.groupby(
        ["city", "month"],
        as_index=False
    ).agg(
        mean_pm25=("pm2_5", "mean"),
        hours=("pm2_5", "count")
    )

    monthly["month"] = pd.to_datetime(
        monthly["month"],
        format="%Y-%m"
    )

    monthly = monthly.sort_values(
        ["city", "month"]
    )

    fig_monthly = px.line(
        monthly,
        x="month",
        y="mean_pm25",
        color="city",
        markers=True,
        color_discrete_map=CITY_COLORS,
        category_orders={"city": CITY_ORDER},
        title="Monthly mean PM2.5",
        labels={
            "month": "Month",
            "mean_pm25": "PM2.5 (µg/m³)",
            "city": "City",
            "hours": "Hourly observations"
        },
        hover_data={
            "mean_pm25": ":.2f",
            "hours": ":,"
        }
    )

    fig_monthly.update_traces(
        line=dict(width=3),
        marker=dict(size=7)
    )

    fig_monthly.update_xaxes(
        dtick="M1",
        tickformat="%b"
    )

    # ------------------------------------------------------
    # Annual averages
    # ------------------------------------------------------

    annual = df.groupby(
        "city",
        as_index=False
    ).agg(
        mean_pm25=("pm2_5", "mean"),
        hours=("pm2_5", "count")
    ).sort_values(
        "mean_pm25",
        ascending=False
    )

    fig_annual = px.bar(
        annual,
        x="city",
        y="mean_pm25",
        color="city",
        color_discrete_map=CITY_COLORS,
        category_orders={
            "city": annual["city"].tolist()
        },
        title="Annual mean PM2.5 by city",
        text_auto=".2f",
        labels={
            "city": "City",
            "mean_pm25": "PM2.5 (µg/m³)",
            "hours": "Hourly observations"
        },
        hover_data={
            "mean_pm25": ":.2f",
            "hours": ":,"
        }
    )

    fig_annual.update_layout(showlegend=False)
    fig_annual.update_yaxes(rangemode="tozero")

    # ------------------------------------------------------
    # Wind-speed categories
    # ------------------------------------------------------

    wind_data = df.assign(
        wind_band=pd.cut(
            df["wind_speed_10m"],
            bins=[0, 5, 10, 20, float("inf")],
            labels=WIND_ORDER,
            include_lowest=True
        )
    )

    wind = wind_data.groupby(
        ["city", "wind_band"],
        observed=True,
        as_index=False
    ).agg(
        mean_pm25=("pm2_5", "mean"),
        hours=("pm2_5", "count")
    )

    wind["sample_note"] = wind["hours"].apply(
        lambda n: (
            "Small sample: interpret cautiously"
            if n < 30
            else "At least 30 observations"
        )
    )

    fig_wind = px.bar(
        wind,
        x="wind_band",
        y="mean_pm25",
        color="city",
        barmode="group",
        color_discrete_map=CITY_COLORS,
        category_orders={
            "wind_band": WIND_ORDER,
            "city": CITY_ORDER
        },
        title="PM2.5 by wind-speed category",
        labels={
            "wind_band": "Wind speed (km/h)",
            "mean_pm25": "PM2.5 (µg/m³)",
            "city": "City",
            "hours": "Hourly observations",
            "sample_note": "Sample note"
        },
        hover_data={
            "mean_pm25": ":.2f",
            "hours": ":,",
            "sample_note": True
        }
    )

    # ------------------------------------------------------
    # Precipitation analysis
    # ------------------------------------------------------

    rain_data = df.assign(
        rain=df["wet_hour"].map({
            0: "Dry",
            1: "Wet"
        })
    )

    rain = rain_data.groupby(
        ["city", "rain"],
        as_index=False
    ).agg(
        mean_pm25=("pm2_5", "mean"),
        hours=("pm2_5", "count")
    )

    fig_rain = px.bar(
        rain,
        x="rain",
        y="mean_pm25",
        color="city",
        barmode="group",
        color_discrete_map=CITY_COLORS,
        category_orders={
            "rain": ["Dry", "Wet"],
            "city": CITY_ORDER
        },
        title="PM2.5 during wet and dry hours",
        labels={
            "rain": "Precipitation status",
            "mean_pm25": "PM2.5 (µg/m³)",
            "city": "City",
            "hours": "Hourly observations"
        },
        hover_data={
            "mean_pm25": ":.2f",
            "hours": ":,"
        }
    )

    # ------------------------------------------------------
    # Correlation analysis
    # ------------------------------------------------------

    correlations = []

    variables = {
        "wind_speed_10m": "Wind speed",
        "precipitation": "Precipitation"
    }

    for city, group in df.groupby("city"):

        for variable, label in variables.items():

            for method in ["pearson", "spearman"]:

                correlations.append({
                    "city": city,
                    "variable": label,
                    "method": method.capitalize(),
                    "correlation": group["pm2_5"].corr(
                        group[variable],
                        method=method
                    )
                })

    corr = pd.DataFrame(correlations)

    fig_corr = px.bar(
        corr,
        x="city",
        y="correlation",
        color="method",
        facet_col="variable",
        barmode="group",
        category_orders={
            "city": CITY_ORDER,
            "variable": [
                "Wind speed",
                "Precipitation"
            ]
        },
        color_discrete_map={
            "Pearson": "#2563EB",
            "Spearman": "#0D9488"
        },
        title="Weather associations with PM2.5",
        labels={
            "city": "City",
            "correlation": "Correlation coefficient",
            "method": "Method"
        },
        hover_data={
            "correlation": ":.4f"
        }
    )

    fig_corr.update_yaxes(range=[-1, 1])

    fig_corr.for_each_annotation(
        lambda a: a.update(
            text=a.text.split("=")[-1]
        )
    )

    return [
        style_figure(fig_monthly, 430),
        style_figure(fig_annual, 390),
        style_figure(fig_wind, 390),
        style_figure(fig_rain, 390),
        style_figure(fig_corr, 420)
    ]


# ==========================================================
# 5. APPLICATION LAYOUT
# ==========================================================

app = Dash(__name__)

app.title = "Lebanon Air Quality Observatory"

app.layout = html.Main(

    [

        # Header

        html.Div(

            [

                html.Div(
                    "DSC620 | DATA ENGINEERING",
                    style={
                        "fontSize": "12px",
                        "letterSpacing": "2px",
                        "color": "#93C5FD",
                        "fontWeight": "bold"
                    }
                ),

                html.H1(
                    "Lebanon Air Quality Observatory",
                    style={
                        "fontSize": "34px",
                        "margin": "12px 0",
                        "color": WHITE
                    }
                ),

                html.P(
                    "Hourly air pollution and weather "
                    "analysis across four Lebanese cities",
                    style={
                        "color": "#CBD5E1",
                        "fontSize": "16px"
                    }
                ),

                html.Div(
                    "STUDY PERIOD: JANUARY–DECEMBER 2025",
                    style={
                        "color": WHITE,
                        "fontSize": "12px",
                        "fontWeight": "bold"
                    }
                )

            ],

            style={
                "backgroundColor": NAVY,
                "padding": "32px",
                "borderRadius": "14px",
                "marginBottom": "22px"
            }

        ),

        # City filter

        html.Div(

            [

                html.H3(
                    "Explore the data",
                    style={
                        "marginTop": "0",
                        "color": NAVY
                    }
                ),

                html.Label(
                    "Select one or more cities",
                    style={
                        "fontSize": "13px",
                        "color": MUTED
                    }
                ),

                dcc.Dropdown(
                    options=[
                        {"label": c, "value": c}
                        for c in CITY_ORDER
                    ],
                    value=list(CITIES),
                    multi=True,
                    id="cities",
                    placeholder="Select cities..."
                )

            ],

            style={
                **CARD_STYLE,
                "marginBottom": "20px"
            }

        ),

        # Dynamic KPI cards

        html.Div(

            id="summary",

            style={
                "display": "grid",
                "gridTemplateColumns":
                    "repeat(auto-fit, minmax(220px, 1fr))",
                "gap": "16px",
                "marginBottom": "22px"
            }

        ),

        # Monthly chart

        graph_card("monthly"),

        # Annual and wind charts

        html.Div(

            [
                graph_card("annual"),
                graph_card("wind")
            ],

            style={
                "display": "grid",
                "gridTemplateColumns":
                    "repeat(auto-fit, minmax(420px, 1fr))",
                "gap": "18px",
                "marginTop": "18px"
            }

        ),

        # Rain and correlation charts

        html.Div(

            [
                graph_card("rain"),
                graph_card("correlations")
            ],

            style={
                "display": "grid",
                "gridTemplateColumns":
                    "repeat(auto-fit, minmax(420px, 1fr))",
                "gap": "18px",
                "marginTop": "18px"
            }

        ),

        # Monthly rankings

        html.Div(

            [

                html.H2(
                    "Monthly pollution rankings",
                    style={"color": NAVY}
                ),

                html.P(
                    "Rank 1 represents the highest monthly "
                    "mean PM2.5 among the selected cities.",
                    style={
                        "color": MUTED,
                        "fontSize": "13px"
                    }
                ),

                dash_table.DataTable(

                    id="ranking-table",

                    columns=[
                        {
                            "name": "Month",
                            "id": "month"
                        },
                        {
                            "name": "City",
                            "id": "city"
                        },
                        {
                            "name": "Mean PM2.5 (µg/m³)",
                            "id": "mean_pm25",
                            "type": "numeric"
                        },
                        {
                            "name": "Hourly observations",
                            "id": "hours",
                            "type": "numeric"
                        },
                        {
                            "name": "Rank",
                            "id": "rank",
                            "type": "numeric"
                        }
                    ],

                    page_size=12,
                    sort_action="native",
                    filter_action="native",

                    style_table={
                        "overflowX": "auto"
                    },

                    style_header={
                        "backgroundColor": NAVY,
                        "color": WHITE,
                        "fontWeight": "bold",
                        "padding": "12px"
                    },

                    style_cell={
                        "fontFamily": "Arial",
                        "fontSize": "13px",
                        "padding": "12px",
                        "textAlign": "center",
                        "border": f"1px solid {BORDER}"
                    },

                    style_data_conditional=[
                        {
                            "if": {"row_index": "odd"},
                            "backgroundColor": "#F8FAFC"
                        },
                        {
                            "if": {
                                "filter_query": "{rank} = 1"
                            },
                            "backgroundColor": "#DBEAFE",
                            "color": NAVY,
                            "fontWeight": "bold"
                        }
                    ]

                )

            ],

            style={
                **CARD_STYLE,
                "marginTop": "18px"
            }

        ),

        # Interpretation and limitations

        html.Div(

            [

                html.H2(
                    "Interpretation and limitations",
                    style={"color": NAVY}
                ),

                html.P(
                    "The dashboard presents descriptive "
                    "associations between PM2.5, wind speed "
                    "and precipitation. These associations "
                    "do not establish causality."
                ),

                html.P(
                    "Open-Meteo provides model-based "
                    "environmental estimates rather than "
                    "direct ground-station measurements."
                ),

                html.P(
                    "Wind-speed categories containing fewer "
                    "than 30 hourly observations are flagged "
                    "in chart tooltips as a descriptive "
                    "small-sample warning."
                ),

                html.P(
                    "Hourly observations may be temporally "
                    "dependent. Correlation coefficients "
                    "are descriptive and are not accompanied "
                    "by inferential significance claims."
                ),

                html.P(
                    "Calendar months use Asia/Beirut local "
                    "time, while UTC timestamps preserve "
                    "unique hourly warehouse keys."
                )

            ],

            style={
                **CARD_STYLE,
                "marginTop": "18px",
                "fontSize": "14px",
                "lineHeight": "1.7",
                "color": TEXT
            }

        ),

        # Footer

        html.Footer(

            [

                html.P(
                    "DSC620 Data Engineering | "
                    "Lebanon Air Quality Observatory"
                ),

                html.P(
                    [
                        "Data sources: ",
                        html.A(
                            "Open-Meteo Air Quality",
                            href="https://open-meteo.com/en/docs/air-quality-api",
                            target="_blank"
                        ),
                        " | ",
                        html.A(
                            "Open-Meteo Historical Weather",
                            href="https://open-meteo.com/en/docs/historical-weather-api",
                            target="_blank"
                        ),
                        " | ",
                        html.A(
                            "GeoNames",
                            href="https://www.geonames.org/",
                            target="_blank"
                        )
                    ]
                )

            ],

            style={
                "textAlign": "center",
                "fontSize": "12px",
                "color": MUTED,
                "padding": "24px"
            }

        )

    ],

    style={
        "maxWidth": "1450px",
        "margin": "auto",
        "padding": "24px",
        "backgroundColor": BACKGROUND,
        "fontFamily": "Arial, sans-serif",
        "minHeight": "100vh"
    }

)


# ==========================================================
# 6. INTERACTIVE CALLBACK
# ==========================================================

@app.callback(

    Output("summary", "children"),
    Output("monthly", "figure"),
    Output("annual", "figure"),
    Output("wind", "figure"),
    Output("rain", "figure"),
    Output("correlations", "figure"),
    Output("ranking-table", "data"),

    Input("cities", "value")

)

def update(cities):

    selected = cities or []

    df = read()

    df = df[
        df["city"].isin(selected)
    ].copy()

    if df.empty:

        cards = [

            kpi_card(
                "Matched city-hours",
                "0",
                "No observations selected"
            ),

            kpi_card(
                "Selected cities",
                "0",
                "Choose at least one city"
            ),

            kpi_card(
                "Highest annual mean",
                "N/A",
                "No selected data"
            ),

            kpi_card(
                "Data coverage",
                "N/A",
                "No selected cities"
            )

        ]

        return cards, *figures(df), []

    annual = df.groupby(
        "city"
    )["pm2_5"].mean()

    highest_city = annual.idxmax()
    highest_mean = annual.max()

    expected_hours = len(selected) * 8760

    coverage = (
        100 * len(df) / expected_hours
        if expected_hours
        else 0
    )

    cards = [

        kpi_card(
            "Matched city-hours",
            f"{len(df):,}",
            "Validated hourly fact records"
        ),

        kpi_card(
            "Selected cities",
            f"{df['city'].nunique()}",
            "Out of four Lebanese cities"
        ),

        kpi_card(
            "Highest annual mean",
            f"{highest_city}: {highest_mean:.2f}",
            "PM2.5 concentration (µg/m³)"
        ),

        kpi_card(
            "Data coverage",
            f"{coverage:.1f}%",
            "Observed vs. expected city-hours"
        )

    ]

    rankings = df.groupby(

        ["month", "city"],
        as_index=False

    ).agg(

        mean_pm25=("pm2_5", "mean"),
        hours=("pm2_5", "count")

    )

    rankings["rank"] = rankings.groupby(
        "month"
    )["mean_pm25"].rank(
        ascending=False,
        method="min"
    ).astype(int)

    rankings = rankings.sort_values(
        ["month", "rank"]
    )

    rankings["mean_pm25"] = rankings[
        "mean_pm25"
    ].round(2)

    return (
        cards,
        *figures(df),
        rankings.to_dict("records")
    )


# ==========================================================
# 7. RUN APPLICATION
# ==========================================================

if __name__ == "__main__":
    app.run(debug=False)