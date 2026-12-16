"""Tests dans un vrai Chromium (caméra et micro simulés).
Lancer : pip install playwright && playwright install chromium && python tests/test_teleprompteur.py [dossier_captures]"""
import http.server, functools, io, os, sys, threading, time, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
fails = []
def ok(name, cond, info=''):
    print(('OK    ' if cond else 'ECHEC ') + name, info if not cond else ''); cond or fails.append(name)

FAKE_EAR = """
window.SpeechRecognition = class { start(){ window.ear=this; setTimeout(()=>this.onstart&&this.onstart(),0);} stop(){ this.onend&&this.onend(); }
  say(t){ this.onresult({results:[[{transcript:t}]]}); } };
"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    def page(**k):
        c = b.new_context(permissions=['camera', 'microphone'], accept_downloads=True, **k); c.add_init_script(FAKE_EAR)
        pg = c.new_page(); pg.errs = []
        pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and pg.errs.append(m.text))
        pg.goto(URL); return pg
    def shot(pg, n): SHOTS and pg.screenshot(path=str(SHOTS / f'{n}.png'))
    etat = lambda pg: pg.evaluate('Teleprompteur.etat()')
    def until(pg, js, s):  # la politique de sécurité de la page interdit eval, donc on interroge en boucle
        t = time.time()
        while not pg.evaluate(js) and time.time() - t < s: pg.wait_for_timeout(30)
    rng = lambda pg, i, v: pg.evaluate('([i,v])=>{const e=document.getElementById(i);e.value=v;e.dispatchEvent(new Event("input"))}', [i, v])

    pg = page(viewport={'width': 1280, 'height': 800})
    # Fonctions pures
    for s, v in [('1:30', 90), ('90', 90), ('1m30', 90), ('2min', 120), ('abc', 0), ('', 0), ('0:45', 45)]:
        ok(f'durée « {s} »', pg.evaluate('s=>Teleprompteur.parseTime(s)', s) == v)
    ok('mots : notes et parties exclues', pg.evaluate("Teleprompteur.countWords('# Titre long\\n[ne pas lire ça] Bonjour **à tous** !\\n\\nFin.')") == 4)
    f = lambda script, heard, at: pg.evaluate('([s,h,a])=>Teleprompteur.follow(Teleprompteur.tokens(s),Teleprompteur.tokens(h),a)', [script, heard, at])
    S = "Nous marchons dans une forêt où il ne pleut presque plus depuis le début mais de grands arbres gardent une véritable fraîcheur. Merci de votre écoute et à bientôt sur la chaîne."
    ok('voix : avance', f(S, 'nous marchons dans une', 0) == 4, f(S, 'nous marchons dans une', 0))
    ok('voix : mot mal entendu toléré', f(S, 'nous marchons dans un forêt', 0) == 5, f(S, 'nous marchons dans un forêt', 0))
    ok('voix : hors sujet, ne bouge pas', f(S, 'attendez je cherche mes lunettes', 5) == 5)
    ok('voix : un petit mot ne fait pas sauter loin', f(S, 'de', 5) == 5, f(S, 'de', 5))
    ok('voix : phrase sautée, rattrape', f(S, 'merci de votre écoute', 5) == len(pg.evaluate('s=>Teleprompteur.tokens(s)', S.split(' et à')[0])))
    ok('voix : phrase reprise, revient', f(S, 'nous marchons dans une forêt', 9) == 5)

    # Écriture
    shot(pg, '1-ecrire')
    same = "(()=>{const a=document.getElementById('hl'),b=document.getElementById('src');return [a.scrollHeight,b.scrollHeight,a.clientWidth,b.clientWidth]})()"
    pg.click('#add'); ok('texte vide : modèles proposés', pg.is_visible('#models') and pg.is_disabled('#go')); shot(pg, '1b-vide')
    pg.click('[data-model="1"]'); ok('modèle inséré, 1er trou sélectionné', pg.evaluate("(()=>{const t=document.getElementById('src');return t.value.slice(t.selectionStart,t.selectionEnd)})()") == '[date]' and pg.is_hidden('#models')); shot(pg, '1c-modele')
    pg.fill('#src', ('Une phrase assez longue pour aller à la ligne, avec **un mot fort** et [une note].\n\n# Partie\n' * 30)); m = pg.evaluate(same); ok('couleurs alignées sur le texte saisi', abs(m[0] - m[1]) <= 1 and m[2] == m[3], m)
    pg.evaluate("document.getElementById('src').scrollTop=400"); pg.wait_for_timeout(60); ok('couleurs : défilement suivi', pg.evaluate("document.getElementById('hl').scrollTop") == 400)
    pg.click('#del'); pg.click('#add'); pg.fill('#title', 'Essai <b>x</b>'); pg.fill('#src', '<img src=x onerror=alert(1)> Bonjour **toi**\n\n' + 'mot ' * 68)
    pg.fill('#target', '1:00'); pg.press('#target', 'Tab')
    ok('durée visée : place restante', 'reste de la place' in pg.inner_text('#verdict'), pg.inner_text('#verdict'))
    pg.fill('#target', '0:10'); pg.press('#target', 'Tab'); ok('durée visée : trop long', 'Trop long' in pg.inner_text('#verdict'))
    pg.wait_for_timeout(350); pg.reload()
    ok('texte gardé après rechargement', pg.input_value('#title') == 'Essai <b>x</b>' and pg.input_value('#target') == '0:10')
    pg.click('#del'); ok('suppression', pg.input_value('#title') != 'Essai <b>x</b>'); pg.click('#toast button'); ok('suppression annulée', pg.input_value('#title') == 'Essai <b>x</b>')
    pg.evaluate("document.getElementById('src').setSelectionRange(29,36)"); pg.click('[data-wrap=mark]'); ok('bouton accentuer', '**Bonjour**' in pg.input_value('#src'), pg.input_value('#src')[:50])
    with pg.expect_download() as d: pg.click('#dl')
    ok('téléchargement du texte', d.value.suggested_filename.endswith('.txt'), d.value.suggested_filename)
    pg.set_input_files('#file', {'name': 'été.txt', 'mimeType': 'text/plain', 'buffer': 'Déjà vu à Noël'.encode('cp1252')})
    ok('import fichier Windows accentué', pg.input_value('#src') == 'Déjà vu à Noël' and pg.input_value('#title') == 'été')

    buf = io.BytesIO(); z = zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED); z.writestr('[Content_Types].xml', '<x/>')
    z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Bonjour à </w:t></w:r><w:r><w:t>tous &amp; toutes</w:t></w:r></w:p><w:p><w:r><w:t>Fin</w:t></w:r></w:p></w:body></w:document>'); z.close()
    pg.set_input_files('#file', {'name': 'Discours.docx', 'mimeType': 'application/octet-stream', 'buffer': buf.getvalue()}); pg.wait_for_timeout(200)
    ok('import Word', pg.input_value('#src') == 'Bonjour à tous & toutes\n\nFin', pg.input_value('#src')); pg.click('#del')
    pg.set_input_files('#file', {'name': 'faux.docx', 'mimeType': 'application/octet-stream', 'buffer': b'pas un zip' * 9}); pg.wait_for_timeout(200); ok('Word abîmé : message clair', 'Word' in pg.inner_text('#toast'))

    pg.click('#add'); pg.fill('#title', 'Un titre vraiment très long pour vérifier la liste de gauche'); pg.fill('#src', 'un deux trois'); pg.evaluate("document.getElementById('src').setSelectionRange(3,7)"); pg.click('[data-wrap=note]'); a = pg.input_value('#src'); pg.keyboard.press('Control+z')
    ok('bouton note, puis Ctrl+Z annule', a == 'un [deux] trois' and pg.input_value('#src') == 'un deux trois', [a, pg.input_value('#src')])
    ok('titre long : reste dans la liste', pg.evaluate("document.querySelector('#list li').getBoundingClientRect().right<=document.getElementById('lib').getBoundingClientRect().right")); pg.click('#del')

    # Chercher, remplacer, versions
    ok('recherche sans accents ni majuscules', pg.evaluate("Teleprompteur.search('Été, œuvre, ÉTÉ', 'ete')") == [0, 12])
    pg.click('#add'); pg.fill('#src', 'Le salon ouvre samedi.\n\n' + 'Une ligne de texte.\n\n' * 40 + 'Viens au **SALON** avec [le plan du salon].'); pg.focus('#src'); pg.evaluate("document.getElementById('src').setSelectionRange(0,0)"); pg.keyboard.press('Control+f'); pg.keyboard.type('salon')
    ok('recherche : compte', pg.inner_text('#fN') == '1 sur 3', pg.inner_text('#fN')); pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    ok('recherche : va au résultat', pg.inner_text('#fN') == '2 sur 3' and pg.evaluate("document.getElementById('src').scrollTop") > 300); shot(pg, '8-chercher')
    pg.fill('#fR', 'marché'); pg.click('#fOne'); ok('remplacer un', pg.input_value('#src').count('marché') == 1 and 'Viens au **marché**' in pg.input_value('#src') and pg.inner_text('#fN') == '2 sur 2', pg.inner_text('#fN'))
    pg.click('#fAll'); ok('tout remplacer', pg.input_value('#src').count('marché') == 3 and pg.inner_text('#fN') == 'Aucun')
    pg.keyboard.press('Escape') if pg.evaluate("document.getElementById('find').contains(document.activeElement)") else pg.click('#fX'); ok('recherche fermée, retour au texte', pg.is_hidden('#find') and pg.evaluate("document.activeElement.id") == 'src')
    pg.keyboard.press('Control+z'); ok('Ctrl+Z annule tout le remplacement', pg.input_value('#src').count('marché') == 1)
    pg.fill('#src', 'Presque tout effacé'); pg.click('#histBtn'); n = pg.locator('#hList button').count(); ok('version gardée avant un grand changement', n >= 2 and 'marché' in pg.inner_text('#hView'), n); shot(pg, '8-versions')
    pg.click('#hBack'); ok('retour à une ancienne version', 'marché' in pg.input_value('#src')); pg.click('#histBtn'); ok('la version quittée est gardée aussi', 'Presque tout' in pg.inner_text('#hView'), pg.inner_text('#hView')[:40]); pg.click('#hist [data-close]')
    pg.wait_for_timeout(350); pg.reload(); pg.click('#histBtn'); ok('versions gardées après rechargement', pg.locator('#hList button').count() >= 3); pg.click('#hist [data-close]')
    for k in range(5): pg.click('#add'); pg.fill('#title', f'Texte {k}'); pg.fill('#src', f'contenu {k}')
    pg.fill('#filter', 'texte 3'); ok('filtrer mes textes', pg.locator('#list li').count() == 1); pg.fill('#filter', '')
    for k in range(6): pg.click('#del')

    # Lecture minutée : 70 mots en 10 s
    pg.click('#list li:nth-child(2) button'); pg.click('#go')
    ok('aucun HTML exécuté depuis le texte', pg.locator('#roll img').count() == 0)
    pg.click('#setBtn'); pg.check('[name=mode][value=time]'); rng(pg, 'sCount', 0); pg.click('#setClose')
    ok('mode durée : 10 s', etat(pg)['total'] == 10, etat(pg))
    pg.keyboard.press('r'); t = time.time(); pg.keyboard.press('Space')
    pg.wait_for_timeout(4000); a = etat(pg); ok('à 4 s, environ 40 %', .36 < a['pos'] / a['end'] < .46, a)
    ok('commandes masquées pendant la lecture', 'idle' in (pg.get_attribute('#read', 'class') or ''))
    pg.keyboard.press('+'); c = etat(pg); ok('agrandir garde la place', abs(c['pos'] / c['end'] - a['pos'] / a['end']) < .04, [a, c])
    until(pg, '!Teleprompteur.etat().playing', 9); d = time.time() - t
    ok('fin à 10 s (± 0,6)', abs(d - 10) < .6, d)
    pg.keyboard.press('Home'); pg.keyboard.press('e'); ok('retour au texte', pg.is_visible('#write'))

    # Démo : parties, AZERTY, miroir, voix, caméra
    pg.click('#list li:last-child button'); pg.click('#go'); shot(pg, '2-lire')
    pg.keyboard.press('2'); h = pg.evaluate("[document.querySelectorAll('#roll h2')[1].offsetTop, Teleprompteur.etat().pos]"); ok('touche 2 : partie 2', abs(h[0] - h[1]) < 1, h)
    pg.keyboard.press('r'); pg.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'\"',code:'Digit3'}))"); ok('touche 3 sur AZERTY', etat(pg)['pos'] > h[1])
    pg.keyboard.press('m'); ok('miroir', 'matrix(-1' in pg.evaluate("getComputedStyle(document.getElementById('stage')).transform")); pg.keyboard.press('m')
    pg.keyboard.press('r'); pg.mouse.move(600, 400); pg.mouse.down(); pg.mouse.move(600, 250, steps=5); pg.mouse.up(); e = etat(pg); ok('glisser déplace sans lancer', abs(e['pos'] - 150) < 2 and not e['playing'], e)
    pg.mouse.wheel(0, -60); pg.wait_for_timeout(50); ok('molette', abs(etat(pg)['pos'] - 90) < 2, etat(pg))
    pg.click('#setBtn'); shot(pg, '3-reglages'); pg.check('[name=mode][value=voice]'); pg.click('#setClose'); pg.keyboard.press('r'); pg.keyboard.press('Space'); pg.wait_for_timeout(100)
    pg.evaluate("ear.say('bonjour et bienvenue')"); ok('voix : suit', etat(pg)['said'] == 3, etat(pg))
    pg.evaluate("ear.say('bonjour et bienvenue ceci est un essai lis ce texte à voix haute')"); pg.wait_for_timeout(1500); v = etat(pg); ok('voix : le texte descend', v['pos'] > 50 and v['said'] == 13, v); shot(pg, '4-voix')
    pg.evaluate("ear.onend()"); pg.wait_for_timeout(1000); ok("voix : relance l'écoute coupée", 'écoute' in pg.inner_text('#left'))
    pg.evaluate("ear.onerror({error:'not-allowed'})"); ok('voix : micro refusé expliqué', 'Autorise le micro' in pg.inner_text('#toast') and not etat(pg)['playing'])
    pg.click('#setBtn'); pg.check('[name=mode][value=wpm]'); pg.click('#setClose')
    # Minuteur, modifier en place, reprendre
    pg.keyboard.press('t'); ok('minuteur masqué (touche T)', pg.is_hidden('#clock') and pg.is_hidden('#left')); pg.keyboard.press('t'); ok('minuteur remis', pg.is_visible('#clock'))
    pg.keyboard.press('2'); pg.keyboard.press('ArrowRight'); w = pg.evaluate("(()=>{const y=document.getElementById('mark').getBoundingClientRect();return [...document.querySelectorAll('#roll p span:not(.note)')].find(e=>e.getBoundingClientRect().bottom>y.top+20).textContent})()"); p0 = etat(pg)['pos']
    pg.keyboard.press('e'); sel = pg.evaluate("(()=>{const t=document.getElementById('src');return t.value.slice(t.selectionStart,t.selectionEnd)})()"); ok('modifier : curseur sur le mot lu', sel == w and len(sel) > 0, [sel, w])
    pg.click('#go'); ok('reprendre proposé, départ du début', etat(pg)['pos'] == 0 and 'Reprendre' in pg.inner_text('#toast')); pg.click('#toast button'); ok('reprise au même endroit', abs(etat(pg)['pos'] - p0) < 130 and etat(pg)['pos'] > 0, [etat(pg)['pos'], p0])
    pg.keyboard.press('r'); pg.keyboard.press('e')
    # Filmer en un geste, deux prises, vertical
    pg.click('#goFilm'); pg.wait_for_selector('#rec', state='visible'); pg.wait_for_timeout(1500)
    ok('niveau du micro visible et vivant', pg.is_visible('#mic') and pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#mic b')).transform.slice(7))") > 0); shot(pg, '5-pret')
    pg.click('#rec'); pg.wait_for_timeout(2600); ok('témoin REC visible', pg.is_visible('#live')); pg.mouse.move(300, 300); pg.mouse.move(320, 320); shot(pg, '5-filmer')
    ok('pendant le film, impossible de quitter', pg.is_disabled('#back')); pg.click('#rec'); pg.wait_for_selector('#takes[open]')
    until(pg, "document.getElementById('tV').readyState>0", 5); ok('prise 1 lisible', pg.evaluate("document.getElementById('tV').videoWidth") > 0)
    pg.click('#tX'); pg.click('#setBtn'); pg.check('[name=format][value=vert]'); pg.click('#setClose'); pg.wait_for_timeout(150); shot(pg, '5-vertical')
    f = pg.evaluate("(()=>{const r=document.getElementById('frame').getBoundingClientRect();return r.width/r.height})()"); ok('cadre vertical 9:16', abs(f - 9 / 16) < .01, f)
    ok('vertical : le texte tient dans le cadre', pg.evaluate("[...document.querySelectorAll('#roll span')].every(e=>{const r=e.getBoundingClientRect(),f=document.getElementById('frame').getBoundingClientRect();return r.left>=f.left&&r.right<=f.right})"))
    pg.click('#rec'); pg.wait_for_timeout(2500); pg.mouse.move(300, 300); pg.mouse.move(330, 320); pg.click('#rec'); pg.wait_for_selector('#takes[open]'); until(pg, "document.getElementById('tV').videoWidth>0", 5)
    v = pg.evaluate("[document.getElementById('tV').videoWidth,document.getElementById('tV').videoHeight]"); ok('vidéo enregistrée en 9:16', abs(v[0] / v[1] - 9 / 16) < .02, v)
    ok('deux prises gardées', pg.locator('#tList button').count() == 2); shot(pg, '6-prises')
    with pg.expect_download() as d: pg.click('#tDl')
    ok('prise téléchargée', os.path.getsize(d.value.path()) > 10000 and 'prise 2' in d.value.suggested_filename, d.value.suggested_filename)
    pg.click('#tList button:first-child'); pg.click('#tDel'); ok('supprimer une prise non gardée : avertit', pg.locator('#tList button').count() == 2 and 'perdre' in pg.inner_text('#tInfo'))
    pg.click('#tDel'); ok('puis supprime', pg.locator('#tList button').count() == 1); pg.click('#tX'); pg.click('#back')
    ok('caméra coupée en sortant', pg.evaluate("document.getElementById('cam').srcObject===null")); ok('aucune erreur (ordinateur)', not pg.errs, pg.errs)

    # Téléphone, portrait et paysage
    for name, w, hh in [('portrait', 390, 844), ('petit', 320, 568), ('paysage', 844, 390)]:
        m = page(viewport={'width': w, 'height': hh}, has_touch=True, is_mobile=True, device_scale_factor=2)
        shot(m, f'7-{name}-ecrire'); wide = lambda: m.evaluate("[...document.querySelectorAll('button,input,textarea')].filter(e=>e.offsetParent).every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=W})".replace('W', str(w)))
        ok(f'{name} : rien ne déborde (écrire)', wide()); m.tap('#go'); ok(f'{name} : rien ne déborde (lire)', wide())
        box = m.evaluate("[...document.querySelectorAll('#bar button')].filter(b=>b.offsetParent).every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&r.height>=44})"); ok(f'{name} : boutons entiers et assez grands', box)
        shot(m, f'7-{name}-lire'); m.tap('#camBtn'); m.wait_for_selector('#rec', state='visible'); ok(f'{name} : caméra, rien ne déborde', wide()); shot(m, f'7-{name}-cam'); m.touchscreen.tap(w / 2, hh * .4); m.wait_for_timeout(300); ok(f'{name} : toucher lance le compte à rebours', m.is_visible('#count')); ok(f'{name} : aucune erreur', not m.errs, m.errs)

    # Double-clic sur le fichier, sans serveur
    c = b.new_context(); q = c.new_page(); er = []; q.on('pageerror', lambda e: er.append(str(e))); q.goto((ROOT / 'index.html').as_uri()); q.click('#go'); ok('marche en double-cliquant sur le fichier', q.is_visible('#roll') and not er, er)
    b.close()
print('\n' + (f'{len(fails)} ECHEC(S) : {fails}' if fails else 'TOUT EST BON')); sys.exit(bool(fails))
