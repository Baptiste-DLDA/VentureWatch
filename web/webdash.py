import dash
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output
import pandas as pd
import plotly.express as px
import json
import os

DATA_FILE = "techcrunch_data_structured_openai_20.json"

# Ajout des icones Bootstrap et de la Google Font 'Roboto' pour un look moderne
EXTERNAL_STYLESHEETS = [
    dbc.themes.CYBORG,
    dbc.icons.BOOTSTRAP,
    "https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap"
]

app = dash.Dash(__name__, external_stylesheets=EXTERNAL_STYLESHEETS)
server = app.server

# --- STYLES PERSONNALISÉS (CSS IN-LINE) ---
# On définit des variables de style pour garder le code propre
STYLE_CONTENT = {
    "fontFamily": "'Roboto', sans-serif",
    "padding": "20px"
}

STYLE_CARD = {
    "border": "none",
    "borderRadius": "12px",
    "backgroundColor": "#2b2b2b", # Un gris un peu plus clair que le fond noir
    "boxShadow": "0 4px 6px rgba(0, 0, 0, 0.3)"
}

STYLE_HEADER_TABLE = {
    'backgroundColor': '#1a1a1a',
    'color': '#0dcaf0', # Cyan neon
    'fontWeight': 'bold',
    'borderBottom': '2px solid #0dcaf0',
    'textAlign': 'left'
}

STYLE_CELL_TABLE = {
    'backgroundColor': '#2b2b2b',
    'color': 'white',
    'border': 'none',
    'borderBottom': '1px solid #444',
    'textAlign': 'left',
    'padding': '12px'
}

def load_data():
    """Charge et nettoie les données JSON."""
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame()
    
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    df = pd.DataFrame(data)
    
    if not df.empty:
        df['amount_num'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)
        
        def format_money(row):
            amount = row.get('amount_num', 0)
            currency = row.get('currency', 'USD')
            if amount >= 1_000_000_000:
                return f"{amount/1_000_000_000:.1f}B {currency}"
            elif amount >= 1_000_000:
                return f"{amount/1_000_000:.1f}M {currency}"
            elif amount > 0:
                return f"{amount/1_000:.0f}K {currency}"
            return "Non dévoilé"
            
        df['display_amount'] = df.apply(format_money, axis=1)
        df['investors_str'] = df['investors'].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))
        
    return df

# --- COMPOSANTS DU LAYOUT ---

