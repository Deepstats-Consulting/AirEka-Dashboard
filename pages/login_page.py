"""
AirEka — Page de connexion/inscription premium
IndabaX Cameroon 2026
"""

from dash import html, dcc


def create_login_layout(theme='dark'):
    """Retourne le layout complet de la page de connexion/inscription."""

    # ------------------------------------------------------------------ #
    # Styles selon le thème (clair/sombre)
    # ------------------------------------------------------------------ #
    if theme == 'dark':
        bg_color = '#0f172a'
        card_bg = 'rgba(15, 23, 42, 0.78)'
        border_color = 'rgba(255,255,255,0.10)'
        text_color = '#f1f5f9'
        text_secondary = '#94a3b8'
        input_bg = 'rgba(15, 23, 42, 0.60)'
        badge_bg = 'rgba(51,65,85,0.70)'
        badge_color = '#94a3b8'
        btn_primary = 'linear-gradient(135deg, #16a34a 0%, #0d9488 100%)'
        btn_secondary = 'linear-gradient(135deg, #00d4ff 0%, #0084cc 100%)'
        active_tab_color = '#00d4ff'
        inactive_tab_color = '#94a3b8'
        inactive_tab_border = 'rgba(255,255,255,0.12)'
    else:
        bg_color = '#f0f4f8'
        card_bg = 'rgba(255, 255, 255, 0.82)'
        border_color = 'rgba(200,216,234,0.60)'
        text_color = '#0f1f35'
        text_secondary = '#4a6080'
        input_bg = 'rgba(248, 250, 252, 0.80)'
        badge_bg = 'rgba(226,232,240,0.80)'
        badge_color = '#64748b'
        btn_primary = 'linear-gradient(135deg, #16a34a 0%, #0d9488 100%)'
        btn_secondary = 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)'
        active_tab_color = '#0284c7'
        inactive_tab_color = '#64748b'
        inactive_tab_border = 'rgba(203,213,225,0.60)'

    CARD_STYLE = {
        'position': 'relative',
        'maxWidth': '480px',
        'width': '100%',
        'backgroundColor': card_bg,
        'backdropFilter': 'blur(18px)',
        'WebkitBackdropFilter': 'blur(18px)',
        'borderRadius': '24px',
        'padding': '32px',
        'border': f'1px solid {border_color}',
        'boxShadow': '0 24px 64px rgba(0,0,0,0.35), 0 0 0 1px rgba(255,255,255,0.06)',
        'transition': 'all 0.3s ease',
    }

    INPUT_STYLE = {
        'width': '100%',
        'backgroundColor': input_bg,
        'color': text_color,
        'border': f'1px solid {border_color}',
        'borderRadius': '10px',
        'padding': '13px 16px',
        'fontSize': '15px',
        'fontFamily': 'DM Sans, sans-serif',
        'outline': 'none',
        'boxSizing': 'border-box',
        'transition': 'all 0.2s ease',
        'height': '48px',
        'lineHeight': '1.4',
    }

    BUTTON_STYLE = {
        'width': '100%',
        'padding': '12px',
        'borderRadius': '10px',
        'border': 'none',
        'fontSize': '14px',
        'fontWeight': '700',
        'cursor': 'pointer',
        'fontFamily': 'DM Sans, sans-serif',
        'letterSpacing': '0.02em',
        'display': 'flex',
        'alignItems': 'center',
        'justifyContent': 'center',
        'gap': '8px',
        'transition': 'all 0.2s ease',
    }

    # ------------------------------------------------------------------ #
    # Badge "IndabaX 2026"
    # ------------------------------------------------------------------ #
    indabax_badge = html.Div(
        "Hackaton IndabaX Cmr 2026",
        style={
            'position': 'absolute',
            'top': '16px',
            'right': '16px',
            'backgroundColor': badge_bg,
            'color': badge_color,
            'fontSize': '10px',
            'fontWeight': '600',
            'padding': '3px 8px',
            'borderRadius': '99px',
            'letterSpacing': '0.04em',
        }
    )

    # ------------------------------------------------------------------ #
    # Logo + titre (centré)
    # ------------------------------------------------------------------ #
    logo_section = html.Div([
        html.Div([
            html.Img(
                src='/assets/AirEka.jpeg',
                style={
                    'width': '72px',
                    'height': '72px',
                    'borderRadius': '20px',
                    'objectFit': 'cover',
                    'border': '2px solid #166534',
                    'boxShadow': '0 0 20px rgba(22,163,74,0.30)',
                    'display': 'block',
                    'margin': '0 auto 16px auto',
                }
            ),
        ]),
        html.Div("AirEka Cameroun", style={
            'fontSize': '28px', 'fontWeight': '800', 'color': text_color,
            'letterSpacing': '-0.03em', 'textAlign': 'center',
        }),
        html.Div("Deepstats Consulting", style={
            'fontSize': '14px', 'fontWeight': '500', 'color': '#16a34a',
            'letterSpacing': '0.08em', 'textAlign': 'center', 'marginBottom': '8px',
        }),
        html.Div(
            "Surveillance qualité de l'air · 40 villes · 10 régions",
            style={'fontSize': '12px', 'color': text_secondary, 'textAlign': 'center', 'marginTop': '4px'}
        ),
    ], style={'marginBottom': '32px'})

    # ------------------------------------------------------------------ #
    # Onglets Connexion / Inscription
    # ------------------------------------------------------------------ #
    tabs = html.Div([
        html.Button(
            "Se connecter",
            id='login-tab-btn',
            n_clicks=0,
            style={
                'flex': '1', 'padding': '12px', 'background': 'transparent',
                'border': 'none', 'borderBottom': f'2px solid {active_tab_color}',
                'color': active_tab_color, 'fontWeight': '700', 'fontSize': '14px',
                'cursor': 'pointer', 'fontFamily': 'DM Sans, sans-serif',
                'transition': 'all 0.2s ease',
            }
        ),
        html.Button(
            "S'inscrire",
            id='signup-tab-btn',
            n_clicks=0,
            style={
                'flex': '1', 'padding': '12px', 'background': 'transparent',
                'border': 'none', 'borderBottom': f'2px solid {inactive_tab_border}',
                'color': inactive_tab_color, 'fontWeight': '700', 'fontSize': '14px',
                'cursor': 'pointer', 'fontFamily': 'DM Sans, sans-serif',
                'transition': 'all 0.2s ease',
            }
        ),
    ], style={'display': 'flex', 'marginBottom': '24px', 'borderBottom': f'1px solid {border_color}'})

    # ------------------------------------------------------------------ #
    # Formulaire de Connexion
    # ------------------------------------------------------------------ #
    login_form = html.Div(
        id='login-form',
        children=[
            html.Div([
                dcc.Input(
                    id='login-email',
                    type='email',
                    placeholder="Adresse email",
                    style=INPUT_STYLE,
                    autoComplete="off",
                )
            ], style={'marginBottom': '16px'}),

            html.Div([
                html.Div([
                    dcc.Input(
                        id='login-password',
                        type='password',
                        placeholder="Mot de passe",
                        style={**INPUT_STYLE, 'paddingRight': '44px'},
                        autoComplete="off",
                    ),
                    html.Button(
                        html.I(className="fas fa-eye", id='login-toggle-icon'),
                        id='login-toggle-btn',
                        n_clicks=0,
                        style={
                            'position': 'absolute', 'right': '12px', 'top': '50%',
                            'transform': 'translateY(-50%)', 'background': 'none',
                            'border': 'none', 'color': '#64748b', 'cursor': 'pointer',
                            'fontSize': '14px', 'padding': '0', 'display': 'flex', 'alignItems': 'center',
                        }
                    ),
                ], style={'position': 'relative'}),
            ], style={'marginBottom': '20px'}),

            html.Button(
                [html.I(className="fas fa-arrow-right-to-bracket"), html.Span("Se connecter", style={'marginLeft': '8px'})],
                id='btn-login-submit',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': btn_primary, 'color': '#ffffff'}
            ),

            # Spinner connexion
            html.Div([
                html.Div(className='ring-sm'),
                html.Span("Connexion en cours, veuillez patienter…", className='msg')
            ], id='login-loading-spinner',
               className='ae-loader-inline green',
               style={'display': 'none'}),

            html.Div(id='login-message', style={'marginTop': '12px', 'fontSize': '12px', 'textAlign': 'center', 'color': '#ef4444'}),
            html.Div(
                html.Button(
                    "Mot de passe oublié ?",
                    id='btn-open-forgot',
                    n_clicks=0,
                    style={
                        'background': 'none', 'border': 'none', 'color': '#00d4ff',
                        'cursor': 'pointer', 'fontSize': '12px', 'fontFamily': 'DM Sans, sans-serif',
                        'textDecoration': 'underline', 'padding': '0',
                    }
                ),
                id='forgot-link-wrapper',
                style={'display': 'none', 'textAlign': 'center', 'marginTop': '6px'},
            ),
        ]
    )

    # ------------------------------------------------------------------ #
    # Formulaire d'Inscription
    # ------------------------------------------------------------------ #
    signup_form = html.Div(
        id='signup-form',
        style={'display': 'none'},
        children=[
            html.Div([
                dcc.Input(
                    id='signup-name',
                    type='text',
                    placeholder="Nom complet",
                    style=INPUT_STYLE,
                    autoComplete="off",
                )
            ], style={'marginBottom': '16px'}),

            html.Div([
                dcc.Input(
                    id='signup-email',
                    type='email',
                    placeholder="Adresse email",
                    style=INPUT_STYLE,
                    autoComplete="off",
                )
            ], style={'marginBottom': '16px'}),

            html.Div([
                html.Div([
                    dcc.Input(
                        id='signup-password',
                        type='password',
                        placeholder="Mot de passe",
                        style={**INPUT_STYLE, 'paddingRight': '44px'},
                        autoComplete="off",
                    ),
                    html.Button(
                        html.I(className="fas fa-eye", id='signup-toggle-icon'),
                        id='signup-toggle-btn',
                        n_clicks=0,
                        style={
                            'position': 'absolute', 'right': '12px', 'top': '50%',
                            'transform': 'translateY(-50%)', 'background': 'none',
                            'border': 'none', 'color': '#64748b', 'cursor': 'pointer',
                            'fontSize': '14px', 'padding': '0', 'display': 'flex', 'alignItems': 'center',
                        }
                    ),
                ], style={'position': 'relative'}),
            ], style={'marginBottom': '16px'}),

            html.Div([
                html.Div([
                    dcc.Input(
                        id='signup-confirm-password',
                        type='password',
                        placeholder="Confirmer le mot de passe",
                        style={**INPUT_STYLE, 'paddingRight': '44px'},
                        autoComplete="off",
                    ),
                    html.Button(
                        html.I(className="fas fa-eye", id='signup-confirm-toggle-icon'),
                        id='signup-confirm-toggle-btn',
                        n_clicks=0,
                        style={
                            'position': 'absolute', 'right': '12px', 'top': '50%',
                            'transform': 'translateY(-50%)', 'background': 'none',
                            'border': 'none', 'color': '#64748b', 'cursor': 'pointer',
                            'fontSize': '14px', 'padding': '0', 'display': 'flex', 'alignItems': 'center',
                        }
                    ),
                ], style={'position': 'relative'}),
            ], style={'marginBottom': '20px'}),

            # Sélection du rôle
            html.Div([
                html.Label("Je suis :", style={'fontSize': '12px', 'color': text_secondary, 'marginBottom': '8px', 'display': 'block'}),
                html.Div([
                    html.Button(
                        [html.I(className="fas fa-person"), html.Span("Citoyen", style={'marginLeft': '8px'})],
                        id='role-citizen',
                        n_clicks=0,
                        style={
                            'flex': '1', 'padding': '10px', 'borderRadius': '8px',
                            'border': f'2px solid {border_color}', 'background': 'transparent',
                            'color': text_secondary, 'cursor': 'pointer', 'fontWeight': '600',
                            'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center',
                            'transition': 'all 0.2s ease'
                        }
                    ),
                    html.Button(
                        [html.I(className="fas fa-landmark"), html.Span("Décideur", style={'marginLeft': '8px'})],
                        id='role-decision',
                        n_clicks=0,
                        style={
                            'flex': '1', 'padding': '10px', 'borderRadius': '8px',
                            'border': f'2px solid {border_color}', 'background': 'transparent',
                            'color': text_secondary, 'cursor': 'pointer', 'fontWeight': '600',
                            'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center',
                            'transition': 'all 0.2s ease'
                        }
                    ),
                    html.Button(
                        [html.I(className="fas fa-flask"), html.Span("Chercheur", style={'marginLeft': '8px'})],
                        id='role-researcher',
                        n_clicks=0,
                        style={
                            'flex': '1', 'padding': '10px', 'borderRadius': '8px',
                            'border': f'2px solid {border_color}', 'background': 'transparent',
                            'color': text_secondary, 'cursor': 'pointer', 'fontWeight': '600',
                            'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center',
                            'transition': 'all 0.2s ease'
                        }
                    ),
                ], style={'display': 'flex', 'gap': '10px', 'marginBottom': '20px'}),
                html.Div(id='selected-role', style={'display': 'none'}),
            ]),

            # Sélection de la ville (pour citoyen)
            html.Div(
                id='city-selection',
                style={'display': 'none', 'marginBottom': '20px'},
                children=[
                    html.Label("Ma ville :", style={'fontSize': '12px', 'color': text_secondary, 'marginBottom': '8px', 'display': 'block'}),
                    dcc.Dropdown(
                        id='signup-city',
                        options=[],
                        placeholder="Sélectionnez votre ville",
                        className='ac-dropdown',
                        clearable=False,
                        style={'width': '100%'}
                    ),
                ]
            ),

            html.Button(
                [html.I(className="fas fa-user-plus"), html.Span("S'inscrire", style={'marginLeft': '8px'})],
                id='btn-signup-submit',
                n_clicks=0,
                disabled=False,
                style={**BUTTON_STYLE, 'background': btn_secondary, 'color': '#ffffff'}
            ),

            # Spinner inscription
            html.Div([
                html.Div(className='ring-sm'),
                html.Span("Inscription en cours, veuillez patienter…", className='msg')
            ], id='signup-loading-spinner',
               className='ae-loader-inline',
               style={'display': 'none'}),

            html.Div(id='signup-message',
                     style={'marginTop': '16px', 'fontSize': '12px', 'textAlign': 'center'}),
        ]
    )

    # ------------------------------------------------------------------ #
    # Forgot password — Étape 1 : saisie email
    # ------------------------------------------------------------------ #
    forgot_email_panel = html.Div(
        id='forgot-email-panel',
        style={'display': 'none'},
        children=[
            html.Div([
                html.I(className="fas fa-key", style={'fontSize': '28px', 'color': '#00d4ff', 'marginBottom': '12px'}),
                html.Div("Mot de passe oublié ?", style={
                    'fontSize': '20px', 'fontWeight': '700', 'color': text_color, 'marginBottom': '6px'
                }),
                html.Div("Entrez votre email pour recevoir un code de vérification.", style={
                    'fontSize': '13px', 'color': text_secondary, 'marginBottom': '20px'
                }),
            ], style={'textAlign': 'center'}),
            html.Div([
                dcc.Input(
                    id='forgot-email-input',
                    type='email',
                    placeholder="Adresse email",
                    style=INPUT_STYLE,
                    autoComplete="off",
                )
            ], style={'marginBottom': '16px'}),
            html.Button(
                [html.I(className="fas fa-paper-plane"), html.Span("Envoyer le code", style={'marginLeft': '8px'})],
                id='btn-forgot-send-code',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': btn_secondary, 'color': '#ffffff'}
            ),
            html.Div(id='forgot-email-message', style={'marginTop': '12px', 'fontSize': '12px', 'textAlign': 'center'}),
            html.Button(
                [html.I(className="fas fa-arrow-left"), html.Span("Retour à la connexion", style={'marginLeft': '8px'})],
                id='btn-forgot-back-login',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': 'transparent', 'color': text_secondary,
                       'border': f'1px solid {border_color}', 'marginTop': '10px'}
            ),
        ]
    )

    # ------------------------------------------------------------------ #
    # Forgot password — Étape 2 : saisie code
    # ------------------------------------------------------------------ #
    forgot_code_panel = html.Div(
        id='forgot-code-panel',
        style={'display': 'none'},
        children=[
            html.Div([
                html.I(className="fas fa-envelope-open-text", style={'fontSize': '28px', 'color': '#00d4ff', 'marginBottom': '12px'}),
                html.Div("Vérification", style={
                    'fontSize': '20px', 'fontWeight': '700', 'color': text_color, 'marginBottom': '6px'
                }),
                html.Div(id='forgot-code-hint', style={
                    'fontSize': '13px', 'color': text_secondary, 'marginBottom': '20px'
                }),
            ], style={'textAlign': 'center'}),
            html.Div([
                dcc.Input(
                    id='forgot-code-input',
                    type='text',
                    placeholder="Code à 6 chiffres",
                    maxLength=6,
                    style={**INPUT_STYLE, 'textAlign': 'center', 'letterSpacing': '0.3em', 'fontSize': '20px'},
                    autoComplete="off",
                )
            ], style={'marginBottom': '16px'}),
            html.Button(
                [html.I(className="fas fa-check"), html.Span("Vérifier le code", style={'marginLeft': '8px'})],
                id='btn-forgot-verify-code',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': btn_secondary, 'color': '#ffffff'}
            ),
            html.Div(id='forgot-code-message', style={'marginTop': '12px', 'fontSize': '12px', 'textAlign': 'center'}),
            html.Button(
                [html.I(className="fas fa-arrow-left"), html.Span("Retour", style={'marginLeft': '8px'})],
                id='btn-forgot-back-email',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': 'transparent', 'color': text_secondary,
                       'border': f'1px solid {border_color}', 'marginTop': '10px'}
            ),
        ]
    )

    # ------------------------------------------------------------------ #
    # Forgot password — Étape 3 : nouveau mot de passe
    # ------------------------------------------------------------------ #
    forgot_newpwd_panel = html.Div(
        id='forgot-newpwd-panel',
        style={'display': 'none'},
        children=[
            html.Div([
                html.I(className="fas fa-lock", style={'fontSize': '28px', 'color': '#16a34a', 'marginBottom': '12px'}),
                html.Div("Nouveau mot de passe", style={
                    'fontSize': '20px', 'fontWeight': '700', 'color': text_color, 'marginBottom': '6px'
                }),
                html.Div("Choisissez un nouveau mot de passe sécurisé.", style={
                    'fontSize': '13px', 'color': text_secondary, 'marginBottom': '20px'
                }),
            ], style={'textAlign': 'center'}),
            html.Div([
                dcc.Input(
                    id='forgot-newpwd-input',
                    type='password',
                    placeholder="Nouveau mot de passe",
                    style=INPUT_STYLE,
                    autoComplete="new-password",
                )
            ], style={'marginBottom': '12px'}),
            html.Div([
                dcc.Input(
                    id='forgot-confirmpwd-input',
                    type='password',
                    placeholder="Confirmer le mot de passe",
                    style=INPUT_STYLE,
                    autoComplete="new-password",
                )
            ], style={'marginBottom': '16px'}),
            html.Button(
                [html.I(className="fas fa-save"), html.Span("Enregistrer", style={'marginLeft': '8px'})],
                id='btn-forgot-save-pwd',
                n_clicks=0,
                style={**BUTTON_STYLE, 'background': btn_primary, 'color': '#ffffff'}
            ),
            html.Div(id='forgot-newpwd-message', style={'marginTop': '12px', 'fontSize': '12px', 'textAlign': 'center'}),
        ]
    )

    # Hidden store for reset flow state (email being reset)
    forgot_store = dcc.Store(id='forgot-reset-email', storage_type='memory')

    # ------------------------------------------------------------------ #
    # Assemblage final
    # ------------------------------------------------------------------ #
    card = html.Div([
        indabax_badge,
        logo_section,
        tabs,
        login_form,
        signup_form,
        forgot_email_panel,
        forgot_code_panel,
        forgot_newpwd_panel,
        forgot_store,
    ], style=CARD_STYLE)

    # ------------------------------------------------------------------ #
    # Carrousel de fond (Im1→Im6 + Im1 copie pour boucle fluide)
    # ------------------------------------------------------------------ #
    _slides_data = [
        {
            'img': '/assets/Im1.jpeg',
            'title': 'Bienvenue sur AirEka Cameroun',
            'sub': "La plateforme de surveillance de la qualité de l'air, en temps réel, pour 40 villes à travers tout le Cameroun.",
        },
        {
            'img': '/assets/Im2.jpeg',
            'title': '40 Villes · 10 Régions Sous Surveillance',
            'sub': "PM2.5, PM10, NO₂, SO₂, O₃ : des données précises et actualisées pour chaque ville camerounaise, chaque jour.",
        },
        {
            'img': '/assets/Im3.jpeg',
            'title': 'Protégez Votre Santé et Celle de Vos Proches',
            'sub': "Des alertes personnalisées selon la qualité de l'air de votre ville pour agir avant que la pollution ne nuise.",
        },
        {
            'img': '/assets/Im4.jpeg',
            'title': "Prédictions par Intelligence Artificielle",
            'sub': "Des prévisions AQI à 7 jours grâce au machine learning : anticipez les risques sanitaires et planifiez en conséquence.",
        },
        {
            'img': '/assets/Im5.jpeg',
            'title': "Outil d'Aide à la Décision pour les Décideurs",
            'sub': "Pour les autorités, chercheurs et médecins : une vision globale de la pollution au Cameroun avec analyses approfondies.",
        },
        {
            'img': '/assets/Im6.jpeg',
            'title': "AirEka : Pour un Cameroun à l'Air Plus Pur",
            'sub': "DeepStats Consulting · IndabaX Cameroun 2026 · Ensemble, construisons un avenir où chaque citoyen respire sainement.",
        },
    ]

    _slide_els = []
    for _s in _slides_data:
        _slide_els.append(
            html.Div([
                html.Div(className='login-slide-overlay'),
                html.Div([
                    html.Div(_s['title'], className='login-slide-title'),
                    html.Div(_s['sub'],   className='login-slide-subtitle'),
                ], className='login-slide-text'),
            ],
            className='login-carousel-slide',
            style={'backgroundImage': f"url('{_s['img']}')"})
        )
    # 7e slide = copie Im1 pour boucle parfaitement fluide
    _slide_els.append(
        html.Div([
            html.Div(className='login-slide-overlay'),
        ],
        className='login-carousel-slide',
        style={'backgroundImage': "url('/assets/Im1.jpeg')"})
    )

    carousel = html.Div(
        html.Div(_slide_els, className='login-carousel-strip'),
        className='login-bg-carousel'
    )

    return html.Div([
        carousel,
        html.Div([card], className='login-card-front'),
    ], id='login-wrapper', style={
        'minHeight': '100vh',
        'display': 'flex',
        'alignItems': 'center',
        'justifyContent': 'center',
        'padding': '24px',
        'fontFamily': 'DM Sans, sans-serif',
    })