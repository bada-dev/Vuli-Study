"""
The page for editing everything

Project: VuliStudy
Author: BadaDev
ALL RIGHTS RESERVED
"""

import hmac
import html
import json
import os
import secrets
import time

from flask import (Response, abort, g, redirect, render_template_string, request,
                   session, url_for)

import economy
from db import ensure_economy_row, get_db, table_columns
from security import hash_password, password_problem

WEB_PASSWORD = os.environ.get('WEB_PASSWORD')
SECRET_KEY = os.environ.get('SECRET_KEY')

# Paths the browser gate must never intercept.
EXEMPT_PREFIXES = ('/api/', '/healthz', '/login', '/vt-', '/session-', '/focus-',
                   '/classify-productivity',
                   # The public Terms and Privacy pages. They have to open for
                   # anyone, logged in to the console or not — that is the point.
                   '/legal/')

# ---------------------------------------------------------------------------
# What may be edited, and within what bounds.
#
# A column not listed here cannot be written through this console at all, no
# matter what is posted. Passwords, tokens and device secrets are absent by
# design — there is no screen anywhere that can set them.
# ---------------------------------------------------------------------------
EDITABLE = {
    'users': {
        'pk': 'username',
        'columns': {
            'is_active':   ('int', 0, 1),
            'is_premium':  ('int', 0, 1),
            'is_banned':   ('int', 0, 1),
            'total_minutes': ('int', 0, economy.MAX_TOTAL_MINUTES),
            'streak':      ('int', 0, economy.MAX_STREAK),
            'reborns':     ('int', 0, economy.MAX_REBORNS),
            'character_width': ('int', 140, 420),
            'equipped_cosmetic': ('choice', economy.VALID_COSMETICS),
            'active_background': ('choice', economy.VALID_BACKGROUNDS),
        },
    },
    'economy': {
        'pk': 'username',
        'columns': {
            'coins':           ('int', 0, 10_000_000),
            'carrots':         ('int', 0, 100_000),
            'happiness':       ('int', 0, 100),
            'streak':          ('int', 0, economy.MAX_STREAK),
            'streak_freeze':   ('int', 0, 1),
            'has_book':        ('int', 0, 1),
            'is_dead':         ('int', 0, 1),
            'revivals':        ('int', 0, 100_000),
            'carrots_fed':     ('int', 0, 1_000_000),
            'reborns':         ('int', 0, economy.MAX_REBORNS),
            'longest_session': ('int', 0, economy.MAX_SESSION_MINUTES),
        },
    },
    'premium_codes': {
        'pk': 'code',
        'columns': {'redeemed': ('int', 0, 1)},
    },
    'chats': {
        'pk': 'id',
        'columns': {'name': ('text', 30)},
    },
    # Leaderboard placeholders. Every field is yours to set from the console --
    # that is the whole point of them. `enabled` is the switch: 0 and the row is
    # invisible to the app, so you can set one up before it ever shows.
    'ghost_users': {
        'pk': 'id',
        'columns': {
            'username':       ('text', 20),
            'weekly_minutes': ('int', 0, 10_080),
            'total_minutes':  ('int', 0, economy.MAX_TOTAL_MINUTES),
            'streak':         ('int', 0, economy.MAX_STREAK),
            'happiness':      ('int', 0, 100),
            'is_premium':     ('int', 0, 1),
            'enabled':        ('int', 0, 1),
            'equipped_cosmetic': ('choice', economy.VALID_COSMETICS),
            'active_background': ('choice', economy.VALID_BACKGROUNDS),
        },
    },
}

# Read-only views, for looking without touching.
VIEWABLE = ['users', 'economy', 'premium_codes', 'inbox', 'chats', 'chat_members',
            'chat_messages', 'friend_requests', 'daily_study', 'weekly_study',
            'manual_study', 'ghost_users',
            'focus_sessions', 'live_sessions', 'admin_audit', 'processed_events']

# Tables worth searching by person. Anything here gets a search box that filters
# on this column; everything else just lists.
SEARCH_COLUMN = {
    'users': 'username', 'economy': 'username', 'inbox': 'username',
    'daily_study': 'username', 'weekly_study': 'username',
    'manual_study': 'username', 'ghost_users': 'username',
    'focus_sessions': 'username', 'live_sessions': 'username',
    'chat_members': 'username', 'chat_messages': 'username',
    'premium_codes': 'code', 'admin_audit': 'target',
}


# ---------------------------------------------------------------------------
# Templates — one shared shell, kept intentionally plain.
# ---------------------------------------------------------------------------
SHELL = """
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VuliStudy Console</title>
<style>
 *{box-sizing:border-box}
 body{margin:0;font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
      background:#14171c;color:#dfe4ea}
 header{background:#1d2129;padding:12px 18px;border-bottom:1px solid #2c313a;
        display:flex;gap:16px;align-items:center;flex-wrap:wrap}
 header b{color:#f0c674;font-size:15px}
 nav a{color:#8ab4f8;text-decoration:none;margin-right:12px;font-size:12px}
 nav a:hover{text-decoration:underline}
 nav a.on{color:#f0c674;font-weight:700}
 main{padding:18px;max-width:100%;overflow-x:auto}
 table{border-collapse:collapse;width:100%;font-size:12px;white-space:nowrap}
 th,td{border:1px solid #2c313a;padding:5px 8px;text-align:left}
 th{background:#1d2129;color:#9aa4b2;position:sticky;top:0}
 tr:nth-child(even) td{background:#181b21}
 input,select{background:#0f1216;color:#dfe4ea;border:1px solid #333a45;
              border-radius:4px;padding:3px 6px;font:inherit;font-size:12px;width:100%}
 button{background:#2f7d4f;color:#fff;border:0;border-radius:5px;
        padding:6px 13px;font:inherit;font-weight:700;cursor:pointer}
 button.danger{background:#a33}
 .msg{padding:9px 12px;border-radius:6px;margin-bottom:14px;font-size:13px}
 .ok{background:#1d3a28;color:#8fe0ab;border:1px solid #2f7d4f}
 .err{background:#3a1d1d;color:#e08f8f;border:1px solid #a33}
 .hint{color:#7c8694;font-size:12px;margin-bottom:12px}
 form.inline{display:flex;gap:6px;align-items:center}
 .wrap{overflow-x:auto;border:1px solid #2c313a;border-radius:6px}
 .card{background:#1d2129;border:1px solid #2c313a;border-radius:8px;padding:14px;
       margin-bottom:14px}
 .card h3{margin:0 0 4px;font-size:13px;color:#f0c674}
 .card p{margin:0 0 10px;color:#7c8694;font-size:12px}
 .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
 .row input,.row select{width:auto;min-width:150px;flex:1}
 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px}
 textarea{background:#0f1216;color:#dfe4ea;border:1px solid #333a45;border-radius:4px;
          padding:6px;font:inherit;font-size:12px;width:100%;min-height:58px}
 .sg{border:1px solid #2c313a;border-radius:8px;padding:12px;margin-bottom:12px;
     background:#181b21}
 .sg .meta{color:#7c8694;font-size:11px;margin-bottom:6px}
 .sg .body{white-space:pre-wrap;margin-bottom:9px;font-size:13px}
 .tag{border-radius:4px;padding:1px 6px;font-size:11px;font-weight:700}
 .bug{background:#4a2222;color:#e08f8f} .idea{background:#22304a;color:#8ab4f8}
 .general{background:#1d3a28;color:#8fe0ab}
</style></head><body>
<header>
  <b>VuliStudy Console</b>
  <nav>
    <a href="{{ url_for('console_reports') }}"
       class="{{ 'on' if table == 'reports' else '' }}">reports</a>
    <a href="{{ url_for('console_complaints') }}"
       class="{{ 'on' if table == 'complaints' else '' }}">complaints</a>
    <a href="{{ url_for('console_suggestions') }}"
       class="{{ 'on' if table == 'suggestions' else '' }}">suggestions</a>
    <a href="{{ url_for('console_errors') }}"
       class="{{ 'on' if table == 'errors' else '' }}">errors</a>
    <a href="{{ url_for('console_ops') }}"
       class="{{ 'on' if table == 'ops' else '' }}">ops</a>
    {% for t in viewable %}
      <a href="{{ url_for('console_table', table=t) }}"
         class="{{ 'on' if t == table else '' }}">{{ t }}</a>
    {% endfor %}
  </nav>
  <form method="post" action="{{ url_for('console_logout') }}" style="margin-left:auto">
    <button class="danger">Log out</button>
  </form>
</header>
<main>{{ content|safe }}</main>
</body></html>
"""

