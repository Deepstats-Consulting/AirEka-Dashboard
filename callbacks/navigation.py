"""
AirEka -- Callbacks : navigation (theme, langue, routing, tabs, filtres, refresh).
"""
print(">>>>> NAVIGATION.PY V2 CHARGE <<<<<")  # DEBUG TEMPORAIRE
import dash
from dash import html, dcc, ctx, ALL, Input, Output, State
import time
import threading

# ── Cache de rendu par (tab, ville, langue, thème, rôle, région) ─────────────
# Permet un retour instantané quand on revient sur un onglet déjà visité
# ou qu'on change de langue (la version EN/FR est déjà calculée).
_render_cache: dict = {}
_render_cache_refresh_ts = None
_render_cache_lock = threading.Lock()
_RENDER_CACHE_MAX = 30

from utils.city import get_cities_data
from components.filter_bar import make_filter_bar
from translations import t


def register_navigation_callbacks(app):
    _register(app)
    _prewarm_cache()


def _prewarm_cache():
    """Pré-rend les onglets par défaut en background pour que la 1ʳᵉ connexion soit instantanée."""
    def _worker():
        try:
            time.sleep(3)  # laisser le temps à l'app de finir son init
            from app import get_tab_content
            jobs = [
                ('today',     'citizen',    None,      'fr', 'dark'),
                ('today',     'citizen',    None,      'en', 'dark'),
                ('dashboard', 'decision',   'Yaoundé', 'fr', 'dark'),
                ('stats',     'researcher', 'Yaoundé', 'fr', 'dark'),
            ]
            for tab, role, city, lang, theme in jobs:
                key = (tab, city, lang, theme, role, 'all')
                with _render_cache_lock:
                    if key in _render_cache:
                        continue
                result = get_tab_content(tab, role, city, 'all', lang, theme, user={'role': role})
                with _render_cache_lock:
                    _render_cache[key] = result
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"[prewarm] {e}")

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


