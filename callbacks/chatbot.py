"""
AirEka -- Callbacks : chatbot IA flottant.
"""
import dash
from dash import html, ctx, Input, Output, State

from utils.city import get_cities_data


def register_chatbot_callbacks(app):
    _register(app)


def _register(app):
    @app.callback(
        Output('chatbot-history', 'data', allow_duplicate=True),
        Output('chatbot-messages', 'children', allow_duplicate=True),
        Input('store-user', 'data'),
        Input('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def reset_chat_on_user_change(user, lang):
        lang = lang or 'fr'
        uid = (user or {}).get('username', '')
        if lang == 'en':
            welcome_text = (f"Hello {uid}! " if uid else "Hello! ") + \
                           "I'm the AirEka assistant. Ask me anything about air quality, pollutants, health, or recommendations."
        else:
            welcome_text = (f"Bonjour {uid} ! " if uid else "Bonjour ! ") + \
                           "Je suis l'assistant AirEka. Posez-moi vos questions sur la qualité de l'air, les polluants, la santé ou les recommandations."
        welcome = _make_bot_bubble(welcome_text)
        return [{"_uid": uid}], [welcome]


    def _make_bot_bubble(text):
        return html.Div([
            html.Div([
                html.I(className="fas fa-robot", style={'color': '#7c3aed', 'fontSize': '10px', 'marginRight': '6px'}),
                html.Span("Assistant IA", style={'fontSize': '10px', 'color': 'var(--text-secondary)'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '4px'}),
            html.Div(text, style={
                'fontSize': '12px', 'padding': '10px 12px', 'whiteSpace': 'pre-wrap',
                'background': 'rgba(124,58,237,0.08)', 'border': '1px solid rgba(124,58,237,0.2)',
                'borderRadius': '12px', 'lineHeight': '1.6', 'maxWidth': '90%'
            })
        ], style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'flex-start', 'marginBottom': '8px'})


    # Callback pour masquer/afficher le chatbot selon la page (caché sur login)


    @app.callback(
        Output('chatbot-global', 'style'),
        Input('store-user', 'data'),
        Input('url', 'pathname'),
    )
    def toggle_chatbot_visibility(user, pathname):
        """Masquer le chatbot sur la page de login, l'afficher uniquement après connexion."""
        is_login = (not user) or (pathname in (None, '/', '/login'))
        if is_login:
            return {'display': 'none'}
        return {'display': 'block'}

    @app.callback(
        Output('pdf-fab', 'style'),
        Input('store-user', 'data'),
        Input('url', 'pathname'),
    )
    def toggle_pdf_fab_visibility(user, pathname):
        """Masquer le bouton PDF sur la page de login, l'afficher uniquement après connexion."""
        is_login = (not user) or (pathname in (None, '/', '/login'))
        base = {
            'position': 'fixed', 'bottom': '90px', 'left': '24px',
            'alignItems': 'center',
            'background': 'linear-gradient(135deg, #ff1744, #c62828)',
            'color': 'white', 'borderRadius': '48px',
            'padding': '12px 16px', 'zIndex': '1000',
            'boxShadow': '0 4px 16px rgba(255,23,68,0.4)',
            'textDecoration': 'none', 'fontFamily': 'Inter',
            'transition': 'box-shadow 0.2s, transform 0.2s',
        }
        if is_login:
            return {**base, 'display': 'none'}
        return {**base, 'display': 'flex'}


    @app.callback(
        Output('chatbot-panel', 'style'),
        Input('chatbot-fab', 'n_clicks'),
        State('chatbot-panel', 'style'),
        prevent_initial_call=True,
    )
    def toggle_chatbot(n, current_style):
        if not n:
            return dash.no_update
        if current_style and current_style.get('display') == 'none':
            return {
                'position': 'fixed', 'bottom': '90px', 'right': '24px',
                'width': '360px', 'maxWidth': 'calc(100vw - 48px)',
                'background': 'var(--bg-card)', 'borderRadius': '24px',
                'border': '1px solid var(--border)', 'boxShadow': 'var(--shadow-lg)',
                'zIndex': '1001', 'overflow': 'hidden', 'display': 'block',
                'backdropFilter': 'blur(8px)'
            }
        return {'display': 'none'}


    @app.callback(
        Output('chatbot-panel', 'style', allow_duplicate=True),
        Input('chatbot-close', 'n_clicks'),
        prevent_initial_call=True,
    )
    def close_chatbot(n):
        if n:
            return {'display': 'none'}
        return dash.no_update


    @app.callback(
        Output('chatbot-messages', 'children'),
        Output('chatbot-input', 'value'),
        Output('chatbot-history', 'data'),
        Input('chatbot-send', 'n_clicks'),
        Input('chatbot-input', 'n_submit'),
        State('chatbot-input', 'value'),
        State('store-city', 'data'),
        State('store-lang', 'data'),
        State('store-user', 'data'),
        State('active-tab', 'data'),
        State('chatbot-messages', 'children'),
        State('chatbot-history', 'data'),
        prevent_initial_call=True,
    )
    def send_message(n_clicks, n_submit, question, city, lang, user, active_tab, current_messages, history):
        CITIES_DATA = get_cities_data()
        if not question or not question.strip():
            return dash.no_update, dash.no_update, dash.no_update

        uid = (user or {}).get('username', '')
        role = (user or {}).get('role', 'citizen')
        history = history or []
        q = question.strip()

        # Reset si l'historique appartient à un autre utilisateur
        if history and history[0].get('_uid', '') != uid:
            history = [{"_uid": uid}]

        # Détection dynamique de ville dans la question
        import unicodedata as _uc
        city = city or 'Yaoundé'
        q_lower = q.lower()
        q_norm = _uc.normalize("NFD", q).encode("ascii", "ignore").decode().lower()
        detected = next(
            (c for c in CITIES_DATA
             if c['city'].lower() in q_lower or
             _uc.normalize("NFD", c['city']).encode("ascii", "ignore").decode().lower() in q_norm),
            None
        )
        city_data = detected or next((c for c in CITIES_DATA if c['city'] == city), CITIES_DATA[0] if CITIES_DATA else {})

        user_msg = html.Div([
            html.Div([
                html.I(className="fas fa-user", style={'color': '#00d4ff', 'fontSize': '10px', 'marginRight': '6px'}),
                html.Span("You" if lang == 'en' else "Vous", style={'fontSize': '10px', 'color': 'var(--text-secondary)'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '4px', 'justifyContent': 'flex-end'}),
            html.Div(q, style={
                'fontSize': '12px', 'padding': '10px 12px',
                'background': 'linear-gradient(135deg, #00d4ff20, #0084cc20)',
                'borderRadius': '12px', 'lineHeight': '1.5', 'maxWidth': '85%'
            })
        ], style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'flex-end', 'marginBottom': '8px'})

        try:
            from services.ai_commentary import ai_chatbot_response
            response = ai_chatbot_response(
                question=q,
                city=city_data.get('city', city),
                aqi=city_data.get('aqi', 0),
                pm25=city_data.get('pm25', 0),
                pm10=city_data.get('pm10', 0),
                no2=city_data.get('no2', 0),
                o3=city_data.get('o3', 0),
                so2=city_data.get('so2', 0),
                trend=city_data.get('trend', 0),
                region=city_data.get('region', ''),
                role=role,
                tab=active_tab or '',
                history=[h for h in history if '_uid' not in h],
                lang=lang or 'fr',
            ) or ("Sorry, I couldn't get a response. Please try again." if lang == 'en' else "Désolé, je n'ai pas pu obtenir une réponse. Réessayez.")
        except Exception:
            response = "Service temporarily unavailable." if lang == 'en' else "Service temporairement indisponible."

        # Mise à jour historique — on préserve l'entrée _uid en tête
        meta = [history[0]] if history and '_uid' in history[0] else [{"_uid": uid}]
        exchanges = [h for h in history if '_uid' not in h]
        exchanges = (exchanges + [{"role": "user", "content": q},
                                   {"role": "assistant", "content": response}])[-20:]
        history = meta + exchanges

        bot_msg = html.Div([
            html.Div([
                html.I(className="fas fa-robot", style={'color': '#7c3aed', 'fontSize': '10px', 'marginRight': '6px'}),
                html.Span("Assistant IA", style={'fontSize': '10px', 'color': 'var(--text-secondary)'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '4px'}),
            html.Div(response, style={
                'fontSize': '12px', 'padding': '10px 12px',
                'background': 'rgba(124,58,237,0.08)', 'border': '1px solid rgba(124,58,237,0.2)',
                'borderRadius': '12px', 'lineHeight': '1.6', 'maxWidth': '90%', 'whiteSpace': 'pre-wrap'
            })
        ], style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'flex-start', 'marginBottom': '8px'})

        msgs = list(current_messages or []) + [user_msg, bot_msg]
        return msgs, '', history


    # Callbacks pour la page Tendances & Comparaison (décideur)


