"""Gera deploy/Index.html (arquivo único para colar no Apps Script) a partir de Index.src.html + app/style.css."""
import base64, re, pathlib
D = pathlib.Path(__file__).parent
css = (D.parent / 'app/style.css').read_text()
css = re.sub(r'@font-face[^}]*}\s*', '', css)
css = re.sub(r'/\* ---------- login ---------- \*/.*?(?=/\* ---------- painel)', '', css, flags=re.S)
css += (D / 'extra.css').read_text()
logo = 'data:image/png;base64,' + base64.b64encode((D / 'logo_small.png').read_bytes()).decode()
html = (D / 'Index.src.html').read_text().replace('{{CSS}}', css).replace('{{LOGO}}', logo)
(D / 'Index.html').write_text(html)
print('Index.html', len(html), 'bytes')

# ---- versão estática (fora do Google): fetch -> Apps Script /exec ----
EXEC = 'https://script.google.com/macros/s/AKfycbxgQk31HbV_E6fc6Ldl3mjHWRLzOANIelYwfl35gKe9ZR702TQFNluqBTXtvz3Bs8URXQ/exec'
STOCK_EXEC = 'https://script.google.com/macros/s/AKfycbwQWKpR9EmHKvor8aeEHAs4WogzJvZHqQIzpyp-Oo0CUX1DXQ0qD252HxmP7Wi-BrW5nQ/exec'  # API do App Gooki (emite os códigos)
st = html.replace('<base target="_top">\n', '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">\n<meta name="referrer" content="no-referrer">\n<meta name="robots" content="noindex,nofollow">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<title>Gooki — Painel de Pedidos</title>\n')
st = st.replace('<body data-key="<?= key ?>" data-view="<?= view ?>">', '<body>')
old_start = st.index("  var KEY = document.body.getAttribute('data-key');")
old_end = st.index("  var Store = {")
new = r"""  var EXEC = (window.GOOKI_EXEC || '%s');
  var STOCK_EXEC = (window.GOOKI_STOCK_EXEC || '%s');
  var qs = new URLSearchParams((location.search || '').slice(1) || (location.hash || '').slice(1));
  var KEY = qs.get('k') || '';
  var VIEW = qs.get('v') === 'cadastro' ? 'cadastro' : 'painel';
  var $ = function (id) { return document.getElementById(id); };

  // ================= Store: fetch (GET, sem preflight) -> Apps Script /exec =================
  function call(fn) {
    var a = [].slice.call(arguments, 1), q = { k: KEY };
    if (fn === 'apiList') q.action = 'list';
    else if (fn === 'apiAdd') { q.action = 'add'; q.d = JSON.stringify(a[0]); q.rid = a[1]; }
    else if (fn === 'apiSetStatus') { q.action = 'setStatus'; q.id = a[0]; q.status = a[1]; }
    q.t = Date.now();
    if (TOKEN) q.dv = TOKEN;
    var url = EXEC + '?' + Object.keys(q).map(function (x) { return encodeURIComponent(x) + '=' + encodeURIComponent(q[x]); }).join('&');
    var ctl = window.AbortController ? new AbortController() : null;
    var timer = ctl && setTimeout(function () { ctl.abort(); }, 25000);
    return fetch(url, { cache: 'no-store', credentials: 'omit', redirect: 'follow', referrerPolicy: 'no-referrer', signal: ctl ? ctl.signal : undefined })
      .then(function (r) { return r.json(); })
      .then(function (j) { clearTimeout(timer);
              if (!j.ok) { var er = new Error(j.error || 'Erro'); er.code = j.code; if (j.code === 'PAIR') onUnpaired(); throw er; }
              return j.result; },
            function (e) { clearTimeout(timer); throw e; });
  }
""" % (EXEC, STOCK_EXEC)
st = st[:old_start] + new + st[old_end:]
st = st.replace("return call('apiAdd', o).then", "return call('apiAdd', o, rid_()).then")
st = st.replace("  var Store = {", "  var RID = null;\n  function rid_() { if (!RID) RID = 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8); return RID; }\n  var Store = {", 1)
st = st.replace("Store.emit(r.orders); return r; }", "RID = null; Store.emit(r.orders); return r; }", 1)
GATE = r'''
  // ================= Aparelho liberado (mesmo pareamento do App Gooki; só vale se o painel estiver com PAREAMENTO ligado) =================
  var TOKEN = '';
  var ROLES = ['ariane', 'cozinha'];
  function stored() { var c = []; try { ROLES.forEach(function (r) { var t = localStorage.getItem('gooki_tok_' + r); if (t && c.indexOf(t) < 0) c.push(t); }); } catch (e) {} return c; }
  function getJson(url) {
    return fetch(url, { cache: 'no-store', credentials: 'omit', redirect: 'follow', referrerPolicy: 'no-referrer' }).then(function (r) { return r.json(); });
  }
  function helloWith(t) {
    return getJson(EXEC + '?action=hello&k=' + encodeURIComponent(KEY) + (t ? '&dv=' + encodeURIComponent(t) : '') + '&t=' + Date.now())
      .then(function (j) { if (j.ok) return j.result; return (j.error === 'Ação inválida' || j.error === 'Acesso negado') ? { secure: false, paired: true } : null; }, function () { return null; }); // painel antigo (sem hello) = sem proteção
  }
  function gate() {
    var cands = stored(), i = 0;
    function next() {
      return helloWith(cands[i] || '').then(function (r) {
        if (r === null) { TOKEN = cands[0] || ''; return 'erro'; }
        if (!r.secure) return 'livre';
        if (r.paired) { TOKEN = cands[i] || ''; return 'ok'; }
        if (++i < cands.length) return next();
        return 'parear';
      });
    }
    return next();
  }
  function wipeTokens() { try { ROLES.forEach(function (r) { if (!TOKEN || localStorage.getItem('gooki_tok_' + r) === TOKEN) localStorage.removeItem('gooki_tok_' + r); }); } catch (e) {} TOKEN = ''; }
  function showPair() { $('painel').hidden = true; $('cadView').hidden = true; $('pairView').hidden = false; $('pairMsg').textContent = ''; $('pairBtn').disabled = false; $('pairBtn').textContent = '🔓 Liberar este aparelho'; }
  function onUnpaired() { if (!$('pairView').hidden) return; wipeTokens(); showPair(); }
  function doPair() {
    var c = ($('pairCode').value || '').replace(/\D/g, ''), m = $('pairMsg'), b = $('pairBtn');
    if (c.length < 6) { m.textContent = 'Digite os números do código.'; return; }
    b.disabled = true; b.textContent = 'Liberando…'; m.textContent = '';
    getJson(STOCK_EXEC + '?action=pair&k=' + encodeURIComponent(KEY) + '&code=' + encodeURIComponent(c))
      .then(function (j) {
        if (!j.ok) throw new Error(j.error || 'Erro');
        try { localStorage.setItem('gooki_tok_' + j.result.perfil, j.result.token); } catch (e) {}
        TOKEN = j.result.token; $('pairCode').value = '';
        show(VIEW); if (!started) startApp(); else Store.refresh();
      })
      .catch(function (e) { b.disabled = false; b.textContent = '🔓 Liberar este aparelho'; m.textContent = (e && e.message === 'Failed to fetch') ? 'Sem conexão. Tente de novo.' : errMsg(e); });
  }
'''
st = st.replace("  var RID = null;", GATE + "  var RID = null;", 1)
st = st.replace("  function init() {", "  var started = false;\n  function startApp() { started = true; init(); }\n  function init() {", 1)
st = st.replace("  init();\n})();", """  $('pairBtn').addEventListener('click', doPair);
  $('pairCode').addEventListener('keydown', function (ev) { if (ev.key === 'Enter') doPair(); });
  gate().then(function (r) {
    if (r === 'parear') showPair();
    else startApp();
  });
})();""", 1)
sd = D / 'static'; sd.mkdir(exist_ok=True)
(sd / 'index.html').write_text(st)
print('static/index.html', len(st), 'bytes')
