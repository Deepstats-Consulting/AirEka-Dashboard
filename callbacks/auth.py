"""
AirEka -- Callbacks : authentification (login, signup, logout, roles).
"""
import dash
from dash import html, ctx, Input, Output, State
from datetime import datetime

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from utils.city import get_cities_data
from auth.db import (user_exists, create_user, authenticate_user,
                     store_reset_code, verify_reset_code, consume_reset_code,
                     update_password)

_SENDER_EMAIL    = "deepstats.contact@gmail.com"
_SENDER_PASSWORD = "eneg eeea ithx dzwj"


def _send_reset_code_email(recipient_email: str, code: str) -> bool:
    """Envoie un email avec le code de réinitialisation."""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = "AirEka : Code de vérification"
        msg['From']    = _SENDER_EMAIL
        msg['To']      = recipient_email

        html_body = f"""
        <div style="font-family:DM Sans,sans-serif;max-width:480px;margin:0 auto;background:#0f172a;
                    border-radius:16px;padding:32px;color:#f1f5f9;border:1px solid #334155;">
          <div style="text-align:center;margin-bottom:24px;">
            <div style="font-size:24px;font-weight:800;color:#f1f5f9;">AirEka Cameroun</div>
            <div style="font-size:12px;color:#16a34a;letter-spacing:0.08em;">Deepstats Consulting</div>
          </div>
          <p style="font-size:15px;color:#94a3b8;margin-bottom:20px;">
            Voici votre code de vérification pour réinitialiser votre mot de passe :
          </p>
          <div style="text-align:center;background:#1e293b;border-radius:12px;padding:24px;
                      margin-bottom:24px;border:1px solid #334155;">
            <div style="font-size:40px;font-weight:800;letter-spacing:0.4em;color:#00d4ff;">
              {code}
            </div>
          </div>
          <p style="font-size:12px;color:#64748b;">
            Ce code est valable <strong>15 minutes</strong>. Si vous n'avez pas fait cette demande, ignorez cet email.
          </p>
        </div>
        """

        msg.attach(MIMEText(html_body, 'html'))

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(_SENDER_EMAIL, _SENDER_PASSWORD)
            server.sendmail(_SENDER_EMAIL, recipient_email, msg.as_string())
        return True
    except Exception as e:
        print(f"[Auth] Erreur envoi email reset: {e}")
        return False


def register_auth_callbacks(app):
    _register(app)


