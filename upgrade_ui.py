"""New Genie UI. Usage: python upgrade_ui.py path/to/your_page.html
Replaces the styles and layout, keeps your <script> exactly, saves a .backup copy."""
import sys, shutil

HEAD = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Genie — Twiggy</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&family=Nunito:wght@400;600;700;800&display=swap">
<style>
:root{--bg:#eef0ff;--card:#fff;--ink:#35294f;--muted:#726789;--pink:#c83c74;--blush:#ffe0ec;--mint:#d8f4e6;--green:#22704f;--lemon:#fff0ae;--line:#e4dff2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 Nunito,"Segoe UI",sans-serif}
button,input,select{font:inherit;color:inherit}h1,h2,.logo,.btn,.total,.tabs label{font-family:Fredoka,Nunito,sans-serif;font-weight:600}
h1{font-size:28px;line-height:1.15;margin:0 0 6px}h2{font-size:18px;margin:0 0 10px}
button{cursor:pointer;transition:transform .2s cubic-bezier(.34,1.5,.64,1),background .2s}button:hover{transform:translateY(-2px)}button:active{transform:scale(.95)}button:disabled{opacity:.5;cursor:wait}
:focus-visible{outline:3px solid var(--pink);outline-offset:2px}
.btn{border:0;border-radius:99px;padding:10px 17px;background:var(--pink);color:#fff;white-space:nowrap}.secondary{background:var(--bg);color:var(--ink)}.secondary:hover{background:var(--blush)}.small{font-size:12px;padding:7px 12px}
input,select{width:100%;min-width:0;border:2px solid var(--line);border-radius:99px;padding:10px 14px;background:#fff}input:focus{border-color:var(--pink)}
.app{max-width:1240px;margin:auto;padding:14px;height:100dvh;display:flex;flex-direction:column;gap:14px}
.card{background:var(--card);border-radius:28px;box-shadow:0 10px 30px #5a46961a}
header{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 18px}
.brand,.nav{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.logo{font-size:24px;line-height:1.1}.logo small{display:block;font:700 12px Nunito,sans-serif;color:var(--muted)}
.face{width:46px;height:46px;border-radius:18px;background:var(--lemon);display:grid;place-items:center;font-size:25px}
.pill{font-size:12px;font-weight:800;background:var(--mint);color:var(--green);border-radius:99px;padding:6px 12px}.profile-details,.muted,.foot{font-size:12px;color:var(--muted)}
.layout{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) 370px;gap:14px}
.chat,.side{display:flex;flex-direction:column;min-height:0;overflow:hidden}
.messages{flex:1;min-height:0;overflow:auto;padding:18px;display:flex;flex-direction:column;gap:12px;scroll-behavior:smooth}
.welcome{background:linear-gradient(135deg,var(--blush),#fff3d6);border-radius:24px;padding:22px;flex-shrink:0}.welcome p{margin:0 0 14px}
.chips{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.chips button{border:0;background:#fff;border-radius:18px;padding:12px 6px;font-weight:800;font-size:12px}.chips .em{display:block;font-size:24px}
.bubble{max-width:85%;align-self:flex-start;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--bg);border-radius:22px 22px 22px 6px;padding:12px 16px;animation:pop .3s}.user{align-self:flex-end;background:var(--pink);color:#fff;border-radius:22px 22px 6px 22px}
.speak{display:block;border:0;background:none;color:var(--green);font-size:12px;font-weight:800;padding:6px 0 0}
.trace{align-self:flex-start;background:var(--mint);color:var(--green);border-radius:99px;padding:5px 12px;font-size:12px;font-weight:700;animation:pop .3s}
.pending,.actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.compose{padding:12px;border-top:2px dashed var(--line)}.row,.line{display:flex;gap:8px;align-items:center}.line{justify-content:space-between;margin:10px 0}
.mic{width:45px;height:45px;flex:none;padding:0}.recording{background:var(--blush);animation:pulse 1s infinite}
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px}.tools select{width:auto;padding:4px 10px;font-size:12px}
.tab{position:absolute;opacity:0}.tabs{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;padding:8px;background:var(--bg);margin:10px;border-radius:22px}
.tabs label{text-align:center;padding:7px 2px;border-radius:16px;cursor:pointer;font-size:12px;transition:background .25s}.tabs span{display:block;font-size:21px}
.pane{display:none;overflow:auto;padding:6px 18px 18px;animation:pop .3s}
#t1:checked~.p1,#t2:checked~.p2,#t3:checked~.p3,#t4:checked~.p4{display:block}
#t1:checked~.tabs [for=t1],#t2:checked~.tabs [for=t2],#t3:checked~.tabs [for=t3],#t4:checked~.tabs [for=t4]{background:#fff;box-shadow:0 3px 10px #5a469622}
#t1:focus-visible~.tabs [for=t1],#t2:focus-visible~.tabs [for=t2],#t3:focus-visible~.tabs [for=t3],#t4:focus-visible~.tabs [for=t4]{outline:3px solid var(--pink)}
.cartrow,.status,.pane .search-list .line{background:var(--bg);border-radius:18px;padding:10px 12px;margin:8px 0}
.cart-empty{text-align:center;padding:26px 8px;color:var(--muted)}.basket{display:block;font-size:44px}.total{font-size:24px}
.bar{height:10px;border-radius:9px;background:var(--line);overflow:hidden}.bar span{display:block;height:100%;background:#48b98a;transition:width .5s}
.wide{width:100%;margin-top:10px}.error{color:#b52f45}.voice-active{background:var(--mint)!important}
.authcover{position:fixed;inset:0;background:#eef0ffe8;backdrop-filter:blur(8px);display:grid;place-items:center;padding:14px;z-index:9}.authcard{width:100%;max-width:450px;max-height:95dvh;overflow:auto;padding:26px;animation:pop .4s}
.field{margin:10px 0}.field label{font-size:12px;font-weight:800}.two{display:grid;grid-template-columns:1fr 1fr;gap:10px}.hidden{display:none!important}
@keyframes pop{from{opacity:0;transform:translateY(8px) scale(.97)}}@keyframes pulse{50%{box-shadow:0 0 0 6px var(--blush)}}
@media(max-width:850px){.app{height:auto}.layout{grid-template-columns:1fr}.chat{height:78dvh}.chips{grid-template-columns:1fr 1fr}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}}
</style></head><body>
'''

BODY = '''<div class="app">
<header class="card"><div class="brand"><div class="face">🍜</div><div class="logo">twiggy<small>Genie’s little kitchen</small></div></div>
<div class="nav"><div><span class="pill" id="profiletag">● Connected</span><div id="profileDetails" class="profile-details"></div></div><button class="btn secondary small" id="voiceToggle">🔊 Voice off</button><button class="btn secondary small" onclick="logout()">Sign out</button></div></header>
<div class="layout">
<main class="card chat"><div class="messages" id="messages"><div class="welcome"><h1>Hungry? Let’s fix that.</h1><p>Tell Genie your craving, mood or budget.</p>
<div class="chips"><button onclick="send('Find a spicy vegetarian meal under ₹300 in 30 minutes')"><span class="em">🌶️</span>Spicy under ₹300</button><button onclick="send('Mujhe kuch tasty veg khana chahiye')"><span class="em">🗣️</span>Try Hinglish</button><button onclick="send('What is my usual order?')"><span class="em">💖</span>My usual</button><button id="contextChip" onclick="send(contextSuggestion)"><span class="em">☀️</span>Today’s pick</button></div><div id="weather" class="foot"></div></div></div>
<form class="compose" id="form"><div class="row"><button class="btn secondary mic" type="button" id="mic" title="Record your voice" aria-label="Record your voice">🎙</button><input id="message" placeholder="What are you craving?" autocomplete="off" maxlength="4000" aria-label="Message"><button class="btn" id="sendBtn" type="submit">Send</button></div>
<div class="tools"><select id="voiceLang" aria-label="Voice language"><option value="en-IN">English (India)</option><option value="hi-IN">Hindi / Hinglish</option></select><select id="voiceMode" aria-label="Voice recognition mode"><option value="gemini">Gemini voice</option><option value="browser">Browser voice</option></select><span class="muted" id="voiceStatus" role="status">Tap the mic, speak, then review your transcript.</span></div></form></main>
<aside class="card side">
<input class="tab" type="radio" name="tab" id="t1" checked><input class="tab" type="radio" name="tab" id="t2"><input class="tab" type="radio" name="tab" id="t3"><input class="tab" type="radio" name="tab" id="t4">
<nav class="tabs"><label for="t1"><span>🛒</span>Cart</label><label for="t2"><span>🍱</span>Dishes</label><label for="t3"><span>👯</span>Group</label><label for="t4"><span>🛵</span>Orders</label></nav>
<section class="pane p1"><div class="line"><h2>Your cart</h2><button class="btn secondary small" onclick="refreshCart()" aria-label="Refresh cart">↻</button></div><div id="cart"><div class="cart-empty"><span class="basket">🛍️</span>Your cart is empty.<br>Ask Genie to find your next meal.</div></div><button class="btn wide" onclick="send('checkout')">Review order</button><p class="foot">Orders are simulated. No real payment.</p></section>
<section class="pane p2"><h2>Explore dishes</h2><div class="row"><input id="query" placeholder="Paneer, biryani…"><button class="btn small" onclick="browse()">Find</button></div><div id="browse" class="search-list"></div></section>
<section class="pane p3"><h2>Group order</h2><p class="muted">Invite friends to add food to a shared cart.</p><div id="group"><button class="btn" onclick="createGroup()">Create group</button></div><div class="line"><input id="joinId" placeholder="Invite ID"><button class="btn small" onclick="joinGroup(document.getElementById('joinId').value.trim())">Join</button></div></section>
<section class="pane p4"><div class="line"><h2>Your orders</h2><button class="btn secondary small" onclick="refreshOrders()" aria-label="Refresh orders">↻</button></div><div id="orders" class="muted">No orders yet.</div></section>
</aside></div></div>
<div class="authcover" id="auth"><div class="card authcard"><div class="face">🍜</div><h1>Good food starts here.</h1><p class="muted">Sign in to discover meals that fit you.</p>
<div class="actions"><button class="btn" id="loginMode" onclick="mode(false)">Log in</button><button class="btn secondary" id="signupMode" onclick="mode(true)">Sign up</button><button class="btn secondary" onclick="demo()">Try demo</button></div>
<form id="authForm"><div class="field"><label for="email">Email</label><input type="email" id="email" required></div><div class="field"><label for="password">Password</label><input type="password" id="password" required minlength="8"></div>
<div class="hidden" id="signupFields"><div class="field"><label>Name</label><input id="name"></div><div class="two"><div class="field"><label>Diet</label><select id="diet"><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></div><div class="field"><label>City</label><select id="city"><option>Bengaluru</option><option>Mumbai</option><option>Delhi</option><option>Hyderabad</option><option>Chennai</option><option>Pune</option></select></div></div><div class="field"><label>Allergens (comma separated)</label><input id="allergens" placeholder="peanuts, milk"></div><div class="field"><label>Delivery address</label><input id="address" placeholder="Your delivery address"></div><div class="two"><div class="field"><label>Budget (₹)</label><input type="number" id="budget" value="500" min="1"></div><div class="field"><label>Delivery location</label><button type="button" class="btn secondary small" onclick="locate()">Use GPS</button><div id="gps" class="foot">City-centre fallback</div></div></div></div>
<button class="btn wide" id="authSubmit">Log in</button><p class="error" id="authError"></p></form></div></div>
'''

if len(sys.argv) != 2:
    sys.exit(__doc__)
path = sys.argv[1]
page = open(path, encoding='utf-8-sig').read()
start = page.find('<script>\nconst $=')
if start < 0:
    start = page.find('<script>\r\nconst $=')
if start < 0:
    sys.exit('Your app script was not found in this file. Nothing changed. Restore the original page first.')
end = page.index('</script>', start) + len('</script>')
shutil.copy(path, path + '.backup')
open(path, 'w', encoding='utf-8').write(HEAD + BODY + page[start:end] + '\n</body></html>\n')
print('Done. Old version saved as ' + path + '.backup')
