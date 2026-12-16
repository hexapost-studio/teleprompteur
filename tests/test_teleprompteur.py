"""Tests dans un vrai Chromium (caméra et micro simulés).
Lancer : pip install playwright && playwright install chromium && python tests/test_teleprompteur.py [dossier_captures]"""
import http.server, functools, os, sys, threading, time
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
    S = "Nous entrons dans une époque où il ne s'agit plus simplement de gagner mais de développer une véritable intelligence. Merci de votre écoute et à bientôt sur la chaîne."
    ok('voix : avance', f(S, 'nous entrons dans une', 0) == 4, f(S, 'nous entrons dans une', 0))
    ok('voix : mot mal entendu toléré', f(S, 'nous entrons dans un époque', 0) == 5, f(S, 'nous entrons dans un époque', 0))
    ok('voix : hors sujet, ne bouge pas', f(S, 'attendez je cherche mes lunettes', 5) == 5)
    ok('voix : un petit mot ne fait pas sauter loin', f(S, 'de', 5) == 5, f(S, 'de', 5))
    ok('voix : phrase sautée, rattrape', f(S, 'merci de votre écoute', 5) == len(pg.evaluate('s=>Teleprompteur.tokens(s)', S.split(' et à')[0])))
    ok('voix : phrase reprise, revient', f(S, 'nous entrons dans une époque', 9) == 5)

    # Écriture
    shot(pg, '1-ecrire')
    pg.click('#add'); pg.fill('#title', 'Essai <b>x</b>'); pg.fill('#src', '<img src=x onerror=alert(1)> Bonjour **toi**\n\n' + 'mot ' * 68)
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
    pg.click('#camBtn'); pg.wait_for_selector('#rec', state='visible'); pg.wait_for_timeout(500); pg.click('#rec'); pg.wait_for_timeout(2500); ok('témoin REC visible', pg.is_visible('#live')); shot(pg, '5-filmer')
    pg.mouse.move(300, 300); pg.mouse.move(320, 320); pg.click('#rec'); pg.wait_for_selector('#clip[open]')
    until(pg, "document.getElementById('clipV').readyState>0", 5); ok('vidéo lisible', pg.evaluate("document.getElementById('clipV').videoWidth") > 0); shot(pg, '6-video')
    pg.click('#clipX'); ok('fermer sans enregistrer : avertit', pg.is_visible('#clip'))
    with pg.expect_download() as d: pg.click('#clipDl')
    ok('vidéo téléchargée', os.path.getsize(d.value.path()) > 10000, d.value.suggested_filename); pg.click('#clipX'); pg.click('#back')
    ok('caméra coupée en sortant', pg.evaluate("document.getElementById('cam').srcObject===null")); ok('aucune erreur (ordinateur)', not pg.errs, pg.errs)

    # Téléphone, portrait et paysage
    for name, w, hh in [('portrait', 390, 844), ('petit', 320, 568), ('paysage', 844, 390)]:
        m = page(viewport={'width': w, 'height': hh}, has_touch=True, is_mobile=True, device_scale_factor=2)
        shot(m, f'7-{name}-ecrire'); wide = lambda: m.evaluate("[...document.querySelectorAll('button,input,textarea')].filter(e=>e.offsetParent).every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=W})".replace('W', str(w)))
        ok(f'{name} : rien ne déborde (écrire)', wide()); m.tap('#go'); ok(f'{name} : rien ne déborde (lire)', wide())
        box = m.evaluate("[...document.querySelectorAll('#hudBot button')].filter(b=>b.offsetParent).every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&r.height>=44})"); ok(f'{name} : boutons entiers et assez grands', box)
        shot(m, f'7-{name}-lire'); m.tap('#camBtn'); m.wait_for_selector('#rec', state='visible'); ok(f'{name} : caméra, rien ne déborde', wide()); shot(m, f'7-{name}-cam'); m.touchscreen.tap(w / 2, hh * .4); m.wait_for_timeout(300); ok(f'{name} : toucher lance le compte à rebours', m.is_visible('#count')); ok(f'{name} : aucune erreur', not m.errs, m.errs)

    # Double-clic sur le fichier, sans serveur
    c = b.new_context(); q = c.new_page(); er = []; q.on('pageerror', lambda e: er.append(str(e))); q.goto((ROOT / 'index.html').as_uri()); q.click('#go'); ok('marche en double-cliquant sur le fichier', q.is_visible('#roll') and not er, er)
    b.close()
print('\n' + (f'{len(fails)} ECHEC(S) : {fails}' if fails else 'TOUT EST BON')); sys.exit(bool(fails))