LOGIN_PAGE = """
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VuliStudy</title>
<style>
 body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
      background:#14171c;color:#dfe4ea;font:14px ui-monospace,Menlo,Consolas,monospace}
 form{background:#1d2129;padding:30px;border-radius:10px;border:1px solid #2c313a;
      width:300px;text-align:center}
 h1{margin:0 0 6px;font-size:17px;color:#f0c674}
 p{margin:0 0 18px;color:#7c8694;font-size:12px}
 input{width:100%;padding:10px;margin-bottom:12px;background:#0f1216;color:#dfe4ea;
       border:1px solid #333a45;border-radius:6px;font:inherit}
 button{width:100%;padding:10px;background:#2f7d4f;color:#fff;border:0;
        border-radius:6px;font:inherit;font-weight:700;cursor:pointer}
 .err{color:#e08f8f;font-size:12px;margin-bottom:10px}
</style></head><body>
<form method="post">
  <h1>VuliStudy</h1>
  <p>Restricted console</p>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <input type="password" name="password" placeholder="Password" autofocus autocomplete="current-password">
  <button>Enter</button>
</form>
</body></html>
"""


def _looks_like_browser():
    """
    A person navigating, as opposed to a client calling an API.

    Browsers ask for HTML and submit forms; API clients send JSON. Getting this
    wrong is only a cosmetic issue (a redirect instead of a 404), so the test is
    kept simple and biased towards treating unknowns as non-browser.
    """
    if request.is_json or request.mimetype == 'application/json':
        return False
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return False
    if request.headers.get('X-Vuli-Token'):
        return False
    accept = request.headers.get('Accept', '')
    return 'text/html' in accept or accept in ('', '*/*')


def _esc(value):
    """Everything user-typed goes through here before it reaches the page.

    This stopped being optional the moment suggestions existed: their text is
    written by users and read here. Un-escaped, a suggestion containing a script
    tag would run with your console session — which is every admin power there
    is. The console is plain HTML by choice, so the escaping has to be explicit.
    """
    return html.escape('' if value is None else str(value), quote=True)


def _order_column(conn, table):
    """
    Newest-first ordering without SQLite's rowid, which Postgres doesn't have.
    Prefers a real id, then a timestamp, then falls back to the first column.
    """
    cols = table_columns(conn, table)
    for candidate in ('id', 'at', 'created_at', 'timestamp', 'processed_at',
                      'updated_at', 'last_seen', 'week_start', 'day'):
        if candidate in cols:
            return candidate
    return cols[0] if cols else 'username'


def _coerce(spec, raw):
    """Validate a submitted value against its column spec. Raises ValueError too annoying."""
    kind = spec[0]
    if kind == 'int':
        _, lo, hi = spec
        value = int(raw)
        if not (lo <= value <= hi):
            raise ValueError(f'must be between {lo} and {hi}')
        return value
    if kind == 'choice':
        allowed = spec[1]
        value = raw if raw != '' else None
        if value not in allowed:
            raise ValueError('not an allowed value')
        return value
    if kind == 'text':
        maxlen = spec[1]
        value = str(raw)
        if len(value) > maxlen:
            raise ValueError(f'longer than {maxlen} characters')
        return value
    raise ValueError('unsupported column')