def _register(app):
    @app.callback(
        Output('store-theme', 'data', allow_duplicate=True),
        Input('btn-theme', 'n_clicks'),
        State('store-theme', 'data'),
        prevent_initial_call=True,
    )
    def toggle_theme(n, current_theme):
        if not n:
            return dash.no_update
        return 'light' if (current_theme or 'dark') == 'dark' else 'dark'

    # Callback pour les boutons 7j/30j


    @app.callback(
        Output('filter-bar-container', 'children'),
        Input('active-tab', 'data'),
        Input('store-lang', 'data'),
        State('store-user', 'data'),
        State('store-city', 'data'),
        State('store-region', 'data'),
    )
    def toggle_filter_bar(active_tab, lang, user, city, region):
        if not user or not active_tab:
            return html.Div()

        role = user.get('role', 'citizen')
        no_filter_tabs_all = ['about', 'my_city', 'today', 'alerts']

        if role == 'decision':
            return html.Div()

        if active_tab in no_filter_tabs_all:
            return html.Div()

        if role == 'researcher':
            no_filter_tabs = ['models', 'simulation', 'api', 'stats']
            if active_tab in no_filter_tabs:
                return html.Div()
            return make_filter_bar(region, city, lang)

        return make_filter_bar(region, city, lang)


    # Callbacks pour les sliders de simulation


    @app.callback(
        Output('page-content', 'children'),
        Input('url', 'pathname'),
        State('store-user', 'data'),
        State('store-lang', 'data'),
        State('store-theme', 'data'),
    )
    def render_page(pathname, user, lang, theme):
        print(f"[DEBUG] render_page fired: pathname={pathname!r}, user={bool(user)}")
        lang = lang or 'fr'
        theme = theme or 'dark'
        theme_to_apply = 'dark' if theme == 'dark' else 'light'

        from pages.login_page import create_login_layout

        # Validation minimale du user (session potentiellement corrompue)
        if not user or not isinstance(user, dict) or not user.get('role'):
            return create_login_layout(theme_to_apply)

        if pathname in (None, '/', '/login'):
            return create_login_layout(theme_to_apply)

        try:
            from app import make_dashboard
            return make_dashboard(user, lang)
        except Exception as e:
            print(f"[AirEka] Erreur make_dashboard: {e} — retour login")
            return create_login_layout(theme_to_apply)

    # Reset historique + messages au changement d'utilisateur (login/logout)


    @app.callback(
        Output('store-lang', 'data'),
        Input('btn-lang', 'n_clicks'),
        State('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def toggle_lang(n, cur):
        if not n:
            return dash.no_update
        # La traduction est entièrement gérée côté JS par _applyLang() via le
        # clientside callback sur store-lang — aucun re-render Python nécessaire.
        return 'en' if cur == 'fr' else 'fr'


    # ── Auto-refresh toutes les 5 minutes ────────────────────────────────────────


    @app.callback(
        Output('store-refresh-ts', 'data'),
        Input('auto-refresh', 'n_intervals'),
        prevent_initial_call=True,
    )
    def auto_refresh(n):
        # On invalide uniquement les entrées de données (cities, national) — pas les
        # prévisions, saisonnalité, modèles (stables) — pour éviter un re-chargement
        # massif qui bloquerait tous les callbacks suivants.
        from data.cache import cache_invalidate
        from utils.city import invalidate_cities_cache
        import time
        cache_invalidate(prefix='cities:')
        cache_invalidate(prefix='national:')
        invalidate_cities_cache()
        return int(time.time())


    @app.callback(
        Output('refresh-badge', 'children'),
        Input('auto-refresh', 'n_intervals'),
        Input('store-refresh-ts', 'data'),
        State('store-lang', 'data'),
        State('store-user', 'data'),
    )
    def update_refresh_badge(n_intervals, ts, lang, user):
        import time
        if not user:
            return ''
        lang = lang or 'fr'
        now = time.time()
        age_s = int(now - (ts or now))
        if age_s < 60:
            label = f"{'Updated' if lang=='en' else 'Actualisé'} {'just now' if lang=='en' else 'à l instant'}"
        else:
            mins = age_s // 60
            label = f"{'Updated' if lang=='en' else 'Actualisé'} {f'{mins} min ago' if lang=='en' else f'il y a {mins} min'}"
        return f"⟳ {label}"


    # Mise à jour du label du bouton langue + traductions [data-i18n]
    app.clientside_callback(
        """
        function(lang) {
            if (!lang) return window.dash_clientside.no_update;
            // 1. Synchroniser localStorage.aircam-lang AVANT que le MutationObserver
            //    ne lise l'ancienne valeur après un re-render Dash.
            try { localStorage.setItem('aircam-lang', lang); } catch(e) {}
            // 2. Appliquer les traductions sur tous les éléments data-i18n
            var tr = (window._aireka_i18n || {})[lang] || (window._aireka_i18n || {}).fr || {};
            document.querySelectorAll('[data-i18n]').forEach(function(el) {
                var k = el.getAttribute('data-i18n');
                if (tr[k] !== undefined) el.textContent = tr[k];
            });
            document.querySelectorAll('[data-i18n-fr]').forEach(function(el) {
                var v = el.getAttribute('data-i18n-' + lang) || el.getAttribute('data-i18n-fr');
                if (v) el.textContent = v;
            });
            // 3. Mettre à jour le label du bouton langue
            return lang === 'fr' ? 'EN' : 'FR';
        }
        """,
        Output('btn-lang', 'children'),
        Input('store-lang', 'data'),
    )

    # Applique data-theme sur <html> ET met à jour les tuiles Leaflet directement via JS.
    # Le composant map-tile-layer est dans du contenu dynamique donc on manipule le DOM
    # Leaflet directement pour éviter l'erreur "component not found".
    app.clientside_callback(
        """
        function(theme) {
            var t = theme || 'dark';
            document.documentElement.setAttribute('data-theme', t);
            var url = t === 'dark'
                ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
                : 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png';
            setTimeout(function() {
                document.querySelectorAll('.leaflet-container').forEach(function(el) {
                    var map = el._leaflet_map;
                    if (map) {
                        map.eachLayer(function(layer) {
                            if (layer._url !== undefined && layer.setUrl) {
                                layer.setUrl(url);
                            }
                        });
                    }
                });
            }, 80);
            return t;
        }
        """,
        Output('_theme-applied', 'data'),
        Input('store-theme', 'data'),
    )

    # Callback pour le rendu du contenu des onglets


    @app.callback(
        Output('tab-content', 'children'),
        Input('active-tab', 'data'),
        Input('store-city', 'data'),
        Input('store-refresh-ts', 'data'),
        Input('store-lang', 'data'),
        Input('store-theme', 'data'),
        State('store-user', 'data'),
        State('store-region', 'data'),
    )
    def render_tab(tab_id, city, _refresh, lang, theme, user, region):
        global _render_cache, _render_cache_refresh_ts
        from pages.overview_page import make_overview_fallback
        from app import get_tab_content

        if not user:
            return make_overview_fallback(city or 'Yaoundé', lang or 'fr', theme or 'dark')

        role = user.get('role', 'citizen')
        default_tabs = {'citizen': 'today', 'decision': 'dashboard', 'researcher': 'stats'}

        _citizen_tabs    = {'today', 'my_city', 'health', 'alerts', 'about'}
        _decision_tabs   = {'dashboard', 'analysis', 'policies', 'about'}
        _researcher_tabs = {'stats', 'models', 'simulation', 'api', 'about'}
        _valid = {'citizen': _citizen_tabs, 'decision': _decision_tabs, 'researcher': _researcher_tabs}

        if not tab_id or tab_id not in _valid.get(role, set()):
            tab_id = default_tabs.get(role, 'today')

        if tab_id == 'my_city':
            user_city = user.get('city')
            if user_city:
                city = user_city

        if tab_id == 'today' and role == 'citizen':
            city = None
            # Changer la ville ne change rien sur la vue nationale → pas de rebuild
            if ctx.triggered_id == 'store-city':
                return dash.no_update

        # ── Cache : invalider sur auto-refresh, retourner si déjà calculé ────
        with _render_cache_lock:
            if _refresh != _render_cache_refresh_ts:
                _render_cache.clear()
                _render_cache_refresh_ts = _refresh
            cache_key = (tab_id, city, lang or 'fr', theme or 'dark', role, region or 'all')
            if cache_key in _render_cache:
                return _render_cache[cache_key]

        result = get_tab_content(tab_id, role, city, region or 'all',
                                 lang or 'fr', theme or 'dark', user=user)

        with _render_cache_lock:
            if len(_render_cache) >= _RENDER_CACHE_MAX:
                del _render_cache[next(iter(_render_cache))]
            _render_cache[cache_key] = result

        return result


    # Callback pour le filtre région/ville


    @app.callback(
        Output('city-filter', 'options'),
        Output('city-filter', 'value'),
        Output('store-city', 'data'),
        Output('store-region', 'data'),
        Output('store-selected-city', 'data'),
        Input('region-filter', 'value'),
        Input('city-filter', 'value'),
        State('store-lang', 'data'),
        State('store-user', 'data'),
        prevent_initial_call=True,
    )
    def update_city_filter(region, city, lang, user):
        from utils.city import resolve_city as _resolve_city
        lang = lang or 'fr'
        cities_dyn = get_cities_data()
        if region == 'all':
            opts = [{'label': t('city_all', lang), 'value': 'all'}] + [
                {'label': c['city'], 'value': c['city']} for c in cities_dyn
            ]
        else:
            filtered = [c for c in cities_dyn if c['region'] == region]
            n_lbl = f"{len(filtered)} {'cities' if lang=='en' else 'villes'}"
            opts = [{'label': n_lbl, 'value': 'all'}] + [
                {'label': c['city'], 'value': c['city']} for c in filtered
            ]
        valid = [o['value'] for o in opts]
        new_city = city if city in valid else 'all'
        # Résolution de la ville sélectionnée (jamais 'all')
        user_city = (user or {}).get('city')
        resolved = _resolve_city(new_city, user_city, cities_dyn)
        return opts, new_city, new_city, region, resolved


    # update_content_on_filter supprimé : render_tab (Input store-city) couvre tous les
    # cas. Ce callback créait une race condition (double render) à chaque changement de
    # ville car les deux callbacks écrivaient sur tab-content simultanément.


    # ============= CALLBACKS POUR LA PAGE ALERTES =============


    @app.callback(
        Output('active-tab', 'data', allow_duplicate=True),
        Input({'type': 'nav-tab', 'index': ALL}, 'n_clicks'),
        prevent_initial_call=True,
    )
    def set_active_tab(clicks):
        """Met à jour l'onglet actif lorsqu'un bouton de navigation est cliqué."""
        if not any(clicks):
            return dash.no_update

        triggered_id = ctx.triggered_id
        if triggered_id and isinstance(triggered_id, dict):
            new_tab = triggered_id.get('index')
            return new_tab

        return dash.no_update

    # ════════════════════════════════════════════════════════════════
    # CALLBACK — Téléchargement CSV / JSON (Chercheur)
    # ════════════════════════════════════════════════════════════════


    @app.callback(
        Output('active-tab', 'data', allow_duplicate=True),
        Input('store-user', 'data'),
        prevent_initial_call=True,
    )
    def init_active_tab_on_login(user):
        """Initialise l'onglet actif après connexion selon le rôle."""
        if not user:
            return dash.no_update

        role = user.get('role', 'citizen')
        default_tabs = {
            'citizen': 'today',
            'decision': 'dashboard',
            'researcher': 'stats',
        }
        default_tab = default_tabs.get(role, 'today')
        return default_tab


    # ── Nettoyage JS à la déconnexion ─────────────────────────────────────────
    # Efface _aircamActiveTab dès que store-user devient null (logout),
    # pour que le MutationObserver ne restaure pas l'onglet de l'ancienne session.
    app.clientside_callback(
        """
        function(user) {
            if (!user) {
                window._aircamActiveTab = null;
                try { localStorage.removeItem('aircam-active-tab'); } catch(e) {}
            }
            return window.dash_clientside.no_update;
        }
        """,
        Output('store-user', 'data', allow_duplicate=True),
        Input('store-user', 'data'),
        prevent_initial_call=True,
    )

    # ── Synchronisation JS : active-tab store → classe CSS .active ───────────
    # Garantit que le bon onglet est surligné après login, changement de rôle,
    # ou tout autre mise à jour Python du store active-tab.
    app.clientside_callback(
        """
        function(tab_id) {
            if (!tab_id) return window.dash_clientside.no_update;
            // Mettre à jour la variable JS et le localStorage
            window._aircamActiveTab = tab_id;
            try { localStorage.setItem('aircam-active-tab', tab_id); } catch(e) {}
            // Enlever 'active' sur tous les boutons
            document.querySelectorAll('.nav-tab-btn').forEach(function(btn) {
                btn.classList.remove('active');
            });
            // Appliquer 'active' sur le bon bouton
            document.querySelectorAll('.nav-tab-btn').forEach(function(btn) {
                try {
                    var id = btn.getAttribute('id') || '';
                    if (id.includes('"index":"' + tab_id + '"') ||
                        id.includes('"index": "' + tab_id + '"')) {
                        btn.classList.add('active');
                    }
                } catch(e) {}
            });
            return window.dash_clientside.no_update;
        }
        """,
        Output('active-tab', 'data', allow_duplicate=True),
        Input('active-tab', 'data'),
        prevent_initial_call=True,
    )