def _register(app):

    # Désactive immédiatement le bouton login côté client pour éviter les doubles clics
    app.clientside_callback(
        """
        function(n) {
            return [true, {display: 'flex', alignItems: 'center',
                           justifyContent: 'center', marginTop: '10px'}];
        }
        """,
        [Output('btn-login-submit', 'disabled'),
         Output('login-loading-spinner', 'style')],
        Input('btn-login-submit', 'n_clicks'),
        prevent_initial_call=True
    )

    @app.callback(
        [Output('login-form', 'style'),
         Output('signup-form', 'style'),
         Output('login-tab-btn', 'style'),
         Output('signup-tab-btn', 'style')],
        [Input('login-tab-btn', 'n_clicks'),
         Input('signup-tab-btn', 'n_clicks')],
        prevent_initial_call=True
    )
    def toggle_auth_tabs(n_login, n_signup):
        triggered = ctx.triggered_id

        login_style = {'display': 'block'}
        signup_style = {'display': 'none'}
        login_btn_style = {
            'flex': '1', 'padding': '12px', 'background': 'transparent',
            'border': 'none', 'borderBottom': '2px solid #00d4ff',
            'color': '#00d4ff', 'fontWeight': '700', 'fontSize': '14px',
            'cursor': 'pointer', 'fontFamily': 'DM Sans, sans-serif'
        }
        signup_btn_style = {
            'flex': '1', 'padding': '12px', 'background': 'transparent',
            'border': 'none', 'borderBottom': '2px solid #334155',
            'color': '#94a3b8', 'fontWeight': '700', 'fontSize': '14px',
            'cursor': 'pointer', 'fontFamily': 'DM Sans, sans-serif'
        }

        if triggered == 'signup-tab-btn':
            login_style = {'display': 'none'}
            signup_style = {'display': 'block'}
            login_btn_style = {**login_btn_style, 'borderBottom': '2px solid #334155', 'color': '#94a3b8'}
            signup_btn_style = {**signup_btn_style, 'borderBottom': '2px solid #00d4ff', 'color': '#00d4ff'}

        return login_style, signup_style, login_btn_style, signup_btn_style


    # Callback pour l'œil (connexion)


    @app.callback(
        [Output('login-password', 'type'),
         Output('login-toggle-icon', 'className')],
        Input('login-toggle-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_login_password(n_clicks):
        if n_clicks and n_clicks % 2 == 1:
            return 'text', 'fas fa-eye-slash'
        return 'password', 'fas fa-eye'


    # Callback pour l'œil (inscription - mot de passe)


    @app.callback(
        [Output('signup-password', 'type'),
         Output('signup-toggle-icon', 'className')],
        Input('signup-toggle-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_signup_password(n_clicks):
        if n_clicks and n_clicks % 2 == 1:
            return 'text', 'fas fa-eye-slash'
        return 'password', 'fas fa-eye'


    # Callback pour l'œil (inscription - confirmation)


    @app.callback(
        [Output('signup-confirm-password', 'type'),
         Output('signup-confirm-toggle-icon', 'className')],
        Input('signup-confirm-toggle-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_signup_confirm_password(n_clicks):
        if n_clicks and n_clicks % 2 == 1:
            return 'text', 'fas fa-eye-slash'
        return 'password', 'fas fa-eye'


    # Callback pour la sélection du rôle (afficher/cacher la ville)


    @app.callback(
        [Output('role-citizen', 'style'),
         Output('role-decision', 'style'),
         Output('role-researcher', 'style'),
         Output('selected-role', 'children'),
         Output('city-selection', 'style')],
        [Input('role-citizen', 'n_clicks'),
         Input('role-decision', 'n_clicks'),
         Input('role-researcher', 'n_clicks')],
        prevent_initial_call=True
    )
    def select_role(n_citizen, n_decision, n_researcher):
        triggered = ctx.triggered_id
        base_style = {
            'flex': '1', 'padding': '10px', 'borderRadius': '8px',
            'border': '2px solid #334155', 'background': 'transparent',
            'color': '#94a3b8', 'cursor': 'pointer', 'fontWeight': '600',
            'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center',
            'transition': 'all 0.2s ease'
        }
        active_style = {**base_style, 'borderColor': '#00d4ff', 'color': '#00d4ff', 'background': 'rgba(0,212,255,0.1)'}

        citizen_style = base_style
        decision_style = base_style
        researcher_style = base_style
        selected_role = ''
        city_style = {'display': 'none'}

        if triggered == 'role-citizen':
            citizen_style = active_style
            selected_role = 'citizen'
            city_style = {'display': 'block', 'marginBottom': '20px'}
        elif triggered == 'role-decision':
            decision_style = active_style
            selected_role = 'decision'
        elif triggered == 'role-researcher':
            researcher_style = active_style
            selected_role = 'researcher'

        return citizen_style, decision_style, researcher_style, selected_role, city_style


    # Callback pour charger les villes dans le dropdown d'inscription


    @app.callback(
        Output('signup-city', 'options'),
        Input('signup-city', 'id')
    )
    def load_cities(_):
        CITIES_DATA = get_cities_data()
        return [{'label': c['city'], 'value': c['city']} for c in CITIES_DATA]


    # Callback pour l'inscription (waiter + vérif email + désactivation bouton)


    @app.callback(
        [Output('signup-message', 'children'),
         Output('btn-signup-submit', 'disabled'),
         Output('btn-signup-submit', 'style'),
         Output('signup-loading-spinner', 'style')],
        Input('btn-signup-submit', 'n_clicks'),
        [State('signup-name', 'value'),
         State('signup-email', 'value'),
         State('signup-password', 'value'),
         State('signup-confirm-password', 'value'),
         State('selected-role', 'children'),
         State('signup-city', 'value')],
        prevent_initial_call=True
    )
    def handle_signup(n_clicks, name, email, password, confirm_password, role, city):
        _btn_base = {
            'width': '100%', 'padding': '12px', 'borderRadius': '10px',
            'border': 'none', 'fontSize': '14px', 'fontWeight': '700',
            'cursor': 'pointer', 'fontFamily': 'DM Sans, sans-serif',
            'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center',
            'gap': '8px', 'transition': 'all 0.2s ease',
            'background': 'linear-gradient(135deg, #00d4ff 0%, #0084cc 100%)',
            'color': '#ffffff',
        }
        _btn_disabled = {**_btn_base, 'opacity': '0.5', 'cursor': 'not-allowed'}
        _spinner_hide = {'display': 'none'}
        _spinner_show = {'display': 'flex', 'alignItems': 'center',
                         'justifyContent': 'center', 'marginTop': '10px'}

        def _err(msg):
            el = html.Div([html.I(className="fas fa-exclamation-circle",
                                   style={'marginRight': '6px'}), msg],
                           style={'color': '#ef4444'})
            return el, False, _btn_base, _spinner_hide

        if not n_clicks:
            return '', False, _btn_base, _spinner_hide

        if not name or not email or not password:
            return _err("Veuillez remplir tous les champs obligatoires")

        # ── Vérification email déjà utilisé ───────────────────────────────
        if user_exists(email):
            return _err(f"L'adresse {email} est déjà associée à un compte. "
                        "Connectez-vous ou utilisez un autre email.")

        if password != confirm_password:
            return _err("Les mots de passe ne correspondent pas")

        if len(password) < 4:
            return _err("Le mot de passe doit contenir au moins 4 caractères")

        if not role:
            return _err("Veuillez sélectionner un rôle")

        if role == 'citizen' and not city:
            return _err("Veuillez sélectionner votre ville")

        # Récupérer la région de la ville
        CITIES_DATA = get_cities_data()
        city_data = next((c for c in CITIES_DATA if c['city'] == city), None)
        region = city_data['region'] if city_data else None

        result = create_user(name, email, password, role, city, region)

        if result['success']:
            # ── Email de bienvenue (personnalisé par rôle) ────────────────
            try:
                from services.email_scheduler import SENDER_EMAIL, SENDER_APP_PASSWORD, SENDER_DISPLAY, _logo_img_tag
                import smtplib
                from email.mime.multipart import MIMEMultipart
                from email.mime.text import MIMEText

                now_str      = datetime.now().strftime("%d/%m/%Y à %H:%M")
                city_display = city or "Cameroun"
                logo         = _logo_img_tag(42)

                # ── Configuration par rôle ──────────────────────────────
                ROLE_CFG = {
                    "citizen": {
                        "label":   "Citoyen",
                        "color":   "#00d4ff",
                        "icon":    "fa-person",
                        "subject": "Bienvenue sur AirEka : Votre espace citoyen est prêt !",
                        "tagline": "Surveillez la qualité de l'air dans votre ville, chaque jour.",
                        "features": [
                            ("#16a34a", "fa-map-location-dot",
                             "Qualité de l'air en temps réel",
                             f"Consultez les niveaux AQI, PM2.5 et polluants à <strong>{city_display}</strong> en direct."),
                            ("#0ea5e9", "fa-bell",
                             "Alertes email automatiques",
                             "Activez vos alertes personnalisées dans l'onglet <strong>Alertes</strong>. "
                             "Choisissez l'heure et le seuil : les emails partent sans intervention manuelle."),
                            ("#ff9100", "fa-heart-pulse",
                             "Recommandations santé",
                             "Conseils adaptés à votre profil selon la qualité de l'air du jour."),
                            ("#a855f7", "fa-calendar-week",
                             "Prévisions 7 jours",
                             "Anticipez la qualité de l'air grâce aux modèles ML (R²=0.997)."),
                        ],
                        "alert_tip": True,
                    },
                    "decision": {
                        "label":   "Décideur",
                        "color":   "#facc15",
                        "icon":    "fa-landmark",
                        "subject": "Bienvenue sur AirEka : Votre tableau de bord décideur est prêt !",
                        "tagline": "Pilotez la qualité de l'air sur votre territoire avec des données fiables.",
                        "features": [
                            ("#facc15", "fa-chart-pie",
                             "Tableau de bord stratégique",
                             "KPIs nationaux, classement des régions, carte des zones à risque : tout en un coup d'œil."),
                            ("#ea580c", "fa-triangle-exclamation",
                             "Villes et régions prioritaires",
                             "Identifiez immédiatement les zones critiques (AQI > 150) nécessitant une action urgente."),
                            ("#0ea5e9", "fa-file-pdf",
                             "Rapport PDF premium",
                             "Téléchargez un rapport décisionnel complet avec logos, tableaux et recommandations."),
                            ("#16a34a", "fa-file-contract",
                             "Politiques publiques",
                             "Recommandations concrètes classées par niveau d'urgence pour votre territoire."),
                        ],
                        "alert_tip": False,
                    },
                    "researcher": {
                        "label":   "Chercheur",
                        "color":   "#a855f7",
                        "icon":    "fa-flask",
                        "subject": "Bienvenue sur AirEka : Votre espace recherche est prêt !",
                        "tagline": "Explorez les données, les modèles ML et les simulations AirEka.",
                        "features": [
                            ("#a855f7", "fa-brain",
                             "Modèles ML comparés",
                             "Random Forest (R²=0.967), XGBoost (R²=0.951), LSTM (R²=0.928) : métriques détaillées."),
                            ("#00d4ff", "fa-flask-vial",
                             "Simulation interactive",
                             "Modifiez PM2.5, température, trafic et observez l'impact sur l'AQI en temps réel."),
                            ("#ff9100", "fa-chart-bar",
                             "Statistiques avancées",
                             "Séries temporelles, corrélations, importance des variables (SHAP) sur 40 villes."),
                            ("#16a34a", "fa-code",
                             "Export & API",
                             "Téléchargez les données brutes et accédez à l'API pour vos propres analyses."),
                        ],
                        "alert_tip": False,
                    },
                }

                cfg          = ROLE_CFG.get(role or "citizen", ROLE_CFG["citizen"])
                role_color   = cfg["color"]
                role_label   = cfg["label"]
                subject      = cfg["subject"]
                tagline      = cfg["tagline"]
                features     = cfg["features"]
                alert_tip    = cfg["alert_tip"]

                # ── Construction des lignes de features ─────────────────
                feature_rows = ""
                for feat_color, feat_icon, feat_title, feat_desc in features:
                    feature_rows += f"""
                <tr>
                  <td style="padding:0 0 10px 0;">
                    <div style="background:#0f172a;border-radius:12px;padding:14px 16px;
                                border-left:4px solid {feat_color};">
                      <p style="margin:0 0 4px;color:{feat_color};font-size:12px;font-weight:700;">
                        <i class="fas {feat_icon}"></i>&nbsp;{feat_title}
                      </p>
                      <p style="margin:0;color:#94a3b8;font-size:12px;line-height:1.5;">
                        {feat_desc}
                      </p>
                    </div>
                  </td>
                </tr>"""

                # ── Section alerte (citoyen seulement) ──────────────────
                alert_section = ""
                if alert_tip:
                    alert_section = """
          <tr>
            <td style="padding:0 28px 20px;border-bottom:1px solid #334155;">
              <div style="background:#0ea5e915;border:1px solid #0ea5e940;
                          border-radius:12px;padding:16px;text-align:center;">
                <p style="color:#0ea5e9;font-size:12px;font-weight:700;margin:0 0 6px;">
                  <i class="fas fa-lightbulb"></i>&nbsp;Conseil : activez vos alertes dès maintenant
                </p>
                <p style="color:#94a3b8;font-size:11px;margin:0;line-height:1.5;">
                  Dans l'onglet <strong style="color:#f1f5f9;">Alertes</strong>, entrez votre email,
                  choisissez l'heure et cliquez <strong style="color:#f1f5f9;">Sauvegarder</strong>.
                  Vous recevrez un rapport automatique chaque jour, sans rien faire d'autre.
                </p>
              </div>
            </td>
          </tr>"""

                html_welcome = f"""<!DOCTYPE html>
    <html lang="fr">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width,initial-scale=1">
      <title>{subject}</title>
      <link rel="stylesheet"
            href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css"
            crossorigin="anonymous">
    </head>
    <body style="margin:0;padding:0;background:#0f172a;font-family:'Segoe UI',Arial,sans-serif;">
    <table width="100%" cellpadding="0" cellspacing="0"
           style="background:#0f172a;padding:32px 16px;">
      <tr><td align="center">
        <table width="600" cellpadding="0" cellspacing="0"
               style="background:#1e293b;border-radius:20px;overflow:hidden;
                      border:1px solid #334155;box-shadow:0 20px 60px rgba(0,0,0,.5);">

          <!-- EN-TÊTE -->
          <tr>
            <td style="background:linear-gradient(135deg,#0f172a,#1e293b);
                       padding:26px 28px;border-bottom:1px solid #334155;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td>{logo}</td>
                  <td style="text-align:right;color:#94a3b8;font-size:11px;">
                    <i class="fas fa-clock"></i>&nbsp;{now_str}
                  </td>
                </tr>
              </table>
              <h1 style="color:#f1f5f9;font-size:24px;font-weight:800;
                         margin:18px 0 6px;letter-spacing:-.02em;">
                <i class="fas fa-party-horn" style="color:{role_color};"></i>&nbsp;
                Bienvenue, {name}&nbsp;!
              </h1>
              <p style="color:#94a3b8;font-size:13px;margin:0;line-height:1.5;">
                {tagline}
              </p>
            </td>
          </tr>

          <!-- BADGE RÔLE + VILLE -->
          <tr>
            <td style="padding:24px 28px;text-align:center;border-bottom:1px solid #334155;">
              <div style="display:inline-block;background:{role_color}15;
                          border:1px solid {role_color}50;border-radius:14px;
                          padding:14px 32px;">
                <p style="color:#94a3b8;font-size:10px;font-weight:700;
                          text-transform:uppercase;letter-spacing:.12em;margin:0 0 6px;">
                  Votre profil
                </p>
                <p style="color:{role_color};font-size:20px;font-weight:800;margin:0 0 4px;">
                  <i class="fas {cfg['icon']}"></i>&nbsp;{role_label}
                </p>
                <p style="color:#94a3b8;font-size:12px;margin:0;">
                  <i class="fas fa-map-marker-alt"></i>&nbsp;{city_display}
                </p>
              </div>
            </td>
          </tr>

          <!-- FONCTIONNALITÉS -->
          <tr>
            <td style="padding:22px 28px;border-bottom:1px solid #334155;">
              <p style="color:#94a3b8;font-size:11px;font-weight:700;text-transform:uppercase;
                        letter-spacing:.08em;margin:0 0 16px;">
                <i class="fas fa-star" style="color:{role_color};"></i>&nbsp;Ce que vous pouvez faire
              </p>
              <table width="100%" cellpadding="0" cellspacing="0">
                {feature_rows}
              </table>
            </td>
          </tr>

          {alert_section}

          <!-- PIED DE PAGE -->
          <tr>
            <td style="background:#0f172a;padding:20px 28px;text-align:center;
                       border-top:1px solid #334155;">
              <p style="color:#475569;font-size:11px;margin:0 0 4px;">
                <i class="fas fa-shield-halved" style="color:#16a34a;"></i>&nbsp;
                Votre compte est sécurisé ·
                <strong style="color:#94a3b8;">AirEka · Deepstats Consulting</strong>
              </p>
              <p style="color:#334155;font-size:10px;margin:0;">
                IndabaX Cameroon 2026 · deepstats.contact@gmail.com
              </p>
            </td>
          </tr>

        </table>
      </td></tr>
    </table>
    </body>
    </html>"""

                if "xxxx" not in SENDER_APP_PASSWORD:
                    msg_mail = MIMEMultipart("alternative")
                    msg_mail["Subject"] = subject
                    msg_mail["From"]    = f"{SENDER_DISPLAY} <{SENDER_EMAIL}>"
                    msg_mail["To"]      = email
                    msg_mail.attach(MIMEText(html_welcome, "html", "utf-8"))
                    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as srv:
                        srv.starttls()
                        srv.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
                        srv.sendmail(SENDER_EMAIL, email, msg_mail.as_string())
                    print(f"[AirEka] ✓ Email de bienvenue ({role_label}) envoyé → {email}")
            except Exception as e:
                print(f"[AirEka] Email de bienvenue non envoyé ({e}) — inscription réussie quand même")

            return (html.Div([
                html.I(className="fas fa-check-circle", style={"marginRight": "6px"}),
                "Inscription réussie ! Un email de confirmation vous a été envoyé. "
                "Vous pouvez maintenant vous connecter."
            ], style={"color": "#00e676"}),
            True, _btn_disabled, _spinner_hide)
        else:
            return (html.Div([
                html.I(className="fas fa-exclamation-circle", style={"marginRight": "6px"}),
                result["error"]
            ], style={"color": "#ef4444"}),
            False, _btn_base, _spinner_hide)
    # Callback pour la connexion


    @app.callback(
        [Output('store-user', 'data'),
         Output('url', 'pathname', allow_duplicate=True),
         Output('login-message', 'children'),
         Output('forgot-link-wrapper', 'style'),
         Output('btn-login-submit', 'disabled', allow_duplicate=True),
         Output('login-loading-spinner', 'style', allow_duplicate=True)],
        Input('btn-login-submit', 'n_clicks'),
        [State('login-email', 'value'),
         State('login-password', 'value')],
        prevent_initial_call=True
    )
    def handle_login(n_clicks, email, password):
        _hide_link    = {'display': 'none',  'textAlign': 'center', 'marginTop': '6px'}
        _show_link    = {'display': 'block', 'textAlign': 'center', 'marginTop': '6px'}
        _spinner_hide = {'display': 'none'}
        _btn_enable   = False   # re-enable on error
        _btn_keep     = True    # keep disabled on success (redirect anyway)

        if not n_clicks:
            return dash.no_update, dash.no_update, '', _hide_link, False, _spinner_hide

        if not email or not password:
            return (dash.no_update, dash.no_update,
                    html.Div([html.I(className="fas fa-exclamation-circle",
                                     style={'marginRight': '6px'}),
                              "Veuillez entrer votre email et mot de passe"],
                             style={'color': '#ef4444'}),
                    _hide_link, _btn_enable, _spinner_hide)

        result = authenticate_user(email, password)

        if result['success']:
            user_obj = {
                'username': result['name'],
                'role': result['role'],
                'initials': result['name'][:2].upper(),
                'color': '#00d4ff' if result['role'] == 'citizen' else '#facc15' if result['role'] == 'decision' else '#a855f7',
                'icon': 'fa-person' if result['role'] == 'citizen' else 'fa-landmark' if result['role'] == 'decision' else 'fa-flask',
                'label_fr': 'Citoyen' if result['role'] == 'citizen' else 'Décideur' if result['role'] == 'decision' else 'Chercheur',
                'label_en': 'Citizen' if result['role'] == 'citizen' else 'Decision Maker' if result['role'] == 'decision' else 'Researcher',
                'city': result.get('city'),
                'region': result.get('region'),
                'email': result['email'],
                'name': result['name']
            }
            return user_obj, '/dashboard', '', _hide_link, _btn_keep, _spinner_hide
        else:
            return (dash.no_update, dash.no_update,
                    html.Div([html.I(className="fas fa-exclamation-circle",
                                     style={'marginRight': '6px'}),
                              result['error']],
                             style={'color': '#ef4444'}),
                    _show_link, _btn_enable, _spinner_hide)


    # ------------------------------------------------------------------ #
    # Forgot password — navigation entre panneaux
    # (re-active aussi le bouton du panneau que l'on affiche)
    # ------------------------------------------------------------------ #

    @app.callback(
        [Output('login-form',               'style', allow_duplicate=True),
         Output('forgot-email-panel',       'style'),
         Output('forgot-code-panel',        'style'),
         Output('forgot-newpwd-panel',      'style')],
        [Input('btn-open-forgot',      'n_clicks'),
         Input('btn-forgot-back-login','n_clicks'),
         Input('btn-forgot-back-email','n_clicks')],
        prevent_initial_call=True
    )
    def _nav_forgot(n_open, n_back_login, n_back_email):
        show = {'display': 'block'}
        hide = {'display': 'none'}
        tid  = ctx.triggered_id
        nu   = dash.no_update
        if tid == 'btn-open-forgot':
            return hide, show, hide, hide
        if tid == 'btn-forgot-back-login':
            return show, hide, hide, hide
        if tid == 'btn-forgot-back-email':
            return hide, show, hide, hide
        return nu, nu, nu, nu

    # ------------------------------------------------------------------ #
    # Forgot password — étape 1 : envoyer le code
    # ------------------------------------------------------------------ #

    @app.callback(
        [Output('forgot-email-panel',      'style', allow_duplicate=True),
         Output('forgot-code-panel',       'style', allow_duplicate=True),
         Output('forgot-email-message',    'children'),
         Output('forgot-code-hint',        'children'),
         Output('forgot-reset-email',      'data')],
        Input('btn-forgot-send-code', 'n_clicks'),
        State('forgot-email-input', 'value'),
        prevent_initial_call=True
    )
    def _send_code(n, email):
        if not n:
            return dash.no_update, dash.no_update, '', '', dash.no_update
        hide = {'display': 'none'}
        show = {'display': 'block'}
        if not email:
            return show, hide, html.Span("Veuillez entrer votre email.", style={'color': '#ef4444'}), '', dash.no_update

        if not user_exists(email):
            hint = f"Si un compte existe pour {email}, un code vous a été envoyé."
            return hide, show, '', hint, email

        code = store_reset_code(email)
        sent = _send_reset_code_email(email, code)
        hint = f"Un code à 6 chiffres a été envoyé à {email}. Vérifiez vos spams si nécessaire."
        if not sent:
            print(f"[Auth] Reset code for {email}: {code}")
        return hide, show, '', hint, email

    # ------------------------------------------------------------------ #
    # Forgot password — étape 2 : vérifier le code
    # ------------------------------------------------------------------ #

    @app.callback(
        [Output('forgot-code-panel',         'style', allow_duplicate=True),
         Output('forgot-newpwd-panel',       'style', allow_duplicate=True),
         Output('forgot-code-message',       'children')],
        Input('btn-forgot-verify-code', 'n_clicks'),
        [State('forgot-code-input',   'value'),
         State('forgot-reset-email',  'data')],
        prevent_initial_call=True
    )
    def _verify_code(n, code, email):
        if not n:
            return dash.no_update, dash.no_update, ''
        hide = {'display': 'none'}
        show = {'display': 'block'}
        if not code or not email:
            return show, hide, html.Span("Veuillez entrer le code reçu.", style={'color': '#ef4444'})
        if verify_reset_code(email, code.strip()):
            consume_reset_code(email, code.strip())
            return hide, show, ''
        return show, hide, html.Span("Code invalide ou expiré. Veuillez recommencer.", style={'color': '#ef4444'})

    # ------------------------------------------------------------------ #
    # Forgot password — étape 3 : enregistrer le nouveau mot de passe
    # ------------------------------------------------------------------ #

    @app.callback(
        [Output('forgot-newpwd-panel',      'style', allow_duplicate=True),
         Output('login-form',               'style', allow_duplicate=True),
         Output('forgot-newpwd-message',    'children'),
         Output('login-message',            'children', allow_duplicate=True)],
        Input('btn-forgot-save-pwd', 'n_clicks'),
        [State('forgot-newpwd-input',    'value'),
         State('forgot-confirmpwd-input','value'),
         State('forgot-reset-email',     'data')],
        prevent_initial_call=True
    )
    def _save_new_password(n, pwd, confirm, email):
        if not n:
            return dash.no_update, dash.no_update, '', dash.no_update
        show = {'display': 'block'}
        hide = {'display': 'none'}
        if not pwd or not confirm:
            return show, hide, html.Span("Veuillez remplir les deux champs.", style={'color': '#ef4444'}), dash.no_update
        if pwd != confirm:
            return show, hide, html.Span("Les mots de passe ne correspondent pas.", style={'color': '#ef4444'}), dash.no_update
        if len(pwd) < 6:
            return show, hide, html.Span("Le mot de passe doit contenir au moins 6 caractères.", style={'color': '#ef4444'}), dash.no_update
        if not email:
            return show, hide, html.Span("Session expirée, veuillez recommencer.", style={'color': '#ef4444'}), dash.no_update
        update_password(email, pwd)
        success_msg = html.Div([
            html.I(className="fas fa-check-circle", style={'marginRight': '6px'}),
            "Mot de passe mis à jour ! Vous pouvez maintenant vous connecter."
        ], style={'color': '#00e676'})
        return hide, show, '', success_msg

    @app.callback(
        [Output('store-user', 'data', allow_duplicate=True),
         Output('url', 'pathname', allow_duplicate=True)],  # ← Ajout allow_duplicate=True
        Input('btn-logout', 'n_clicks'),
        prevent_initial_call=True,
    )
    def handle_logout(n):
        if not n:
            return dash.no_update, dash.no_update
        return None, '/login'

    # Callback pour changer la langue — met à jour le store ET le contenu de page via Input store-lang