def register(app):
    app.secret_key = SECRET_KEY or secrets.token_hex(32)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=True,
        PERMANENT_SESSION_LIFETIME=8 * 3600,
    )

    # -----------------------------------------------------------------------
    # The G A T E.
    # -----------------------------------------------------------------------
    @app.before_request
    def _gate():
        path = request.path
        if any(path.startswith(p) for p in EXEMPT_PREFIXES):
            return None
        if path == '/console/login' or path.startswith('/static/'):
            return None

        if not WEB_PASSWORD or not SECRET_KEY:
            # Fail closed. An unconfigured server must not be an open one.
            return Response(
                'HOW do you forget to set the variables g',
                status=503, mimetype='text/plain')

        if not _looks_like_browser():
            return Response(json.dumps({'success': False, 'error': 'not_found'}),
                            status=404, mimetype='application/json')

        if not session.get('web_ok'):
            return redirect(url_for('console_login', next=path))
        return None

    # -----------------------------------------------------------------------
    # login
    # -----------------------------------------------------------------------
    @app.route('/console/login', methods=['GET', 'POST'])
    def console_login():
        if not WEB_PASSWORD or not SECRET_KEY:
            return Response('This server is not configured.', status=503,
                            mimetype='text/plain')

        error = None
        if request.method == 'POST':
            conn = get_db()
            try:
                from security import rate_limit, client_ip
                if rate_limit(conn, f'weblogin:{client_ip()}', limit=8, window=900):
                    conn.commit()
                    error = 'Too many attempts. Wait 15 minutes.'
                elif hmac.compare_digest(request.form.get('password', ''), WEB_PASSWORD):
                    session.permanent = True
                    session['web_ok'] = True
                    session['since'] = int(time.time())
                    conn.commit()
                    nxt = request.args.get('next', '')
                    return redirect(nxt if nxt.startswith('/') else url_for('console_home'))
                else:
                    conn.commit()
                    error = 'Incorrect password.'
            finally:
                conn.close()

        return render_template_string(LOGIN_PAGE, error=error)

    @app.route('/console/logout', methods=['POST'])
    def console_logout():
        session.clear()
        return redirect(url_for('console_login'))

    # -----------------------------------------------------------------------
    # Long ables
    # -----------------------------------------------------------------------
    def _render(table, content):
        return render_template_string(SHELL, viewable=VIEWABLE, table=table,
                                      content=content)

    @app.route('/')
    def console_home():
        return redirect(url_for('console_table', table='users'))

    @app.route('/console/<table>', methods=['GET'])
    def console_table(table):
        if table not in VIEWABLE:
            abort(404)

        q = (request.args.get('q') or '').strip()
        search_col = SEARCH_COLUMN.get(table)

        conn = get_db()
        try:
            # Postgres has no rowid, so order by whatever this table actually
            # has: an id, else a timestamp, else its primary key.
            order = _order_column(conn, table)
            # The column name comes from SEARCH_COLUMN, never from the request;
            # the term itself is always a bound parameter.
            if q and search_col:
                rows = conn.execute(
                    f'SELECT * FROM "{table}" WHERE "{search_col}" ILIKE ?'
                    f' ORDER BY "{order}" DESC LIMIT 300', (f'%{q}%',)).fetchall()
            else:
                rows = conn.execute(
                    f'SELECT * FROM "{table}" ORDER BY "{order}" DESC LIMIT 300').fetchall()
            cols = list(rows[0].keys()) if rows else table_columns(conn, table)
        finally:
            conn.close()

        spec = EDITABLE.get(table)
        editable_cols = spec['columns'] if spec else {}
        pk = spec['pk'] if spec else None

        parts = []
        msg = request.args.get('msg')
        err = request.args.get('err')
        # These come off the query string, so they are attacker-controlled the
        # moment you click a link someone sends you. The ops page already
        # escaped them; this one did not, which made every /console/<table>
        # URL a reflected-XSS hole running with your console session.
        if msg:
            parts.append(f'<div class="msg ok">{_esc(msg)}</div>')
        if err:
            parts.append(f'<div class="msg err">{_esc(err)}</div>')

        if search_col:
            parts.append(
                f'<form class="inline" method="get" style="margin-bottom:12px">'
                f'<input name="q" value="{_esc(q)}" placeholder="search {search_col}…" '
                f'style="max-width:280px" autofocus><button>search</button>'
                + (f'<a href="?" style="color:#8ab4f8;font-size:12px">clear</a>' if q else '')
                + '</form>')

        if table == 'premium_codes':
            parts.append(
                '<div class="card"><h3>New / reset a premium code</h3>'
                '<p>An existing code is reset to unredeemed.</p>'
                f'<form class="row" method="post" action="{url_for("console_new_code")}">'
                '<input name="code" placeholder="CODE" maxlength="30" required>'
                '<button>create</button></form></div>')

        if spec:
            parts.append(
                f'<div class="hint">Editable columns in <b>{table}</b>: '
                f'{", ".join(editable_cols)}. Everything else is read-only. '
                'Changes are written straight to the live database.</div>')
        else:
            parts.append(f'<div class="hint"><b>{table}</b> is read-only.</div>')

        # Hide anything that could leak a credential, even though none of these
        # columns are editable.
        hidden = {'password_hash', 'device_secret', 'token', 'result_json', 'sites_json'}
        shown = [c for c in cols if c not in hidden]

        head = ''.join(f'<th>{c}</th>' for c in shown)
        if spec:
            head += '<th>save</th>'

        body_rows = []
        for row in rows:
            d = dict(row)
            cells = []
            key_value = d.get(pk) if pk else None
            for c in shown:
                if spec and c in editable_cols:
                    col_spec = editable_cols[c]
                    if col_spec[0] == 'choice':
                        opts = ''.join(
                            f'<option value="{_esc("" if o is None else o)}"'
                            f'{" selected" if d.get(c) == o else ""}>'
                            f'{_esc("(none)" if o is None else o)}</option>'
                            for o in col_spec[1])
                        cells.append(f'<td><select name="{_esc(c)}" '
                                     f'form="f_{_esc(key_value)}">{opts}</select></td>')
                    else:
                        # THE hole. This value is written by users -- a chat name
                        # is free text -- and it went into an HTML attribute with
                        # no escaping at all. A chat called
                        #     " autofocus onfocus=fetch(...) x="
                        # broke out of value="..." and ran with your console
                        # session, which is every admin power there is. The
                        # read-only cells below were escaped all along; only the
                        # editable ones were not.
                        cells.append(
                            f'<td><input name="{_esc(c)}" form="f_{_esc(key_value)}" '
                            f'value="{_esc("" if d.get(c) is None else d.get(c))}"></td>')
                else:
                    value = '' if d.get(c) is None else str(d.get(c))
                    if len(value) > 90:
                        value = value[:90] + '…'
                    cells.append(f'<td>{_esc(value)}</td>')

            if spec:
                cells.append(
                    f'<td><form id="f_{_esc(key_value)}" class="inline" method="post" '
                    f'action="{url_for("console_save", table=table)}">'
                    f'<input type="hidden" name="__pk" value="{_esc(key_value)}">'
                    f'<button>save</button></form></td>')
            body_rows.append('<tr>' + ''.join(cells) + '</tr>')

        parts.append(
            f'<div class="wrap"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body_rows)}</tbody></table></div>')

        if not rows:
            parts.append('<p class="hint">No rows yet.</p>')

        return _render(table, ''.join(parts))

    @app.route('/console/<table>/save', methods=['POST'])
    def console_save(table):
        spec = EDITABLE.get(table)
        if not spec:
            abort(404)

        pk_value = request.form.get('__pk')
        if not pk_value:
            return redirect(url_for('console_table', table=table, err='Missing row key.'))

        updates, problems = {}, []
        for col, col_spec in spec['columns'].items():
            if col not in request.form:
                continue
            try:
                updates[col] = _coerce(col_spec, request.form[col])
            except (ValueError, TypeError) as exc:
                problems.append(f'{col}: {exc}')

        if problems:
            return redirect(url_for('console_table', table=table,
                                    err='Rejected — ' + '; '.join(problems)))
        if not updates:
            return redirect(url_for('console_table', table=table, err='Nothing to change.'))

        # Column names come only from the whitelist above, never from the request.
        assignments = ', '.join(f'"{c}" = ?' for c in updates)
        params = list(updates.values()) + [pk_value]

        conn = get_db()
        try:
            conn.execute(
                f'UPDATE "{table}" SET {assignments} WHERE "{spec["pk"]}" = ?', params)
            conn.execute(
                'INSERT INTO admin_audit (actor, device_id, action, target, detail, ip, at)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('web-console', 'browser', f'edit:{table}', pk_value,
                 json.dumps(updates), request.remote_addr, int(time.time())))
            conn.commit()
        finally:
            conn.close()

        return redirect(url_for('console_table', table=table,
                                msg=f'Updated {pk_value}: ' +
                                    ', '.join(f'{k}={v}' for k, v in updates.items())))

    # -----------------------------------------------------------------------
    # Suggestions — read them, and reply straight back into the app
    # -----------------------------------------------------------------------
    @app.route('/console/suggestions', methods=['GET'])
    def console_suggestions():
        q = (request.args.get('q') or '').strip()
        conn = get_db()
        try:
            sql = 'SELECT * FROM suggestions'
            args = ()
            if q:
                sql += ' WHERE username ILIKE ? OR message ILIKE ?'
                args = (f'%{q}%', f'%{q}%')
            rows = conn.execute(sql + ' ORDER BY id DESC LIMIT 200', args).fetchall()
            undelivered = conn.execute(
                'SELECT COUNT(*) c FROM suggestions WHERE delivered=0').fetchone()['c']
        finally:
            conn.close()

        parts = []
        for key, cls in (('msg', 'ok'), ('err', 'err')):
            if request.args.get(key):
                parts.append(f'<div class="msg {cls}">{_esc(request.args[key])}</div>')
        if undelivered:
            parts.append(f'<div class="msg err">{undelivered} not yet delivered to '
                         'Discord. They retry on the next submission — check '
                         'SUGGEST_HOOK is set correctly.</div>')

        parts.append(
            f'<form class="inline" method="get" style="margin-bottom:12px">'
            f'<input name="q" value="{_esc(q)}" placeholder="search user or text…" '
            f'style="max-width:280px"><button>search</button></form>')

        for r in rows:
            kind = r['kind'] if r['kind'] in ('bug', 'idea', 'general') else 'general'
            when = time.strftime('%Y-%m-%d %H:%M', time.gmtime(r['created_at']))
            replied = f'<div class="meta">You replied: {_esc(r["reply"])}</div>' if r['reply'] else ''
            parts.append(
                f'<div class="sg">'
                f'<form method="post" action="{url_for("console_delete_suggestion")}" '
                f'style="float:right;margin:-4px -4px 0 8px">'
                f'<input type="hidden" name="id" value="{_esc(r["id"])}">'
                f'<button class="danger" title="Delete this suggestion" '
                f'style="padding:2px 9px;font-size:14px;line-height:1.2">&times;</button>'
                f'</form>'
                f'<div class="meta"><span class="tag {kind}">{kind}</span> '
                f'<b>{_esc(r["username"])}</b> · {when} UTC · v{_esc(r["version"])} '
                f'· Android {_esc(r["android"])} '
                f'· {"delivered" if r["delivered"] else "NOT delivered"}</div>'
                f'<div class="body">{_esc(r["message"])}</div>'
                f'<div class="meta">contact: {_esc(r["contact"]) or "none"}</div>'
                f'{replied}'
                f'<form method="post" action="{url_for("console_reply")}">'
                f'<input type="hidden" name="id" value="{_esc(r["id"])}">'
                f'<textarea name="body" placeholder="Reply to {_esc(r["username"])} — '
                f'shows in the app next time they open it"></textarea>'
                f'<div class="row" style="margin-top:6px"><button>send reply</button>'
                f'<a href="{url_for("console_table", table="users", q=r["username"])}" '
                f'style="color:#8ab4f8;font-size:12px">their account →</a></div>'
                f'</form></div>')

        if not rows:
            parts.append('<p class="hint">Nothing yet.</p>')
        return _render('suggestions', ''.join(parts))

    @app.route('/console/errors', methods=['GET'])
    def console_errors():
        """Crashes and errors from real phones, newest first.

        Grouped by message so one broken build reads as "this failed 340 times
        for 12 people" rather than 340 separate rows you have to scroll past.
        """
        conn = get_db()
        try:
            rows = conn.execute(
                '''SELECT message, source, MAX(stack) AS stack, MAX(fatal) AS fatal,
                          MAX(version) AS version, MAX(android) AS android,
                          COUNT(*) AS hits, COUNT(DISTINCT username) AS users,
                          MAX(created_at) AS last_at
                   FROM app_errors GROUP BY message, source
                   ORDER BY MAX(created_at) DESC LIMIT 200''').fetchall()
        finally:
            conn.close()

        parts = ['<form class="inline" method="post" '
                 f'action="{url_for("console_errors_clear")}" style="margin-bottom:12px">'
                 '<button>clear all</button></form>']
        for r in rows:
            when = time.strftime('%Y-%m-%d %H:%M', time.gmtime(r['last_at']))
            tag = 'err' if r['fatal'] else 'ok'
            parts.append(
                f'<div class="sg">'
                f'<div class="meta"><span class="tag {tag}">'
                f'{"CRASH" if r["fatal"] else "error"}</span> '
                f'{r["hits"]}× across {r["users"]} user(s) · last {when} UTC · '
                f'v{_esc(r["version"])} · Android {_esc(r["android"])}</div>'
                f'<div class="body">{_esc(r["message"])}</div>'
                f'<div class="meta">at {_esc(r["source"])}</div>'
                + (f'<pre style="white-space:pre-wrap;font-size:11px;opacity:.75">'
                   f'{_esc(r["stack"])}</pre>' if r['stack'] else '')
                + '</div>')
        if not rows:
            parts.append('<p class="hint">No errors reported. That is the good outcome.</p>')
        return _render('errors', ''.join(parts))

    @app.route('/console/errors/clear', methods=['POST'])
    def console_errors_clear():
        conn = get_db()
        try:
            conn.execute('DELETE FROM app_errors')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_errors'))

    # =======================================================================
    # Reports
    #
    # Everything shown here comes from the evidence copy taken when the report
    # was made, not from the live rows — so a message deleted by its author
    # after being reported is still here to judge.
    #
    # Telling the reporter is optional and always generic. They learn that it
    # was looked at and whether anything was done, never what was done to whom.
    # =======================================================================
    REPORT_ACTIONS = {
        'dismiss':        'No rule broken — dismiss',
        'actioned':       'Dealt with elsewhere — mark actioned',
        'delete_message': 'Delete the reported message',
        'remove_avatar':  "Remove the reported user's picture",
        'ban_user':       'Ban the reported user',
    }

    def _report_evidence_html(kind, ev):
        if kind == 'message':
            when = time.strftime('%Y-%m-%d %H:%M', time.gmtime(ev.get('sent_at') or 0))
            return (f'<div class="meta">in chat <b>{_esc(ev.get("chat"))}</b> · sent {when} UTC '
                    f'by <b>{_esc(ev.get("author"))}</b></div>'
                    f'<div class="body" style="border-left:3px solid #e08f8f;padding-left:8px">'
                    f'{_esc(ev.get("message"))}</div>')
        if kind == 'chat':
            lines = ''.join(
                f'<div><b>{_esc(m.get("username"))}</b>: {_esc(m.get("message"))}</div>'
                for m in (ev.get('last_messages') or []))
            return (f'<div class="meta">chat <b>{_esc(ev.get("chat"))}</b> · owner '
                    f'<b>{_esc(ev.get("owner"))}</b> · members: '
                    f'{_esc(", ".join(ev.get("members") or []))}</div>'
                    f'<details><summary>last {len(ev.get("last_messages") or [])} messages at the '
                    f'time of the report</summary><div class="body" style="font-size:12px">'
                    f'{lines or "(none)"}</div></details>')
        avatar = ev.get('avatar') or ''
        img = (f'<img src="{_esc(avatar)}" alt="" style="width:96px;height:96px;'
               f'border-radius:8px;object-fit:cover;display:block;margin:6px 0">'
               if avatar.startswith('data:image/') else '<div class="meta">no picture</div>')
        joined = time.strftime('%Y-%m-%d', time.gmtime(ev.get('joined') or 0))
        return f'<div class="meta">account <b>{_esc(ev.get("username"))}</b> · joined {joined}</div>{img}'

    @app.route('/console/reports', methods=['GET'])
    def console_reports():
        import main as main_mod     # see console_delete_user for why it is here
        status = request.args.get('status') or 'open'
        conn = get_db()
        try:
            if status == 'all':
                rows = conn.execute('SELECT * FROM reports ORDER BY id DESC LIMIT 200').fetchall()
            else:
                rows = conn.execute('SELECT * FROM reports WHERE status=? ORDER BY id DESC'
                                    ' LIMIT 200', (status,)).fetchall()
            counts = {r['status']: r['c'] for r in conn.execute(
                'SELECT status, COUNT(*) c FROM reports GROUP BY status').fetchall()}
        finally:
            conn.close()

        parts = []
        for key, cls in (('msg', 'ok'), ('err', 'err')):
            if request.args.get(key):
                parts.append(f'<div class="msg {cls}">{_esc(request.args[key])}</div>')
        tabs = ' · '.join(
            f'<a href="{url_for("console_reports", status=s)}" '
            f'style="color:{"#f0c674" if s == status else "#8ab4f8"}">{s} '
            f'({counts.get(s, 0) if s != "all" else sum(counts.values())})</a>'
            for s in ('open', 'actioned', 'dismissed', 'all'))
        parts.append(f'<p>{tabs}</p>')

        for r in rows:
            label, urgent = main_mod.REPORT_CATEGORIES.get(r['category'], (r['category'], False))
            when = time.strftime('%Y-%m-%d %H:%M', time.gmtime(r['created_at']))
            try:
                ev = json.loads(r['evidence'] or '{}')
            except ValueError:
                ev = {}
            options = ''.join(
                f'<option value="{k}">{_esc(v)}</option>' for k, v in REPORT_ACTIONS.items()
                if not (k == 'delete_message' and r['kind'] != 'message'))
            done = (f'<div class="meta">{_esc(r["status"])} · {_esc(r["outcome"])}</div>'
                    if r['status'] != 'open' else '')
            parts.append(
                f'<div class="sg">'
                f'<div class="meta"><span class="tag {"bug" if urgent else "idea"}">'
                f'{"URGENT · " if urgent else ""}{_esc(label)}</span> '
                f'#{r["id"]} · {_esc(r["kind"])} · {when} UTC · reported by '
                f'<b>{_esc(r["reporter"])}</b> · about <b>{_esc(r["target_user"])}</b></div>'
                f'{_report_evidence_html(r["kind"], ev)}'
                + (f'<div class="meta">reporter says: {_esc(r["details"])}</div>' if r['details'] else '')
                + done +
                (f'<form method="post" action="{url_for("console_report_act")}">'
                 f'<input type="hidden" name="id" value="{_esc(r["id"])}">'
                 f'<div class="row" style="margin-top:6px"><select name="action">{options}</select>'
                 f'<input name="outcome" placeholder="private note for the record (optional)"></div>'
                 f'<label class="meta" style="display:block;margin-top:6px">'
                 f'<input type="checkbox" name="tell" value="1" checked style="width:auto"> '
                 f'tell the reporter it was looked at (generic message, no details)</label>'
                 f'<div class="row" style="margin-top:6px"><button>apply</button>'
                 f'<a href="{url_for("console_table", table="users", q=r["target_user"] or "")}" '
                 f'style="color:#8ab4f8;font-size:12px">their account →</a></div></form>'
                 if r['status'] == 'open' else '')
                + '</div>')
        if not rows:
            parts.append('<p class="hint">Nothing here.</p>')
        return _render('reports', ''.join(parts))

    @app.route('/console/reports/act', methods=['POST'])
    def console_report_act():
        rid = (request.form.get('id') or '').strip()
        action = request.form.get('action') or ''
        outcome = (request.form.get('outcome') or '').strip()[:500]
        if action not in REPORT_ACTIONS:
            return redirect(url_for('console_reports', err='Pick an action.'))
        now = int(time.time())
        conn = get_db()
        try:
            r = conn.execute("SELECT * FROM reports WHERE id=? AND status='open'",
                             (rid,)).fetchone()
            if not r:
                return redirect(url_for('console_reports', err='No open report with that id.'))
            target = r['target_user']
            if action == 'delete_message' and r['message_id']:
                conn.execute('DELETE FROM chat_messages WHERE id=?', (r['message_id'],))
            elif action == 'remove_avatar' and target:
                conn.execute('UPDATE users SET avatar=NULL, avatar_updated=? WHERE username=?',
                             (now, target))
            elif action == 'ban_user' and target:
                conn.execute('UPDATE users SET is_banned=1 WHERE username=?', (target,))
                # Signed out everywhere, now. The ban is checked at login, so
                # without this they would carry on until their token expired.
                conn.execute('DELETE FROM sessions WHERE username=?', (target,))
            new_status = 'dismissed' if action == 'dismiss' else 'actioned'
            record = REPORT_ACTIONS[action] + (f' — {outcome}' if outcome else '')
            # Every other open report about the same message is the same report.
            if r['message_id']:
                conn.execute("UPDATE reports SET status=?, outcome=?, reviewed_at=?"
                             " WHERE message_id=? AND status='open'",
                             (new_status, record, now, r['message_id']))
            else:
                conn.execute('UPDATE reports SET status=?, outcome=?, reviewed_at=? WHERE id=?',
                             (new_status, record, now, r['id']))
            if request.form.get('tell'):
                text = (f'Thanks for your report (#{r["id"]}). I have looked at it and '
                        + ('taken action.' if new_status == 'actioned'
                           else 'it did not break the rules, so nothing was changed. '
                                'You can still block that person from their profile.'))
                conn.execute('INSERT INTO inbox (username, body, created_at) VALUES (?,?,?)',
                             (r['reporter'], text, now))
            _audit(conn, f'report_{action}', target, f'report #{r["id"]} {outcome}'[:200])
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_reports', msg=f'Report #{rid}: {REPORT_ACTIONS[action]}.'))

    # =======================================================================
    # Data protection complaints
    #
    # Acknowledged automatically when they arrive. What is left for you is
    # the part the law actually cares about: look into it, write down what
    # you did, and tell them the outcome. The outcome box sends to their
    # inbox; the notes box never leaves this page.
    # =======================================================================
    @app.route('/console/complaints', methods=['GET'])
    def console_complaints():
        import legal
        conn = get_db()
        try:
            rows = conn.execute("SELECT * FROM data_complaints ORDER BY"
                                " CASE WHEN status='open' THEN 0 ELSE 1 END, id DESC"
                                ' LIMIT 200').fetchall()
        finally:
            conn.close()
        now = int(time.time())
        parts = []
        for key, cls in (('msg', 'ok'), ('err', 'err')):
            if request.args.get(key):
                parts.append(f'<div class="msg {cls}">{_esc(request.args[key])}</div>')

        # Whether the Terms are live, and if not, exactly what is stopping them.
        st = legal.status()
        for name, title in (('terms', 'Terms of Use'), ('privacy', 'Privacy Notice')):
            s = st[name]
            if not s['present']:
                parts.append(f'<div class="msg err">{title}: file missing from legal/.</div>')
            elif s['published']:
                parts.append(f'<div class="msg ok">{title} version {_esc(s["version"])} is live '
                             f'and being shown at signup.</div>')
            else:
                parts.append(f'<div class="msg err">{title} is NOT live yet. Still to fill in: '
                             f'{_esc("; ".join(s["holes"]))}</div>')

        for r in rows:
            age = (now - r['created_at']) // 86400
            when = time.strftime('%Y-%m-%d %H:%M', time.gmtime(r['created_at']))
            is_open = r['status'] == 'open'
            parts.append(
                f'<div class="sg">'
                f'<div class="meta"><span class="tag {"bug" if is_open else "general"}">'
                f'DP-{r["id"]} · {_esc(r["status"])}</span> '
                f'<b>{_esc(r["username"])}</b> · {when} UTC · {age} day(s) ago · '
                f'acknowledged automatically</div>'
                f'<div class="body">{_esc(r["body"])}</div>'
                f'<div class="meta">contact: {_esc(r["contact"]) or "in-app inbox only"}</div>'
                + (f'<div class="meta">outcome sent: {_esc(r["outcome"])}</div>' if r['outcome'] else '')
                + f'<form method="post" action="{url_for("console_complaint_update")}">'
                f'<input type="hidden" name="id" value="{_esc(r["id"])}">'
                f'<textarea name="notes" placeholder="Private notes: what you checked, what you found">'
                f'{_esc(r["notes"])}</textarea>'
                + (f'<textarea name="outcome" placeholder="Outcome for {_esc(r["username"])} — '
                   f'sent to their inbox. Say what you found and what you did."></textarea>'
                   f'<label class="meta" style="display:block;margin-top:6px">'
                   f'<input type="checkbox" name="close" value="1" style="width:auto"> '
                   f'close it (send the outcome first)</label>' if is_open else '')
                + '<div class="row" style="margin-top:6px"><button>save</button></div></form></div>')
        if not rows:
            parts.append('<p class="hint">No data protection complaints.</p>')
        return _render('complaints', ''.join(parts))

    @app.route('/console/complaints/update', methods=['POST'])
    def console_complaint_update():
        import main as main_mod
        cid = (request.form.get('id') or '').strip()
        notes = (request.form.get('notes') or '').strip()[:4000]
        outcome = (request.form.get('outcome') or '').strip()[:1500]
        close = bool(request.form.get('close'))
        if close and not outcome:
            return redirect(url_for('console_complaints',
                                    err='Write the outcome before closing — they are owed one.'))
        now = int(time.time())
        conn = get_db()
        try:
            r = conn.execute('SELECT * FROM data_complaints WHERE id=?', (cid,)).fetchone()
            if not r:
                return redirect(url_for('console_complaints', err='No such complaint.'))
            conn.execute('UPDATE data_complaints SET notes=? WHERE id=?', (notes, cid))
            if outcome and r['username']:
                conn.execute('INSERT INTO inbox (username, body, created_at) VALUES (?,?,?)',
                             (r['username'],
                              f'About your data protection complaint DP-{r["id"]}: {outcome}\n\n'
                              'If you are not happy with this, you can complain to the '
                              f'Information Commissioner\'s Office: {main_mod.ICO_COMPLAINT_URL}',
                              now))
                conn.execute('UPDATE data_complaints SET outcome=? WHERE id=?', (outcome, cid))
            if close:
                conn.execute("UPDATE data_complaints SET status='closed', closed_at=? WHERE id=?",
                             (now, cid))
            _audit(conn, 'complaint_update', r['username'],
                   f'DP-{r["id"]}{" closed" if close else ""}')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_complaints', msg=f'DP-{cid} saved.'))

    @app.route('/console/ops/delete-user', methods=['POST'])
    def console_delete_user():
        """Delete anyone. Typed twice, because there is no undo behind it."""
        username = (request.form.get('username') or '').strip()
        confirm = (request.form.get('confirm') or '').strip()
        if username != confirm:
            return redirect(url_for('console_ops',
                                    err='The two names did not match. Nothing deleted.'))
        conn = get_db()
        try:
            if not conn.execute('SELECT 1 FROM users WHERE username=?',
                                (username,)).fetchone():
                return redirect(url_for('console_ops', err='No such user'))
            # Imported here, not at module scope: main.py imports adminsite at
            # the bottom of itself, so a top-level import would be circular. By
            # the time a request reaches this line main is fully loaded.
            import main as main_mod
            main_mod.purge_user(conn, username)
            conn.execute(
                'INSERT INTO admin_audit (actor, device_id, action, target, detail, ip, at)'
                ' VALUES (?,?,?,?,?,?,?)',
                (g.get('console_user', 'console'), 'console', 'delete_user',
                 username, 'full purge from the console',
                 request.remote_addr or '', int(time.time())))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops', msg=f'{username} deleted permanently.'))

    @app.route('/console/ops/reset-password', methods=['POST'])
    def console_reset_password():
        """Password reset, issued by you, by hand.

        There is no email on file for anyone, so this is the only reset route
        that can exist. The account facts are on the users page, so you can ask
        the person something only they would know before you do this.
        """
        username = (request.form.get('username') or '').strip()
        new_pw = request.form.get('password') or ''
        problem = password_problem(new_pw)
        if problem:
            return redirect(url_for('console_ops', err=problem))
        conn = get_db()
        try:
            row = conn.execute('SELECT 1 FROM users WHERE username=?',
                               (username,)).fetchone()
            if not row:
                return redirect(url_for('console_ops', err='No such user'))
            conn.execute('UPDATE users SET password_hash=? WHERE username=?',
                         (hash_password(new_pw), username))
            # Every existing session dies, so if someone else was in the
            # account, this is what removes them.
            conn.execute('DELETE FROM sessions WHERE username=?', (username,))
            conn.execute(
                'INSERT INTO admin_audit (actor, device_id, action, target, detail, ip, at)'
                ' VALUES (?,?,?,?,?,?,?)',
                (g.get('console_user', 'console'), 'console', 'reset_password',
                 username, 'password reset + all sessions revoked',
                 request.remote_addr or '', int(time.time())))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops',
                                msg=f'Password reset for {username}. '
                                    'They must log in again on every device.'))

    @app.route('/console/reply', methods=['POST'])
    def console_reply():
        sid = (request.form.get('id') or '').strip()
        text = (request.form.get('body') or '').strip()[:1000]
        if not text:
            return redirect(url_for('console_suggestions', err='Write something first.'))
        conn = get_db()
        try:
            row = conn.execute('SELECT username FROM suggestions WHERE id=?',
                               (sid,)).fetchone()
            if not row:
                return redirect(url_for('console_suggestions', err='No such suggestion.'))
            # The reply token is minted here and travels with the message. It is
            # what lets them answer exactly once without a second cooldown.
            conn.execute('INSERT INTO inbox (username, body, created_at, reply_token)'
                         ' VALUES (?,?,?,?)',
                         (row['username'], text, int(time.time()), secrets.token_hex(16)))
            conn.execute('UPDATE suggestions SET reply=? WHERE id=?', (text, sid))
            conn.execute(
                'INSERT INTO admin_audit (actor, device_id, action, target, detail, ip, at)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('web-console', 'browser', 'reply', row['username'], text[:200],
                 request.remote_addr, int(time.time())))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_suggestions',
                                msg=f'Reply queued for {row["username"]}.'))

    # =======================================================================
    # Messaging a user
    #
    # This reuses the inbox that console replies already ride on, so there is
    # no second delivery path to keep working. The row sits in `inbox` until
    # that account next opens the app; /api/v1/me carries it down on the very
    # next poll and the phone shows it as a dialog. Nothing is pushed, nothing
    # needs a notification token, and someone who never opens the app again
    # simply never sees it - which is the honest behaviour.
    #
    # A reply token is OPTIONAL here, unlike a suggestion reply. On a broadcast
    # you almost never want one: every reply pings Discord, so ticking it for
    # 200 people is asking to be flooded by your own feature.
    # =======================================================================
    MESSAGE_MAX = 1000
    BROADCAST_CAP = 2000

    @app.route('/console/ops/message', methods=['POST'])
    def console_message():
        to = (request.form.get('to') or '').strip()
        text = (request.form.get('body') or '').strip()[:MESSAGE_MAX]
        allow_reply = request.form.get('reply') == '1'
        if not text:
            return redirect(url_for('console_ops', err='Write something first.'))

        conn = get_db()
        try:
            if to:
                row = conn.execute('SELECT username FROM users WHERE username=?',
                                   (to,)).fetchone()
                if not row:
                    return redirect(url_for('console_ops',
                                            err=f'No account called {to}.'))
                targets = [row['username']]
            else:
                # Messaging everyone is one click away from messaging everyone
                # by accident, so it needs the box ticked as well.
                if request.form.get('confirm') != '1':
                    return redirect(url_for('console_ops',
                                            err='Tick the box to message everyone.'))
                rows = conn.execute(
                    'SELECT username FROM users WHERE is_active=1 AND is_banned=0'
                    ' ORDER BY username LIMIT ?', (BROADCAST_CAP,)).fetchall()
                targets = [r['username'] for r in rows]

            now = int(time.time())
            queued, skipped = 0, 0
            for username in targets:
                # Don't stack the same unread message twice. A double-clicked
                # form should not mean two identical dialogs on their phone.
                dupe = conn.execute(
                    'SELECT 1 FROM inbox WHERE username=? AND body=? AND seen_at=0',
                    (username, text)).fetchone()
                if dupe:
                    skipped += 1
                    continue
                conn.execute(
                    'INSERT INTO inbox (username, body, created_at, reply_token)'
                    ' VALUES (?,?,?,?)',
                    (username, text, now,
                     secrets.token_hex(16) if allow_reply else None))
                queued += 1

            _audit(conn, 'message', to or 'ALL', text[:200])
            conn.commit()
        finally:
            conn.close()

        who = to if to else f'{len(targets)} accounts'
        note = f'Queued for {who}.'
        if skipped:
            note += f' {skipped} already had it unread.'
        note += ' They see it next time they open the app.'
        return redirect(url_for('console_ops', msg=note))

    # =======================================================================
    # Leaderboard placeholders
    #
    # Two are created for you the first time you open this card. Everything
    # about them -- name, minutes, streak, whether they show at all -- is edited
    # on the ghost_users table page like any other row.
    #
    # They are not accounts. Nothing here writes to users, economy or any table
    # that pays out, so a placeholder cannot earn, be logged into, or be counted
    # against MAX_ACC.
    # =======================================================================
    GHOST_CAP = 10

    @app.route('/console/ops/ghost/add', methods=['POST'])
    def console_ghost_add():
        name = (request.form.get('username') or '').strip()[:20]
        if not name:
            return redirect(url_for('console_ops', err='Give it a name first.'))
        conn = get_db()
        try:
            n = conn.execute('SELECT COUNT(*) c FROM ghost_users').fetchone()['c']
            if n >= GHOST_CAP:
                return redirect(url_for('console_ops',
                                        err=f'{GHOST_CAP} is plenty. Delete one first.'))
            clash = conn.execute('SELECT 1 FROM users WHERE username=?', (name,)).fetchone()
            if clash:
                return redirect(url_for('console_ops',
                                        err=f'{name} is a real account. Pick another name.'))
            conn.execute(
                'INSERT INTO ghost_users (username, enabled, updated_at) VALUES (?,0,?)',
                (name, int(time.time())))
            _audit(conn, 'ghost:add', name, '')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_table', table='ghost_users',
                                msg=f'{name} created, switched off. '
                                    f'Set its numbers, then set enabled to 1.'))

    @app.route('/console/ops/ghost/set', methods=['POST'])
    def console_ghost_set():
        """Weekly and all-time minutes for one placeholder, from the ops page.

        The ghost_users table page can edit every field; this exists because
        weekly minutes are the ones actually worth changing week to week, and
        going through the table page for that got old fast."""
        gid = (request.form.get('id') or '').strip()
        try:
            weekly = max(0, min(10_080, int(request.form.get('weekly') or 0)))
            total = max(0, min(economy.MAX_TOTAL_MINUTES,
                               int(request.form.get('total') or 0)))
        except (TypeError, ValueError):
            return redirect(url_for('console_ops', err='Minutes must be numbers.'))
        enabled = 1 if request.form.get('enabled') == '1' else 0

        conn = get_db()
        try:
            cur = conn.execute(
                'UPDATE ghost_users SET weekly_minutes=?, total_minutes=?,'
                ' enabled=?, updated_at=? WHERE id=?',
                (weekly, total, enabled, int(time.time()), gid))
            _audit(conn, 'ghost:set', gid, f'weekly={weekly} total={total} on={enabled}')
            conn.commit()
        finally:
            conn.close()
        if not cur.rowcount:
            return redirect(url_for('console_ops', err=f'No placeholder with id {gid}.'))
        return redirect(url_for('console_ops',
                                msg=f'Placeholder {gid}: {weekly}m this week, '
                                    f'{total}m all-time, '
                                    f'{"showing" if enabled else "hidden"}.'))

    @app.route('/console/ops/ghost/delete', methods=['POST'])
    def console_ghost_delete():
        gid = (request.form.get('id') or '').strip()
        conn = get_db()
        try:
            cur = conn.execute('DELETE FROM ghost_users WHERE id=?', (gid,))
            _audit(conn, 'ghost:delete', gid, '')
            conn.commit()
        finally:
            conn.close()
        if not cur.rowcount:
            return redirect(url_for('console_ops', err=f'No placeholder with id {gid}.'))
        return redirect(url_for('console_ops', msg=f'Placeholder {gid} deleted.'))

    @app.route('/console/suggestions/delete', methods=['POST'])
    def console_delete_suggestion():
        """Cross one off. Suggestions are the only thing here worth keeping by
        hand, so they are removed one at a time rather than swept by age."""
        sid = (request.form.get('id') or '').strip()
        conn = get_db()
        try:
            conn.execute('DELETE FROM suggestions WHERE id=?', (sid,))
            _audit(conn, 'delete-suggestion', sid, '')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_suggestions', msg=f'Suggestion {sid} deleted.'))

    # -----------------------------------------------------------------------
    # Ops — the switches that are not row edits
    # -----------------------------------------------------------------------
    @app.route('/console/ops', methods=['GET'])
    def console_ops():
        conn = get_db()
        try:
            row = conn.execute("SELECT value FROM settings WHERE key='lockdown'").fetchone()
            locked = bool(row and row['value'] == '1')
            total = conn.execute('SELECT COUNT(*) c FROM users').fetchone()['c']
            # Two placeholders are created the first time this page is opened,
            # both switched off, so there is something to edit rather than an
            # empty table and no way to add to it.
            try:
                ghost_n = conn.execute('SELECT COUNT(*) c FROM ghost_users').fetchone()['c']
                if ghost_n == 0:
                    now = int(time.time())
                    for name in ('Robyn', 'Sam'):
                        conn.execute('INSERT INTO ghost_users (username, enabled,'
                                     ' updated_at) VALUES (?,0,?)', (name, now))
                    conn.commit()
                    ghost_n = 2
                ghost_on = conn.execute(
                    'SELECT COUNT(*) c FROM ghost_users WHERE enabled=1').fetchone()['c']
                ghost_rows = conn.execute(
                    'SELECT id, username, weekly_minutes, total_minutes, enabled'
                    ' FROM ghost_users ORDER BY id').fetchall()
            except Exception:
                ghost_n = ghost_on = 0
                ghost_rows = []
        finally:
            conn.close()

        parts = []
        for key, cls in (('msg', 'ok'), ('err', 'err')):
            if request.args.get(key):
                parts.append(f'<div class="msg {cls}">{_esc(request.args[key])}</div>')

        cap = os.environ.get('MAX_ACC') or 'unset'
        parts.append(
            f'<div class="card"><h3>Signups</h3>'
            f'<p>{total} accounts. MAX_ACC is <b>{_esc(cap)}</b> (set in Render). '
            f'Lockdown is a manual override and beats the cap either way.</p>'
            f'<form class="row" method="post" action="{url_for("console_lockdown")}">'
            f'<input type="hidden" name="on" value="{0 if locked else 1}">'
            f'<button class="{"danger" if not locked else ""}">'
            f'{"Re-open signups" if locked else "Close signups now"}</button>'
            f'<span style="color:{"#e08f8f" if locked else "#8fe0ab"}">'
            f'currently {"CLOSED" if locked else "open"}</span></form></div>')

        parts.append('<div class="grid">')
        parts.append(
            f'<div class="card"><h3>Delete an account</h3>'
            f'<p><b>Permanent.</b> Wipes their economy, sessions, devices, chat '
            f'messages, friend requests, todos, study history, suggestions and '
            f'error reports. Chats they created stay up so other members keep '
            f'theirs. Type the username twice to confirm.</p>'
            f'<form method="post" action="{url_for("console_delete_user")}">'
            f'<div class="row"><input name="username" placeholder="username" required>'
            f'<input name="confirm" placeholder="type it again" required></div>'
            f'<div class="row" style="margin-top:8px"><button class="danger">'
            f'delete permanently</button></div></form></div>')
        parts.append(
            f'<div class="card"><h3>Reset a password</h3>'
            f'<p>Nobody has an email on file, so this is the only reset there is. '
            f'Check their streak and join date on the users page and ask them '
            f'something only they would know first. Every session is revoked, so '
            f'anyone already in the account is kicked out.</p>'
            f'<form method="post" action="{url_for("console_reset_password")}">'
            f'<div class="row"><input name="username" placeholder="username" required>'
            f'<input name="password" placeholder="new password" required></div>'
            f'<div class="row" style="margin-top:8px"><button class="danger">'
            f'reset password</button></div></form></div>')
        parts.append(
            f'<div class="card"><h3>Create an account</h3>'
            f'<p>Makes a real account that can be signed into. Ignores the cap.</p>'
            f'<form method="post" action="{url_for("console_create_user")}">'
            f'<div class="row"><input name="username" placeholder="username" required>'
            f'<input name="password" placeholder="password" required></div>'
            f'<div class="row" style="margin-top:8px"><button>create</button></div>'
            f'</form></div>')
        parts.append(
            f'<div class="card"><h3>Download a user\'s data</h3>'
            f'<p>Every row we hold for them, as JSON.</p>'
            f'<form class="row" method="get" action="{url_for("console_export")}">'
            f'<input name="username" placeholder="username" required>'
            f'<button>download</button></form></div>')
        parts.append(
            f'<div class="card"><h3>Move progress between accounts</h3>'
            f'<p>Copies the economy row and headline stats from one account to '
            f'another. The source is left untouched.</p>'
            f'<form method="post" action="{url_for("console_move")}">'
            f'<div class="row"><input name="src" placeholder="from username" required>'
            f'<input name="dst" placeholder="to username" required></div>'
            f'<div class="row" style="margin-top:8px">'
            f'<button class="danger">copy</button></div></form></div>')
        parts.append(
            f'<div class="card"><h3>Premium code</h3>'
            f'<p>Creates it, or resets an existing one to unredeemed.</p>'
            f'<form class="row" method="post" action="{url_for("console_new_code")}">'
            f'<input name="code" placeholder="CODE" maxlength="30" required>'
            f'<button>create / reset</button></form></div>')
        ghost_forms = []
        for gr in ghost_rows:
            ghost_forms.append(
                f'<form class="row" style="margin-top:8px;align-items:center;gap:6px" '
                f'method="post" action="{url_for("console_ghost_set")}">'
                f'<input type="hidden" name="id" value="{_esc(gr["id"])}">'
                f'<b style="min-width:80px">{_esc(gr["username"])}</b>'
                f'<label style="font-size:12px">week '
                f'<input name="weekly" type="number" min="0" max="10080" '
                f'value="{_esc(gr["weekly_minutes"] or 0)}" style="width:70px"></label>'
                f'<label style="font-size:12px">all-time '
                f'<input name="total" type="number" min="0" '
                f'value="{_esc(gr["total_minutes"] or 0)}" style="width:80px"></label>'
                f'<label style="font-size:12px"><input type="checkbox" name="enabled" '
                f'value="1" {"checked" if gr["enabled"] else ""}> show</label>'
                f'<button>save</button></form>')
        parts.append(
            f'<div class="card"><h3>Leaderboard placeholders</h3>'
            f'<p><b>{ghost_on} showing</b> of {ghost_n}. These are not accounts &mdash; '
            f'they cannot log in, earn, or be messaged, and they never appear on '
            f'the friends board. Weekly minutes are set here; names, streaks and '
            f'cosmetics are on the '
            f'<a href="{url_for("console_table", table="ghost_users")}">ghost_users</a> page.</p>'
            + ''.join(ghost_forms) +
            f'<form class="row" style="margin-top:14px" method="post" '
            f'action="{url_for("console_ghost_add")}">'
            f'<input name="username" placeholder="new name" maxlength="20" required>'
            f'<button>add</button></form>'
            f'<form class="row" style="margin-top:8px" method="post" '
            f'action="{url_for("console_ghost_delete")}">'
            f'<input name="id" placeholder="id to delete" required>'
            f'<button class="danger">delete</button></form></div>')
        parts.append(
            f'<div class="card"><h3>Message a user</h3>'
            f'<p>Drops a message into their inbox. They see it as a dialog the '
            f'next time they open the app - not a push notification, so someone '
            f'who never opens it again never sees it. '
            f'<b>Leave the username blank to message everyone</b>, which needs '
            f'the box ticked as well.</p>'
            f'<form method="post" action="{url_for("console_message")}">'
            f'<div class="row"><input name="to" placeholder="username (blank = everyone)">'
            f'</div>'
            f'<div class="row" style="margin-top:8px">'
            f'<textarea name="body" rows="3" maxlength="1000" required '
            f'placeholder="What do you want to say?" '
            f'style="width:100%;font:inherit;padding:8px;border-radius:8px;'
            f'border:1px solid #444;background:#1b1b1b;color:inherit"></textarea></div>'
            f'<div class="row" style="margin-top:8px;gap:14px">'
            f'<label><input type="checkbox" name="reply" value="1"> let them reply once</label>'
            f'<label><input type="checkbox" name="confirm" value="1"> yes, everyone</label>'
            f'</div>'
            f'<div class="row" style="margin-top:8px"><button>send</button></div>'
            f'</form></div>')
        parts.append(
            f'<div class="card"><h3>Clean up old junk</h3>'
            f'<p>Deletes everything older than <b>7 days</b> from the audit log, '
            f'error reports, the processed-events ledger, nonces, rate limits, '
            f'and inbox messages already read. These grow forever and are worth '
            f'nothing once they are old. <b>Suggestions are never touched</b> — '
            f'cross those off individually on the suggestions page.</p>'
            f'<form method="post" action="{url_for("console_cleanup")}">'
            f'<div class="row"><button class="danger">delete junk older than 7 days'
            f'</button></div></form></div>')
        parts.append(
            f'<div class="card"><h3>Test the alert channels</h3>'
            f'<p>Fires a separate test down <b>every</b> route — all three webhooks by '
            f'name, Telegram, ntfy and email — and reports each one individually, '
            f'so you can see exactly which channel is broken rather than just '
            f'that something is.</p>'
            f'<form method="post" action="{url_for("console_test_alert")}">'
            f'<div class="row"><button>send test alert</button></div></form></div>')
        parts.append('</div>')
        return _render('ops', ''.join(parts))

    def _audit(conn, action, target, detail):
        conn.execute(
            'INSERT INTO admin_audit (actor, device_id, action, target, detail, ip, at)'
            ' VALUES (?,?,?,?,?,?,?)',
            ('web-console', 'browser', action, target, detail,
             request.remote_addr, int(time.time())))

    @app.route('/console/ops/lockdown', methods=['POST'])
    def console_lockdown():
        on = '1' if request.form.get('on') == '1' else '0'
        conn = get_db()
        try:
            conn.execute("INSERT INTO settings (key,value) VALUES ('lockdown',?)"
                         " ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", (on,))
            _audit(conn, 'lockdown', 'signups', on)
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops',
                                msg='Signups closed.' if on == '1' else 'Signups re-opened.'))

    @app.route('/console/ops/test-alert', methods=['POST'])
    def console_test_alert():
        """Fire a real alert and report, per channel, what actually happened.

        Deliberately reports each route separately rather than one pass/fail:
        "it didn't work" is useless when there are two independent channels and
        you need to know which of them is the broken one.
        """
        # Imported here, not at module scope — main.py imports adminsite at the
        # bottom of itself, so a top-level import would be circular.
        import main as main_mod
        fields = [
            ('What', 'Test alert fired from the console', False),
            ('When', time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), True),
            ('Meaning', 'If you are reading this, this channel works.', False),
        ]
        # Every route, individually, named. All three hooks currently point at
        # the same relay, so firing only one of them proves nothing about the
        # other two — and a title of "Test alert" alone would not tell you which
        # channel it arrived through.
        lines, any_ok = [], False
        for label, hook in (('SUGGEST_HOOK',  main_mod.SUGGEST_HOOK),
                            ('NEW_JOIN_HOOK', main_mod.NEW_JOIN_HOOK),
                            ('ALERT_HOOK',    main_mod.ALERT_HOOK)):
            if not hook:
                lines.append(f'{label}: unset')
                continue
            ok = main_mod.discord(hook, f'TEST · {label}', fields, ping=False)
            any_ok = any_ok or ok
            lines.append(f'{label}: {"delivered" if ok else "FAILED"}')

        if main_mod.TELEGRAM_TOKEN and main_mod.TELEGRAM_CHAT_ID:
            ok = main_mod.telegram('TEST · telegram', fields)
            any_ok = any_ok or ok
            lines.append('telegram: ' + ('sent' if ok else 'FAILED'))
        else:
            lines.append('telegram: unset')

        if main_mod.NTFY_TOPIC:
            ok = main_mod.ntfy('TEST · ntfy', fields)
            any_ok = any_ok or ok
            lines.append('ntfy: ' + ('sent' if ok else 'FAILED'))
        else:
            lines.append('ntfy: unset')

        by_mail = main_mod.email_alert('TEST · email', fields)
        any_ok = any_ok or by_mail
        if by_mail:
            how = 'Resend' if main_mod.RESEND_KEY else 'SMTP'
            lines.append(f'email: sent to {main_mod.IMP_EMAIL} via {how}')
        elif not main_mod.IMP_EMAIL:
            lines.append('email: unset (IMP_EMAIL)')
        elif not (main_mod.RESEND_KEY or (main_mod.SMTP_USER and main_mod.SMTP_PASS)):
            lines.append('email: unset (RESEND_KEY, or SMTP_USER + SMTP_PASS)')
        else:
            lines.append('email: FAILED — see the Render logs')

        summary = '  ·  '.join(lines)

        conn = get_db()
        try:
            _audit(conn, 'test-alert', None, summary)
            conn.commit()
        finally:
            conn.close()

        key = 'msg' if any_ok else 'err'
        return redirect(url_for('console_ops', **{key: summary}))

    # Tables that accumulate forever and are worthless once they are old. Each
    # is (table, timestamp column). Deliberately does NOT include suggestions —
    # those are feedback from real people and get deleted one at a time, on
    # purpose, from the suggestions page.
    CLEANUP_TABLES = [
        ('admin_audit',      'at'),
        ('app_errors',       'created_at'),
        ('processed_events', 'processed_at'),
        ('nonces',           'seen_at'),
        ('rate_limits',      'window_start'),
    ]

    @app.route('/console/ops/cleanup', methods=['POST'])
    def console_cleanup():
        """Delete the junk older than a week.

        processed_events is the idempotency ledger, so dropping old rows in
        theory allows a week-old event_id to be credited twice — in practice no
        client holds a queued event for seven days, and it is by far the fastest
        growing table here. nonces and rate_limits regenerate themselves.
        """
        cutoff = int(time.time()) - 7 * 24 * 3600
        done = []
        conn = get_db()
        try:
            for table, col in CLEANUP_TABLES:
                try:
                    cur = conn.execute(f'DELETE FROM "{table}" WHERE "{col}" < ?', (cutoff,))
                    done.append(f'{table} {cur.rowcount}')
                except Exception:
                    # A table that does not exist yet must not abort the rest.
                    conn.rollback()
                    done.append(f'{table} skipped')
            try:
                cur = conn.execute(
                    'DELETE FROM inbox WHERE seen_at > 0 AND created_at < ?', (cutoff,))
                done.append(f'inbox(read) {cur.rowcount}')
            except Exception:
                conn.rollback()
                done.append('inbox skipped')
            _audit(conn, 'cleanup', None, ', '.join(done))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops',
                                msg='Deleted rows older than 7 days — ' + ', '.join(done)))

    @app.route('/console/ops/create-user', methods=['POST'])
    def console_create_user():
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        if not (2 <= len(username) <= 20) or not username.replace('_', '').replace('-', '').isalnum():
            return redirect(url_for('console_ops', err='Username must be 2-20 letters, numbers, - or _.'))
        problem = password_problem(password)
        if problem:
            return redirect(url_for('console_ops', err=problem))
        conn = get_db()
        try:
            if conn.execute('SELECT 1 FROM users WHERE username=?', (username,)).fetchone():
                return redirect(url_for('console_ops', err='That username is taken.'))
            now = int(time.time())
            conn.execute('INSERT INTO users (username, password_hash, created_at,'
                         ' last_active, is_active) VALUES (?,?,?,?,1)',
                         (username, hash_password(password), now, now))
            ensure_economy_row(conn, username, now)
            _audit(conn, 'create-user', username, 'via console')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops', msg=f'Created {username}.'))

    @app.route('/console/ops/export', methods=['GET'])
    def console_export():
        username = (request.args.get('username') or '').strip()
        if not username:
            return redirect(url_for('console_ops', err='Give a username.'))
        # Credentials are never exported, whatever the table happens to hold.
        secret_cols = {'password_hash', 'device_secret', 'token'}
        dump = {}
        conn = get_db()
        try:
            if not conn.execute('SELECT 1 FROM users WHERE username=?', (username,)).fetchone():
                return redirect(url_for('console_ops', err=f'No account called {username}.'))
            for t in VIEWABLE:
                if SEARCH_COLUMN.get(t) != 'username':
                    continue
                rows = conn.execute(f'SELECT * FROM "{t}" WHERE username=?',
                                    (username,)).fetchall()
                dump[t] = [{k: v for k, v in dict(r).items() if k not in secret_cols}
                           for r in rows]
            _audit(conn, 'export', username, 'downloaded')
            conn.commit()
        finally:
            conn.close()
        return Response(json.dumps(dump, indent=2, default=str),
                        mimetype='application/json',
                        headers={'Content-Disposition':
                                 f'attachment; filename="{username}.json"'})

    @app.route('/console/ops/move', methods=['POST'])
    def console_move():
        src = (request.form.get('src') or '').strip()
        dst = (request.form.get('dst') or '').strip()
        if not src or not dst or src == dst:
            return redirect(url_for('console_ops', err='Give two different usernames.'))
        # Only these move. Everything else — the password, the devices, the
        # sessions — stays exactly where it is.
        cols = ('coins', 'carrots', 'happiness', 'streak', 'has_book', 'revivals',
                'carrots_fed', 'reborns', 'longest_session')
        conn = get_db()
        try:
            row = conn.execute(
                f'SELECT {",".join(cols)} FROM economy WHERE username=?', (src,)).fetchone()
            if not row:
                return redirect(url_for('console_ops', err=f'{src} has no economy row.'))
            if not conn.execute('SELECT 1 FROM users WHERE username=?', (dst,)).fetchone():
                return redirect(url_for('console_ops', err=f'No account called {dst}.'))
            ensure_economy_row(conn, dst, int(time.time()))
            conn.execute(f'UPDATE economy SET {",".join(c + "=?" for c in cols)}'
                         ' WHERE username=?', tuple(row[c] for c in cols) + (dst,))
            _audit(conn, 'move-progress', dst, f'from {src}')
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_ops', msg=f'Copied {src} → {dst}.'))

    # -----------------------------------------------------------------------
    # small operational extras
    # -----------------------------------------------------------------------
    @app.route('/console/premium/new', methods=['POST'])
    def console_new_code():
        code = (request.form.get('code') or '').strip()
        if not code or len(code) > 30:
            return redirect(url_for('console_table', table='premium_codes',
                                    err='Code must be 1-30 characters.'))
        conn = get_db()
        try:
            conn.execute('INSERT INTO premium_codes (code, created_at, redeemed) VALUES (?,?,0)'
                         ' ON CONFLICT (code) DO UPDATE SET created_at = EXCLUDED.created_at,'
                         ' redeemed = 0, redeemed_by = NULL, redeemed_at = NULL',
                         (code, int(time.time())))
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for('console_table', table='premium_codes',
                                msg=f'Created code {code}.'))
