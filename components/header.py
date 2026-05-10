"""
AirEka — App header (logo, nav tabs, user info, theme/lang/logout buttons).
"""

from dash import html
from datetime import datetime
from config import ROLE_TABS
from translations import t


def make_header(user, lang='fr'):
    role = user.get('role', 'citizen')
    color = user.get('color', '#00d4ff')
    tabs = ROLE_TABS.get(role, ROLE_TABS['citizen'])
    now = datetime.now()

    role_tab_color = {
        'citizen': ('var(--cyan-dim)', 'var(--citizen-color)'),
        'decision': ('rgba(250,204,21,0.08)', 'var(--decision-color)'),
        'researcher': ('rgba(168,85,247,0.10)', 'var(--researcher-color)'),
        'doctor': ('rgba(52,211,153,0.10)', 'var(--doctor-color)'),
    }
    tab_bg, tab_accent = role_tab_color.get(role, ('var(--cyan-dim)', 'var(--cyan)'))

    tab_btns = []
    for i, (tab_id, icon_cls, label_key) in enumerate(tabs):
        tab_btns.append(html.Button(
            [html.I(className=f"fas {icon_cls}", style={'fontSize': '12px'}),
             html.Span(t(label_key, lang), style={'marginLeft': '5px'}, **{'data-i18n': label_key})],
            id={'type': 'nav-tab', 'index': tab_id}, n_clicks=0,
            className='nav-tab-btn' + (' active' if i == 0 else ''),
            style={'--tab-color': tab_bg, '--tab-accent': tab_accent},
        ))

    return html.Div([
                # Logo
        html.Div([
            html.Div([
                # Logo AirEka
                html.Img(
                    src='/assets/AirEka.jpeg',
                    style={
                        'width': '36px',
                        'height': '36px',
                        'borderRadius': '10px',
                        'objectFit': 'cover',
                        'border': '1.5px solid rgba(0,230,118,0.4)',
                        'boxShadow': '0 0 12px rgba(0,230,118,0.2)',
                        'flexShrink': '0',
                    }
                ),
            ], style={'display': 'flex', 'alignItems': 'center'}),
            html.Div([
                html.Div([
                    html.Span(t('app_name', lang), className='logo-text'),
                    # Drapeau Cameroun après le nom
                    html.Img(
                        src='/assets/R.jpg',
                        style={
                            'width': '22px',
                            'height': '22px',
                            'borderRadius': '3px',
                            'marginLeft': '8px',
                            'objectFit': 'cover',
                            'border': '1px solid var(--border)',
                            'verticalAlign': 'middle'
                        }
                    ),
                ], style={'display': 'flex', 'alignItems': 'center'}),
                html.Div('Cameroun · IndabaX 2026', className='logo-sub')
            ])
        ], className='logo-wrap'),

        html.Div([html.Span(className='live-dot'), html.Span(t('live', lang), **{'data-i18n': 'live'})], className='live-badge'),
        html.Div(tab_btns, id='nav-tabs-bar'),
        html.Div([
            html.Div([html.I(className=f"fas {user.get('icon', 'fa-user')}", style={'fontSize': '11px'}),
                      html.Span(user.get('label_fr' if lang == 'fr' else 'label_en', 'Utilisateur'), style={'marginLeft': '5px'},
                                **{'data-i18n-fr': user.get('label_fr', ''), 'data-i18n-en': user.get('label_en', '')})],
                     className='role-badge', style={'color': color, 'borderColor': color + '40', 'background': color + '18'}),
            html.Div(user.get('initials', 'XX'), className='user-avatar', style={'color': color, 'borderColor': color, 'background': color + '18'}),
            html.Span(user.get('name', ''), style={'fontSize': '12px', 'fontWeight': '600', 'color': 'var(--text-primary)', 'whiteSpace': 'nowrap'}),
            html.Div(className='hdr-sep'),
            html.Button([html.I(className="fas fa-sun", id='theme-icon')], id='btn-theme', n_clicks=0, className='hdr-btn', title='Basculer thème'),
            html.Button('FR' if lang == 'fr' else 'EN', id='btn-lang', n_clicks=0, className='hdr-btn hdr-btn-text'),
            html.Div(className='hdr-sep'),
            html.Button([html.I(className="fas fa-right-from-bracket"), html.Span(t('logout', lang), style={'marginLeft':'5px'}, **{'data-i18n': 'logout'})], id='btn-logout', n_clicks=0, className='hdr-btn hdr-btn-logout'),
        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '8px', 'flexShrink': '0'}),
        html.Div(now.strftime('%d/%m/%Y  %H:%M WAT'), id='header-clock',
                 style={'fontSize': '11px', 'color': 'var(--text-muted)', 'whiteSpace': 'nowrap', 'flexShrink': '0', 'fontFamily': "'JetBrains Mono', monospace"}),
    ], id='app-header')