def create_kpi_card(title, value, icon, color="primary"):
    """Crée une carte KPI avec une bordure latérale colorée."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div([
                    html.H6(title, className="text-muted text-uppercase", style={"fontSize": "0.75rem", "letterSpacing": "1px"}),
                    html.H3(value, className="fw-bold text-white", style={"marginTop": "5px"}),
                ]),
                html.Div(
                    html.I(className=f"bi bi-{icon}", style={"fontSize": "2rem", "color": f"var(--bs-{color})"}),
                    className=f"bg-{color} bg-opacity-10 p-3 rounded-circle d-flex align-items-center justify-content-center",
                    style={"width": "60px", "height": "60px"}
                )
            ], className="d-flex justify-content-between align-items-center")
        ]),
        style={**STYLE_CARD, "borderLeft": f"5px solid var(--bs-{color})"},
        className="mb-4"
    )

# --- LAYOUT PRINCIPAL ---
app.layout = dbc.Container([
    
    # 1. En-tête
    dbc.Row([
        dbc.Col([
            html.H2(["Venture", html.Span("Watch", className="text-info")], className="fw-bold"),
            html.P("Tableau de bord de surveillance des levées de fonds TechCrunch", className="text-muted")
        ], width=8),
        dbc.Col(
            dbc.Button(
                [html.I(className="bi bi-arrow-clockwise me-2"), "Rafraîchir"], 
                id="btn-refresh", 
                color="primary", 
                outline=True,
                className="mt-2"
            ), 
            width=4, className="text-end align-self-center"
        )
    ], className="my-4 pb-2 border-bottom border-secondary"),

    # Zone de contenu dynamique
    html.Div(id='dashboard-content'),

    dcc.Interval(id='interval-component', interval=60*1000, n_intervals=0)

], fluid=True, style=STYLE_CONTENT)


# --- CALLBACKS ---
@app.callback(
    Output('dashboard-content', 'children'),
    [Input('btn-refresh', 'n_clicks'), Input('interval-component', 'n_intervals')]
)
def update_dashboard(n_clicks, n_intervals):
    df = load_data()
    
    if df.empty:
        return dbc.Alert("Aucune donnée disponible. Lancez le scraper d'abord.", color="danger")

    # Calculs KPI
    total_deals = len(df)
    total_amount = df['amount_num'].sum()
    top_sector = df['round_type'].mode()[0] if 'round_type' in df.columns else "N/A"
    
    # Formatage montant total
    if total_amount >= 1_000_000_000:
        total_str = f"${total_amount/1_000_000_000:.2f}B"
    else:
        total_str = f"${total_amount/1_000_000:.1f}M"

    # Graphique amélioré
    fig = px.bar(
        df, 
        x='startup', 
        y='amount_num',
        color='round_type',
        # Palette de couleurs personnalisée et vibrante
        color_discrete_sequence=px.colors.qualitative.Pastel1, 
        title="<b>Répartition des Montants Levés</b>",
        template="plotly_dark",
        labels={'amount_num': 'Montant ($)', 'startup': 'Startup', 'round_type': 'Série'}
    )
    
    # Nettoyage du graphique pour un look plus "pro"
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Roboto", color="#ccc"),
        title_font_size=20,
        legend_title_text=None,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor='#444'),
        margin=dict(l=40, r=20, t=60, b=40)
    )

    # Construction du Layout dynamique
    layout = [
        # Ligne 1 : KPIs
        dbc.Row([
            dbc.Col(create_kpi_card("Total Deals", str(total_deals), "activity", "success"), width=12, md=3),
            dbc.Col(create_kpi_card("Volume Total", total_str, "cash-stack", "warning"), width=12, md=3),
            dbc.Col(create_kpi_card("Type Dominant", top_sector, "pie-chart", "info"), width=12, md=3),
            dbc.Col(create_kpi_card("Dernière Maj", "À l'instant", "clock-history", "light"), width=12, md=3),
        ]),

        # Ligne 2 : Graphique + News Feed
        dbc.Row([
            # Graphique dans une carte
            dbc.Col(
                dbc.Card([
                    dbc.CardBody(dcc.Graph(figure=fig, config={'displayModeBar': False}))
                ], style=STYLE_CARD), 
                width=12, lg=8, className="mb-4"
            ),
            
            # News Feed
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="bi bi-newspaper me-2 text-info"),
                        "Dernières Levées"
                    ], style={"backgroundColor": "transparent", "borderBottom": "1px solid #444", "fontWeight": "bold"}),
                    dbc.CardBody([
                        dbc.ListGroup([
                            dbc.ListGroupItem([
                                html.Div([
                                    html.H6(row['startup'], className="mb-0 text-white fw-bold"),
                                    dbc.Badge(row['round_type'], color="dark", className="border border-secondary"),
                                ], className="d-flex w-100 justify-content-between align-items-center"),
                                html.Div(
                                    html.Small(row['display_amount'], className="text-info fw-bold"),
                                    className="mt-1"
                                ),
                                html.P(f"Investisseurs: {str(row['investors'])[:40]}...", className="mb-1 small text-muted", style={"fontSize": "0.8rem"}),
                                html.Small(html.A("Lire l'article →", href=row['link'], target="_blank", className="text-decoration-none text-secondary stretched-link"))
                            ], action=True, style={"backgroundColor": "transparent", "border": "none", "borderBottom": "1px solid #333"}, className="px-0") 
                            for index, row in df.head(5).iterrows()
                        ], flush=True)
                    ])
                ], style=STYLE_CARD),
                width=12, lg=4, className="mb-4"
            )
        ]),

        # Ligne 3 : Tableau Complet
        dbc.Row([
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader([
                        html.I(className="bi bi-table me-2 text-primary"),
                        "Base de données détaillée"
                    ], style={"backgroundColor": "transparent", "borderBottom": "1px solid #444", "fontWeight": "bold"}),
                    dbc.CardBody([
                        dash_table.DataTable(
                            data=df[['date', 'startup', 'display_amount', 'round_type', 'investors_str']].to_dict('records'),
                            columns=[
                                {'name': 'DATE', 'id': 'date'},
                                {'name': 'STARTUP', 'id': 'startup'},
                                {'name': 'MONTANT', 'id': 'display_amount'},
                                {'name': 'SÉRIE', 'id': 'round_type'},
                                {'name': 'INVESTISSEURS', 'id': 'investors_str'},
                            ],
                            style_header=STYLE_HEADER_TABLE,
                            style_data=STYLE_CELL_TABLE,
                            # Style conditionnel pour faire ressortir les montants
                            style_data_conditional=[
                                {
                                    'if': {'row_index': 'odd'},
                                    'backgroundColor': '#252525', # Lignes alternées
                                },
                                {
                                    'if': {'column_id': 'display_amount'},
                                    'color': '#20c997', # Vert pour l'argent
                                    'fontWeight': 'bold'
                                },
                                {
                                    'if': {'column_id': 'startup'},
                                    'color': 'white',
                                    'fontWeight': 'bold'
                                }
                            ],
                            page_size=10,
                            filter_action="native",
                            sort_action="native",
                            style_as_list_view=True, # Enlève les bordures verticales style grille
                        )
                    ])
                ], style=STYLE_CARD)
            )
        ])
    ]
    return layout

if __name__ == '__main__':
    app.run(debug=True)