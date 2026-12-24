#!/usr/bin/env python3
"""
Builds the Passlyte marketing site.

Thirty-odd pages share one nav, one footer, one stylesheet and one set of
product claims. Writing them by hand is how the last two pages ended up
describing two different products -- one promised per-customer analytics the
other never mentioned, and both quoted different design counts. Everything
factual lives in this file once.

    python3 build.py        -> writes the site into this directory
"""
import json, os, pathlib, re, shutil, html

ROOT = pathlib.Path(__file__).parent
# The lifted set. The source illustrations are shot for use *under* a pass
# scrim, so at tile size on a white page they render as black rectangles.
# build-art.py raises each one's exposure to the point its subject reads.
ART  = 'assets/art/lift640'
ART_SM = 'assets/art/lift320'

# --------------------------------------------------------------------------
# Product truth. Every page draws its claims from here.
# --------------------------------------------------------------------------
PRICE_MONTH   = '₹1,499'
PRICE_PLUS    = '₹399'          # per extra 500 customers
CUSTOMERS_INC = '500'
TRIAL_DAYS    = '14'
REFUND_DAYS   = '30'
PUSH_CAP      = 3               # broadcasts per customer per calendar month
APPLE_PINS    = 10              # locations per pass, Apple's own limit

WA_NUMBER     = '917972717295'  # wa.me wants country code, no plus
CONTACT_EMAIL = 'hello@passlyte.com'

# --------------------------------------------------------------------------
# Trades. The slug is the URL, the art is the card illustration, and every
# one of these gets its own page.
# --------------------------------------------------------------------------
TRADE_H1 = {'cafes': 'Every tenth coffee, on the phone they already carry.', 'restaurants': 'The bill earns points. The card remembers.', 'gyms': 'The membership lives in their wallet.', 'car-washes': 'Five washes in, the sixth is on you.', 'salons': 'Six weeks between visits. The card bridges them.', 'bakeries': 'Quicker than the queue behind them.', 'retail': 'Your branding, their wallet, your customer list.', 'pet-care': 'The groom they book twice a year, remembered.', 'clinics': 'A token that updates itself.', 'hotels': 'The key card they lose. The loyalty card they keep.', 'cinemas': 'A reason to come back before the next release.', 'parking': 'A pass that cannot be left at home.', 'tuition': 'One card for the batch, for the whole term.', 'events': 'One card for the night, and for the next one.', 'transport': 'A commuter pass that changes when the month does.', 'garages': 'The card knows when the service is due.', 'deposits': 'Deposits tracked on the phone, settled at the counter.', 'offices': 'Access and canteen credit on one card.'}

TRADES = [
    ('cafes',        'Cafés',               'loyalty_stamp',         'Every tenth coffee',      'A stamp a visit, a free cup at ten. The commonest card there is, and the one that works.'),
    ('restaurants',  'Restaurants',         'restaurant_loyalty',    'Points on the bill',      'A point a rupee, or a stamp a visit. Works the same at the counter either way.'),
    ('gyms',         'Gyms',                'fitness_membership',    'Membership on the phone', 'The card is the membership. It updates when they renew, and it tells you who stopped coming.'),
    ('car-washes',   'Car washes',          'vehicle_service',       'Every fifth wash free',   'A wash is a visit and a visit is a stamp. No app, no plastic card in the glovebox.'),
    ('salons',       'Salons and spas',     'salon_booking',         'The fifth cut on us',     'Longer gaps between visits is exactly where a card in the pocket earns its keep.'),
    ('bakeries',     'Bakeries',            'coupon_offer',             'Buy ten, get one',        'Fast counter, small basket, high repeat. The card has to be quicker than the queue.'),
    ('retail',       'Retail',              'retail_loyalty',        'Points, tiers, or stamps','Your own branding on the card, your own reward ladder behind it.'),
    ('pet-care',     'Pet care',            'pet_care',              'Grooming visits',        'Appointments weeks apart, so the reminder matters more than the stamp.'),
    ('clinics',      'Clinics',             'clinic_queue',          'The queue, on the phone', 'A token that updates itself instead of a number called across a waiting room.'),
    ('hotels',       'Hotels',              'hotel_stay',            'Stays and member rates',  'The key card they lose, the loyalty card they keep.'),
    ('cinemas',      'Cinemas',             'cinema_ticket',         'Visits and perks',        'A card that comes forward when they are near the screen, not a week after.'),
    ('parking',      'Parking',             'parking_pass',          'Passes and permits',      'A pass that renews on the phone and cannot be left at home.'),
    ('tuition',      'Coaching and tuition','student_id',            'Attendance and terms',    'An identity card for the batch, updated from your end when the term rolls.'),
    ('events',       'Events',              'concert_ticket',        'Entry and returns',       'One card for the night and a reason to come to the next one.'),
    ('transport',    'Travel and transport','rail_ticket',           'Passes that update',      'A commuter pass that changes when the month does.'),
    ('garages',      'Garages and service', 'fleet_compliance',      'Service intervals',       'The card knows when the next service is due. It says so on the lock screen.'),
    ('deposits',     'Refills and deposits','reusable_deposit',      'Deposits and returns',    'A deposit tracked on the phone, settled at the counter.'),
    ('offices',      'Offices and campuses','employee_access',       'Passes for your people',  'Access and canteen credit on one card, revoked from your end the day it needs to be.'),
]

# --------------------------------------------------------------------------
# Feature pages.
# --------------------------------------------------------------------------
FEATURES = [
    ('stamp-cards',  'Stamp cards',   'loyalty_stamp',      'Buy ten, get one free. One scan a visit.'),
    ('points-cards', 'Points cards',  'restaurant_loyalty', 'A point a rupee, with the reward levels you set.'),
    ('memberships',  'Memberships',   'fitness_membership', 'Tiers, renewals and access, on a card they keep.'),
    ('push',         'Push messages', 'coupon_offer',       f'Straight to the lock screen. {PUSH_CAP} a month per customer, on purpose.'),
    ('near-you',     'Near your shop','tourism_passport',   'What Apple and Google actually do, and what they do not.'),
    ('counter',      'At the counter','queue_ticket',       'Built for a staff member with a queue behind them.'),
    ('analytics',    'What you see',  'retail_loyalty',     'Who came back, who went quiet, what it is worth.'),
    ('posters',      'Counter posters','gift_card',         'Print-ready QR posters with your name on them.'),
]

NAV = [
    ('Features', '/features/'),
    ('Trades',   '/for/'),
    ('Pricing',  '/pricing.html'),
    ('Research', '/research/'),
]

# --------------------------------------------------------------------------
def e(s):
    return html.escape(str(s), quote=False)

def icon(name, size=15):
    d = {
      'check':'<polyline points="20 6 9 17 4 12"/>',
      'bolt':'<path d="M13 2 3 14h8l-1 8 10-12h-8l1-8Z"/>',
      'pin':'<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
      'phone':'<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/>',
      'arrow':'<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
      'shield':'<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/>',
      # A glyph that reads as a code, not a code: four corner blocks, no
      # payload. Nothing here is scannable and nothing is meant to be.
      'qr':'<rect x="3" y="3" width="7" height="7" rx="1"/>'
           '<rect x="14" y="3" width="7" height="7" rx="1"/>'
           '<rect x="3" y="14" width="7" height="7" rx="1"/>'
           '<path d="M14 14h3v3h-3zM20 20h1M17 21v-1"/>',
      'wallet':'<rect x="2.5" y="5.5" width="19" height="14" rx="2.5"/>'
               '<path d="M2.5 10h19"/><circle cx="17.5" cy="15" r="1.3"/>',
      'bell':'<path d="M18 9a6 6 0 1 0-12 0c0 6-2 7-2 7h16s-2-1-2-7Z"/>'
             '<path d="M10.5 20a2 2 0 0 0 3 0"/>',
    }[name]
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2.1" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{d}</svg>')

def rel(depth):
    """Path prefix back to the site root."""
    return '../' * depth if depth else ''

def shell(*, title, desc, body, depth=0, current=None, extra_head='',
          nav_dark=False):
    """The page frame.

    nav_dark is for a page whose hero runs up behind the navigation, which the
    home page does. The two wordmarks are named for the background they sit
    ON, not for their own colour: logo-light.webp is the dark mark for light
    backgrounds (mean luminance 69/255) and logo.webp is the pale one for dark
    backgrounds (192/255). Floating the normal bar over a navy hero therefore
    hides the wordmark completely, which is exactly what it did.
    """
    r = rel(depth)
    home = r if r else './'
    CUR = ' aria-current="page"'

    def navlink(label, href, cls=''):
        mark = CUR if current == href else ''
        # r is '' at the root and '../' deeper. Joining the raw href gave a
        # root-relative '/for/' at depth 0 while every other link on the site
        # is relative -- that only works served from a domain root.
        return '<a href="' + r + href.lstrip('/') + '"' + mark + '>' + e(label) + '</a>'

    nav_links    = ''.join(navlink(l, h) for l, h in NAV)
    drawer_links = ''.join(navlink(l, h) for l, h in NAV)

    nav_cls = ' nav-over' if nav_dark else ''
    # The bar is sticky and turns solid white once scrolled (site.js adds
    # .stuck). A page whose hero sits behind it therefore needs BOTH marks:
    # the pale one while it floats over the dark hero, the dark one once the
    # bar is white. Shipping only one leaves the wordmark invisible at one
    # end of the scroll or the other. CSS does the swap, so there is no JS
    # and no flash.
    def _logo(f, cls=''):
        c = f' class="{cls}"' if cls else ''
        return (f'<img src="{r}assets/brand/{f}" alt="Passlyte" '
                f'width="540" height="143"{c} />')
    nav_logo = (_logo('logo.webp', 'logo-dark-bg') + _logo('logo-light.webp', 'logo-light-bg')
                if nav_dark else _logo('logo-light.webp'))

    foot_trades = ''.join(
        f'<li><a href="{r}for/{s}.html">{e(n)}</a></li>' for s, n, *_ in TRADES[:7])
    foot_features = ''.join(
        f'<li><a href="{r}features/{s}.html">{e(n)}</a></li>' for s, n, *_ in FEATURES[:6])

    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{e(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}" />
<link rel="icon" href="{r}assets/brand/favicon.png" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;600;700&family=Figtree:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
<link rel="stylesheet" href="{r}assets/site.css" />
<script>document.documentElement.className+=' js'</script>
{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav{nav_cls}" id="nav">
  <div class="wrap nav-in">
    <a class="nav-logo" href="{home}" aria-label="Passlyte home">
      {nav_logo}
    </a>
    <nav class="nav-links" aria-label="Main">{nav_links}</nav>
    <div class="nav-cta">
      <a class="btn btn-ghost" href="{r}getting-started.html">How to start</a>
      <a class="btn btn-primary" href="{r}pricing.html">See the price</a>
      <button class="nav-toggle" id="navBtn" aria-label="Menu" aria-expanded="false" aria-controls="drawer"><span></span></button>
    </div>
  </div>
</header>
<div class="drawer" id="drawer">
  <div class="wrap">
    <nav aria-label="Mobile">{drawer_links}</nav>
    <a class="btn btn-primary" href="{r}pricing.html">See the price</a>
    <a class="btn btn-ghost" href="{r}getting-started.html" style="margin-top:10px">How to start</a>
  </div>
</div>
<main id="main">
{body}
</main>
<footer class="foot">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <img src="{r}assets/brand/logo.webp" alt="Passlyte" width="540" height="143" style="height:26px;width:auto;margin-bottom:14px" />
        <p class="small" style="max-width:34ch;color:rgba(255,255,255,.72)">Loyalty cards that live in Apple Wallet and Google Wallet. Built in Pune, for shops in India.</p>
        <p class="small" style="margin-top:14px"><a href="https://wa.me/{WA_NUMBER}">WhatsApp us</a> · <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></p>
      </div>
      <div><h4>Product</h4><ul>{foot_features}<li><a href="{r}features/">All features</a></li></ul></div>
      <div><h4>Trades</h4><ul>{foot_trades}<li><a href="{r}for/">All trades</a></li></ul></div>
      <div><h4>More</h4><ul>
        <li><a href="{r}pricing.html">Pricing</a></li>
        <li><a href="{r}getting-started.html">Getting started</a></li>
        <li><a href="{r}research/">Research</a></li>
        <li><a href="{r}research/india-loyalty-statistics.html">India statistics</a></li>
      </ul></div>
    </div>
    <div class="foot-base">
      <span>© 2026 Passlyte. Apple Wallet and Google Wallet are trademarks of their respective owners.</span>
      <span>Made in Pune</span>
    </div>
  </div>
</footer>
<script src="{r}assets/site.js" defer></script>
</body>
</html>
"""


# --------------------------------------------------------------------------
# Reusable blocks
# --------------------------------------------------------------------------
# Art chosen per trade for the grid. Merchants brand their own passes, so the
# grid shows the styles that actually differ rather than sixteen of one look.
CARD_ART = {
    # One designed card per trade, all drawn in the same register so the grid
    # reads as a set. The night photographs they replaced were interchangeable:
    # a dark image of a thing, with the trade named underneath.
    'loyalty_stamp':      'loyalty_stamp--tapri-neon',
    'restaurant_loyalty': 'restaurant_loyalty--set',
    'fitness_membership': 'fitness_membership--set',
    'vehicle_service':    'vehicle_service--set',
    'salon_booking':      'salon_booking--set',
    'coupon_offer':       'coupon_offer--set',
    'retail_loyalty':     'retail_loyalty--set',
    'pet_care':           'pet_care--set',
    'clinic_queue':       'clinic_queue--set',
    'hotel_stay':         'hotel_stay--set',
    'cinema_ticket':      'cinema_ticket--set',
    'parking_pass':       'parking_pass--set',
    'student_id':         'student_id--set',
    'concert_ticket':     'concert_ticket--set',
    'rail_ticket':        'rail_ticket--set',
    'fleet_compliance':   'fleet_compliance--set',
    'reusable_deposit':   'reusable_deposit--set',
    'employee_access':    'employee_access--set',
    'tourism_passport':   'tourism_passport--set',
}

# The feature pages get their own cards in the same set.
FEATURE_ART = {
    'stamp-cards':  'feat_stamp--set',
    'points-cards': 'feat_points--set',
    'memberships':  'feat_member--set',
    'push':         'feat_push--set',
    'near-you':     'tourism_passport--set',
    'counter':      'feat_counter--set',
    'analytics':    'feat_analytics--set',
    'posters':      'feat_posters--set',
}

# Illustrated explainer scenes, used behind the infographic blocks.
SCENE = 'assets/art/scene'
SCENE_SM = 'assets/art/scene320'

STAMP_FILL = {'loyalty_stamp':4,'restaurant_loyalty':3,'fitness_membership':5,'salon_booking':2,
              'coupon_offer':4,'retail_loyalty':3,'clinic_queue':1,'hotel_stay':2,'cinema_ticket':4,
              'parking_pass':3,'student_id':5,'concert_ticket':2,'rail_ticket':3,
              'fleet_compliance':4,'reusable_deposit':5,'employee_access':3,
              'vehicle_service':4,'pet_care':2,'tourism_passport':3}


def mini_card(slug, name, art, href, depth=0):
    """A trade tile that reads as a pass: same structure, the merchant's art."""
    up = '../' * depth
    file = CARD_ART.get(art) or FEATURE_ART.get(art) or f'{art}--set'
    on = STAMP_FILL.get(art, 3)
    dots = ''.join(f'<i class="on"></i>' if i < on else '<i></i>' for i in range(6))
    return f"""<a class="mini-pass rv" href="{href}">
  <img src="{up}{ART_SM}/{file}.webp" alt="" loading="lazy" width="320" height="213" />
  <div class="mini-in">
    <div class="mini-name">{e(name)}</div>
    <div class="mini-stamps">{dots}</div>
  </div></a>"""


# Six genuinely different pass designs. The point of this section is that the
# card carries the shop's own look, so showing six variations of one dark
# photograph argued against the headline above it.
SHOWCASE = [
    ('loyalty_stamp--tapri-neon',   'Rivet Coffee',       'RC', 'Every tenth chai free',  4, 'cafes'),
    ('restaurant_loyalty--set',    'Copper Pot Kitchen', 'CP', 'Points on every bill',   3, 'restaurants'),
    ('fitness_membership--set',    'Iron Yard Fitness',  'IY', 'Membership on the phone',5, 'gyms'),
    ('coupon_offer--set',          'Sunrise Bakery',     'SB', 'Buy ten, get one',       4, 'bakeries'),
    ('concert_ticket--set',        'Marquee Events',     'ME', 'Entry pass, no printout',2, 'events'),
    ('student_id--set',            "Scholar's Desk",     'SD', 'Attendance and fees',    5, 'tuition'),
]


def design_card(file, shop, initials, reward, on, href, depth=0):
    up = '../' * depth
    dots = ''.join('<i class="on"></i>' if i < on else '<i></i>' for i in range(6))
    return f"""<a class="design-card rv" href="{up}for/{href}.html">
  <img src="{up}{ART_SM}/{file}.webp" alt="" loading="lazy" width="320" height="213" />
  <div class="dc-in">
    <div class="dc-top"><span class="dc-mark">{e(initials)}</span><span class="dc-shop">{e(shop)}</span></div>
    <div class="dc-foot">
      <span class="dc-reward">{e(reward)}</span>
      <span class="dc-stamps">{dots}</span>
    </div>
  </div></a>"""


# --------------------------------------------------------------------------
# Scroll demos
# --------------------------------------------------------------------------
# A decorative QR-shaped pattern. It is NOT a real code and nothing can scan
# it -- finder squares in three corners so it reads as a QR at a glance, and
# a fixed filler pattern inside. Captioned as a demo wherever it appears.
_QR_ON = {
    (0,0),(0,1),(0,2),(1,0),(1,2),(2,0),(2,1),(2,2),
    (0,4),(0,5),(0,6),(1,4),(1,6),(2,4),(2,5),(2,6),
    (4,0),(4,1),(4,2),(5,0),(5,2),(6,0),(6,1),(6,2),
    (3,3),(4,4),(5,5),(6,6),(3,5),(5,3),(4,6),(6,4),(6,6),(5,6),
}


def demo_qr():
    cells = ''.join(
        '<i></i>' if (r, c) in _QR_ON else '<i class="o"></i>'
        for r in range(7) for c in range(7))
    return f'<div class="qr" aria-hidden="true">{cells}</div>'


def sx_pass(file, shop='Rivet Coffee', initials='RC', depth=0, goal=10, wallet=True):
    """The pass inside a scroll sequence. JS drives the dots.

    The passes underneath are the point of the whole pitch -- the card lands
    where the customer already keeps their tickets -- so the screen shows the
    wallet rather than one card floating in the dark.
    """
    up = '../' * depth
    dots = ''.join('<i></i>' for _ in range(goal))
    under = ('<div class="wallet">'
             '<div class="peek"><span class="d"></span><span class="l">Boarding pass</span></div>'
             '<div class="peek"><span class="d"></span><span class="l">Metro card</span></div>'
             '<div class="peek"><span class="d"></span><span class="l">Cinema ticket</span></div>'
             '</div>') if wallet else ''
    return f'''<div class="wallet-head">Wallet</div><div class="sx-pass">
  <img src="{up}{ART_SM}/{file}.webp" alt="" loading="lazy" width="320" height="213" />
  <div class="sx-in">
    <div class="sx-shop"><span class="m">{e(initials)}</span>{e(shop)}</div>
    <div>
      <div class="sx-dots" data-dots>{dots}</div>
      <div class="sx-foot">
        <span data-reward>Scan to start</span>
        <span class="sx-count" data-count>0/{goal}</span>
      </div>
    </div>
  </div>
</div>{under}'''


def steps_block(items):
    return '<ol class="sx">' + ''.join(
        f'<li data-i="{i}"><span class="n">{i+1}</span><b>{e(h)}</b><span>{e(c)}</span></li>'
        for i, (h, c) in enumerate(items)) + '</ol>'


def scroller_how(depth=0):
    """Pinned sequence: scan, stamp, update. The whole product in one screen."""
    steps = [
        ('They scan the QR on your counter',
         'Exactly like a UPI scan. One tap and the card is saved. No app, no form, no email address.'),
        ('Your staff scan it back',
         'Any phone does it. The stamp goes up while the customer is still standing there.'),
        ('The card updates itself',
         'Change the reward or your branding from your laptop. Every card already issued changes with it.'),
    ]
    return f'''
<section class="scroller band band-2" data-demo="how" style="--scroll-len:320vh">
  <div class="stage">
    <div class="wrap stage-grid">
      <div>
        <h2>Three things happen. That is the whole product.</h2>
        {steps_block(steps)}
      </div>
      <div>
        <div class="screen" data-step="0">
          <div class="panel" data-p="0">
            {demo_qr()}
            <p class="qr-note">A demo pattern, not a real code.</p>
          </div>
          <div class="panel" data-p="1">{sx_pass('loyalty_stamp--tapri-neon', depth=depth)}</div>
          <div class="panel" data-p="2">
            {sx_pass('loyalty_stamp--tapri-neon', depth=depth)}
            <p class="qr-note">Reward changed from your end. Their card followed.</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>'''


def scroller_near(depth=0, truth=True):
    """Pinned sequence for the location feature, with the honest caveat kept
    inside the demo rather than hidden in a paragraph under it.

    The feature page carries its own, fuller version of that caveat, so it
    asks for truth=False rather than printing the same box twice.
    """
    steps = [
        ('You pin your branches',
         f'Up to {APPLE_PINS} locations on the card. That is the platform limit, not ours.'),
        ('They come near one',
         'The phone works this out on the handset. Nothing is sent to us, and we never see where anybody is.'),
        ('The phone may bring the card forward',
         'May. The phone decides whether to show it, and on iPhone it makes no sound at all.'),
    ]
    truth_box = ('''<div class="truth" style="margin-top:24px">
          <h3>What this is not</h3>
          <p>It is not a geofence you control, and we will not sell it as one. We cannot even tell you it
          fired &mdash; the phone never tells us either.
          <a href="''' + ('../' * depth) + '''features/near-you.html">The whole mechanism, plainly</a>.</p>
        </div>''') if truth else ''
    return f'''
<section class="scroller" data-demo="near" id="near" style="--scroll-len:300vh">
  <div class="stage">
    <div class="wrap stage-grid">
      <div>
        <h2>Near your shop, the card comes forward on its own.</h2>
        {steps_block(steps)}
{truth_box}
      </div>
      <div>
        <div class="screen" data-step="0">
          <div class="panel on" data-p="0" style="justify-content:flex-start">
            <div class="lock-time">9:41</div>
            <div class="lock-date">Tuesday 24 December</div>
            <div class="lock-slot">
              <div class="lock-card">
                <span class="m">RC</span>
                <span><span class="t">Rivet Coffee</span>
                <span class="s">7 of 10 &middot; three to a free coffee</span></span>
              </div>
            </div>
          </div>
        </div>
        <p class="qr-note" style="color:var(--muted);margin-top:14px">An illustration of the lock screen. On iPhone this is silent.</p>
      </div>
    </div>
  </div>
</section>'''


def pass_card(shop='Rivet Coffee', initials='RC', art='loyalty_stamp',
              filled=7, goal=10, reward='Free coffee at 10', interactive=False):
    stamps = ''
    for i in range(goal):
        on = ' on' if i < filled else ''
        stamps += f'<div class="stamp{on}" data-i="{i}">{icon("check", 12) if i < filled else ""}</div>'
    return f'''<div class="pass" id="passCard">
  <div class="pass-art" style="background-image:url('{ART}/{CARD_ART.get(art, art)}.webp')"></div>
  <div class="pass-scrim"></div>
  <div class="pass-in">
    <div class="pass-top"><div class="pass-mark">{e(initials)}</div><div class="pass-shop">{e(shop)}</div></div>
    <div>
      <div class="pass-label">Stamps</div>
      <div class="stamps" id="stamps">{stamps}</div>
    </div>
    <div class="pass-foot">
      <div class="pass-reward" id="passReward">{e(reward)}</div>
      <div class="pass-count" id="passCount">{filled}/{goal}</div>
    </div>
  </div>
</div>'''


def faq_block(items):
    rows = ''
    for i, (q, a) in enumerate(items):
        openattr = ' open' if i == 0 else ''
        rows += f'<details{openattr}><summary>{e(q)}</summary><div class="a">{a}</div></details>'
    return f'<div class="faq">{rows}</div>'


def cta_band(r=''):
    return f'''<section class="band band-ink">
  <div class="wrap" style="text-align:center;max-width:720px">
    <h2 style="color:#fff">Put a card in the pocket that is already in your queue.</h2>
    <p class="lede" style="margin:0 auto 26px">{TRIAL_DAYS} days free. {REFUND_DAYS} days to change your mind after that. Your logo on the card the first day.</p>
    <div class="btn-row" style="justify-content:center">
      <a class="btn btn-primary" href="{r}pricing.html">See the price {icon('arrow')}</a>
      <a class="btn btn-ghost" style="color:#fff;border-color:rgba(255,255,255,.3)" href="https://wa.me/{WA_NUMBER}">Ask on WhatsApp</a>
    </div>
  </div>
</section>'''


# --------------------------------------------------------------------------
# Home
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# Infographics
# --------------------------------------------------------------------------
# The illustrations are generated; every word on them is set in HTML on top.
# Lettering baked into a generated image comes out malformed, cannot be read
# by a screen reader, cannot be translated, and cannot be corrected without
# paying to redraw the picture. So the art carries no text at all.

def info_steps(title, lede, items, depth=0, band='band band-2'):
    """A numbered infographic: illustrated panels, words set over them."""
    up = '../' * depth
    cells = ''
    for i, (scene, head, body) in enumerate(items, 1):
        cells += f'''<figure class="info rv">
  <img src="{up}{SCENE_SM}/{scene}.webp" alt="" loading="lazy" width="480" height="270" />
  <figcaption>
    <span class="info-n">{i}</span>
    <strong>{md_inline(head)}</strong>
    <p>{md_inline(body)}</p>
  </figcaption></figure>'''
    return f'''
<section class="{band}"><div class="wrap">
  <div class="sec-head"><h2>{md_inline(title)}</h2><p class="lede">{md_inline(lede)}</p></div>
  <div class="info-grid">{cells}</div>
</div></section>'''


def scene_band(title, body, scene, points, depth=0, band='', flip=False):
    """One wide illustration beside a short argument."""
    up = '../' * depth
    pts = ''.join(f'<li><strong>{md_inline(h)}</strong> {md_inline(p)}</li>' for h, p in points)
    art = f'''<div class="scene-art">
  <img src="{up}{SCENE}/{scene}.webp" alt="" loading="lazy" width="960" height="540" /></div>'''
    txt = f'''<div><h2>{md_inline(title)}</h2>
  <p class="lede">{md_inline(body)}</p>
  <ul class="scene-pts">{pts}</ul></div>'''
    inner = (art + txt) if flip else (txt + art)
    return f'''
<section class="{band}"><div class="wrap">
  <div class="scene-grid{' flip' if flip else ''}">{inner}</div>
</div></section>'''


def page_404():
    """CloudFront serves this for any miss, keeping the URL the visitor typed.

    That means a 404 at /for/nonsense is rendered from /404.html while the
    browser still thinks it is two levels deep, so every relative path in it
    would resolve against the wrong folder. The links are rewritten to be
    root-absolute below, which is safe here because this site is served from
    the root of its own domain.
    """
    body = '''
<section class="hero" style="padding-bottom:var(--gap)">
  <div class="wrap" style="max-width:720px">
    <p class="eyebrow">404</p>
    <h1>That page is not here.</h1>
    <p class="lede">The link may be old, or we may have moved it. The pages below cover
    everything on this site.</p>
    <div class="btn-row" style="margin-top:28px">
      <a class="btn btn-primary" href="/">Start at the beginning</a>
      <a class="btn btn-ghost" href="/for/">Find your trade</a>
    </div>
    <ul style="list-style:none;padding:0;margin:34px 0 0;display:flex;flex-wrap:wrap;
               gap:10px 22px;font-size:16px;font-weight:600">
      <li><a href="/features/">What the card does</a></li>
      <li><a href="/pricing.html">Pricing</a></li>
      <li><a href="/getting-started.html">How to start</a></li>
      <li><a href="/research/">The research</a></li>
    </ul>
  </div>
</section>
'''
    html_out = shell(title='Not found | Passlyte',
                     desc='That page is not here.', body=body, depth=0)
    return re.sub(r'(href|src)="(?!https?:|//|#|mailto:|tel:|data:|/)', r'\1="/', html_out)


def page_home():
    tiles = ''.join(design_card(f, shop, ini, rw, on, href)
                    for f, shop, ini, rw, on, href in SHOWCASE)

    trade_tiles = ''.join(
        mini_card(slug, name, art, f'for/{slug}.html', depth=0)
        for slug, name, art, head, blurb in TRADES)

    steps = [
        ('They scan the QR on your counter',
         'Exactly like a UPI scan. One tap and the card is saved. No app, no form, no email address.'),
        ('Your staff scan it back',
         'Any phone does it. The stamp goes up while the customer is still standing there.'),
        ('The card updates itself',
         'Change the reward or your branding from your laptop. Every card already issued changes with it.'),
    ]
    step_html = ''
    for i, (h, p) in enumerate(steps, 1):
        step_html += f'<div class="step rv"><div class="step-n">{i}</div><h3>{e(h)}</h3><p>{e(p)}</p></div>'

    owner = [
        ('Who came back', 'Names, visit counts, days between visits. Not a guess from the till roll.'),
        ('Who went quiet', 'The regular who has not come in for six weeks — listed before you notice it yourself.'),
        ('What a reward costs', 'Rewards claimed against visits earned, per shop, per month.'),
    ]
    owner_html = ''
    for h, p in owner:
        owner_html += f'<div class="card rv"><h3>{e(h)}</h3><p class="small" style="margin:0">{e(p)}</p></div>'

    cmp_rows = [
        ('Getting it to them', 'Printed, handed over', 'They install an app first', 'One scan, into the wallet they have'),
        ('When they lose it',  'It is gone, and so is the count', 'They reinstall and start again', 'It is on the phone. Nothing to lose'),
        ('Reaching them after','You cannot', 'Push, if they allowed it', f'Lock screen, {PUSH_CAP} a month per person'),
        ('What you learn',     'Nothing', 'Whatever you built', 'Visits, gaps, rewards, per branch'),
        ('What it costs you',  'Printing, every time', 'A developer and a store listing', f'{PRICE_MONTH} a month, per shop'),
    ]
    rows = ''
    for label, paper, app, us in cmp_rows:
        rows += (f'<tr><th scope="row">{e(label)}</th>'
                 f'<td data-h="Paper card">{e(paper)}</td>'
                 f'<td data-h="Your own app">{e(app)}</td>'
                 f'<td class="us" data-h="Passlyte">{e(us)}</td></tr>')

    faqs = [
        ('Does my customer need an app?',
         '<p>No. Apple Wallet and Google Wallet are already on the phone. The card goes in there, beside their tickets.</p>'),
        ('Do I need a new till?',
         '<p>No. Your staff use the phone in their pocket. Nothing to install, nothing to plug in.</p>'),
        ('What does it cost?',
         f'<p>{PRICE_MONTH} a month per shop, {CUSTOMERS_INC} customers included, then {PRICE_PLUS} per {CUSTOMERS_INC}. {TRIAL_DAYS} days free, {REFUND_DAYS} days to get your money back. <a href="pricing.html">Full pricing</a>.</p>'),
        ('Will it ping them when they walk past?',
         f'<p>Not the way it is usually sold. You pin up to {APPLE_PINS} locations and the phone decides — silently on iPhone, and on Android only if the customer allowed always-on location. <a href="features/near-you.html">What it actually does</a>.</p>'),
        ('Whose customer list is it?',
         '<p>Yours. Export it in full, whenever you like, and take it with you if you leave.</p>'),
    ]

    body = f'''
<section class="ref-hero">
  <div class="ref-hero-bg" aria-hidden="true"></div>
  <div class="wrap ref-hero-grid">
    <div class="ref-hero-copy">
      <p class="ref-eyebrow">For shops, gyms, cafés and more</p>
      <h1>Turn one-time visitors into <em>repeat customers.</em></h1>
      <p class="ref-lede">A loyalty card in Apple Wallet and Google Wallet. Your customer
      already scans a QR code to pay you; this is the same motion. One scan and the card
      sits next to their train ticket, counting itself every visit.</p>
      <div class="btn-row">
        <a class="btn btn-primary" href="pricing.html">Start the free {TRIAL_DAYS} days {icon('arrow')}</a>
        <a class="btn btn-ghost" href="getting-started.html">How it works</a>
      </div>
      <div class="hero-facts">
        <span>{icon('check')} No app for them to install</span>
        <span>{icon('check')} Nothing new at your till</span>
        <span>{icon('check')} {TRIAL_DAYS} days free</span>
      </div>
    </div>
    <div class="ref-hero-visual">
      <div class="ref-phone">
        <div class="phone-island" aria-hidden="true"></div>
        <div class="phone-top"><span>9:41</span><span class="phone-status" aria-hidden="true"></span></div>
        <div class="wallet-label">Wallet</div>
        {pass_card(interactive=True)}
        <div class="wallet-qr">{icon('qr', 20)}<small>Scan to earn a stamp</small></div>
        <div class="wallet-home" aria-hidden="true"></div>
      </div>
      <div class="wallet-callout callout-apple">{icon('wallet', 17)}<span><b>Add to</b>Apple Wallet</span></div>
      <div class="wallet-callout callout-google">{icon('wallet', 17)}<span><b>Add to</b>Google Wallet</span></div>
    </div>
  </div>
  <!-- Outside .ref-hero-visual on purpose: inside it, this row sat on top of
       the artwork and ran off the right edge at 1143px. -->
  <div class="wrap demo-row">
    <button class="btn btn-ghost" id="tap" type="button">Try it — add a stamp</button>
    <span class="demo-note">A demo card, not a real one.</span>
  </div>
</section>

<section class="benefit-strip band">
  <div class="wrap benefit-grid">
    <div><span class="benefit-icon">{icon('qr', 20)}</span><b>One scan to join</b>
      <p>A code by your till. No app, no account, no form to fill in.</p></div>
    <div><span class="benefit-icon">{icon('wallet', 20)}</span><b>Both wallets</b>
      <p>Apple Wallet and Google Wallet, from the same sign-up page.</p></div>
    <div><span class="benefit-icon">{icon('bell', 20)}</span><b>{PUSH_CAP} messages a month</b>
      <p>A hard cap, per customer. Stamps are never capped.</p></div>
    <div><span class="benefit-icon">{icon('pin', 20)}</span><b>Near your shop</b>
      <p>The card can surface on the lock screen nearby. Apple and Google decide when.</p></div>
  </div>
</section>

{scroller_how()}

{info_steps('From the poster on your counter to the reward in their hand.',
  'Four steps. The customer downloads nothing and your staff learn nothing new.',
  [('ex_join', 'They scan your poster',
    'A code on the counter. It opens the card in the wallet they already have — no app store, no sign-up form, no password.'),
   ('ex_wallet', 'The card sits with their tickets',
    'Next to the boarding passes and metro cards. Not buried in a folder of apps they opened once.'),
   ('ex_scan', 'Your staff scan it at the till',
    'A web page on the phone in their pocket. About a second, and the queue keeps moving.'),
   ('ex_reward', 'The reward lands, and it resets',
    'The count goes up on their phone while they are still in front of you. On the tenth, the reward is simply there.')])}

<section class="band band-3">
  <div class="wrap">
    <div class="sec-head"><h2>Your customer is already doing this.</h2></div>
    <div class="proof">
      <div class="rv">
        <div class="proof-fig"><span data-tally="96">96</span><span class="u">%</span></div>
        <p>of India&rsquo;s internet runs over a mobile network, not a fixed line. The phone is the only screen that matters.</p>
      </div>
      <div class="rv">
        <div class="proof-fig"><span data-tally="2471">2,471</span><span class="u">crore</span></div>
        <p>UPI payments in one month. Scanning a QR at a counter is not a new habit you have to teach anybody.</p>
      </div>
      <div class="rv">
        <div class="proof-fig"><span data-tally="109">109</span><span class="u">crore</span></div>
        <p>internet subscriptions in India — and both wallets already ship on those phones.</p>
      </div>
    </div>
    <p class="small proof-src"><a class="more-link" href="research/india-loyalty-statistics.html">Every figure, quoted and linked &rarr;</a></p>
  </div>
</section>

<section>
  <div class="wrap">
    <div class="sec-head"><h2>Your shop&rsquo;s name in their wallet. Not ours.</h2>
      <p class="lede">Pick a design, put your name and colours on it. What the customer opens is your shop — not a software logo with your name squeezed in a corner.</p></div>
    <div class="grid g3">{tiles}</div>
    <p class="small" style="margin-top:20px"><a class="more-link" href="for/">See all {len(TRADES)} trades →</a></p>
  </div>
</section>

<section class="band band-2">
  <div class="wrap">
    <div class="sec-head"><h2>A card they keep is a customer you can count.</h2></div>
    <div class="grid g3">{owner_html}</div>
  </div>
</section>

{scroller_near()}

<section class="band band-2">
  <div class="wrap">
    <div class="sec-head"><h2>{PUSH_CAP} a month. Stamps do not count towards it.</h2>
      <p class="lede">One broadcast reaches every customer holding your card. You get {PUSH_CAP} per customer per month, then we stop you. Stamps and rewards are uncapped — that is the card working, not you talking.</p></div>
    <div class="truth"><h3>Why the limit is the feature</h3>
      <p>Every competitor on this page sells &ldquo;unlimited push&rdquo;. Google&rsquo;s own documentation caps push-triggering messages at three in any 24 hours and returns an error on the fourth, so unlimited was never Google&rsquo;s to offer. Our cap is lower and it is monthly, because a card that pings somebody every other day is a card they delete. <a href="research/india-loyalty-statistics.html#s11">Both quotes, from the platform docs</a>.</p></div>
    <p class="small" style="margin-top:18px"><a class="more-link" href="features/push.html">How messages work →</a></p>
  </div>
</section>

{scene_band('Two rung. One left. Then nothing until the month turns.',
  'The cap is per customer, per calendar month, and it is counted by us rather than trusted to you. When it is spent the button is gone.',
  'ex_three',
  [('Stamps are not messages.', 'Scanning a card, adding a stamp, unlocking a reward — none of it touches the count.'),
   ('It is the customer’s cap, not yours.', 'A customer who joined today has their own three, whatever you sent last week.'),
   ('Lock-screen, not a marketing blast.', 'A short line on the phone they are already holding. That is the whole format.')])}

<section>
  <div class="wrap">
    <div class="sec-head"><h2>Pick your trade.</h2></div>
    <div class="trade-grid">{trade_tiles}</div>
  </div>
</section>

{scene_band('The punch card already works. It just cannot tell you anything.',
  'Nobody is replacing a paper card because paper is broken. They are replacing it because a drawer full of stamped cards is a year of customer behaviour you never got to read.',
  'ex_paper',
  [('It cannot be left at home.', 'The phone is already in their hand at the counter.'),
   ('It cannot be forged.', 'A stamp is a scan against your own record, not an ink mark anyone can copy.'),
   ('It counts for you.', 'Who comes weekly, who has gone quiet, what a reward costs you — none of which a paper card could ever say.')],
  flip=True)}

<section class="band band-2">
  <div class="wrap">
    <div class="sec-head"><h2>Paper, your own app, or the wallet they already use.</h2></div>
    <div class="cmp-wrap"><table class="cmp">
      <thead><tr><th scope="col">&nbsp;</th><th scope="col">Paper card</th><th scope="col">Your own app</th><th scope="col" class="us">Passlyte</th></tr></thead>
      <tbody>{rows}</tbody>
    </table></div>
  </div>
</section>

<section>
  <div class="wrap" style="max-width:860px">
    <div class="sec-head"><h2>The ones every owner asks first.</h2></div>
    {faq_block(faqs)}
  </div>
</section>

{cta_band()}
'''
    return shell(
        title='Passlyte — Apple & Google Wallet loyalty cards for Indian shops',
        desc=('Digital loyalty cards that live in Apple Wallet and Google Wallet. '
              'No app for your customers, nothing new at your till. '
              f'{PRICE_MONTH} a month per shop.'),
        body=body, depth=0, nav_dark=True)


# --------------------------------------------------------------------------
# Pricing
# --------------------------------------------------------------------------
def page_pricing():
    included = [
        'Your card in Apple Wallet and Google Wallet',
        f'{CUSTOMERS_INC} customers included, then {PRICE_PLUS} per {CUSTOMERS_INC} more',
        'Your logo and your colours on the card',
        f'Lock-screen messages, {PUSH_CAP} per customer per month',
        'Welcome, reward-ready and win-back messages, sent on their own',
        'Stamp from any phone by scanning the customer’s card',
        'A sign-up link and a printable QR poster for your counter',
        'Separate logins for your staff and your managers',
        'What you see: visits, gaps, rewards, per branch',
        'Export your whole customer list, any time',
    ]
    li = ''.join(f'<li>{icon("check")}<span>{e(x)}</span></li>' for x in included)

    ent = [
        'Volume pricing across every branch',
        'One invoice for the group',
        'Help rolling it out branch by branch',
    ]
    eli = ''.join(f'<li>{icon("check")}<span>{e(x)}</span></li>' for x in ent)

    faqs = [
        ('Is there a setup fee?', '<p>No. The price on this page is the whole price.</p>'),
        ('Do you take a cut of what I sell?', '<p>No commission, and no charge per card issued. A flat monthly fee per shop.</p>'),
        ('What if it does not work for me?',
         f'<p>{TRIAL_DAYS} days free before you pay anything, and {REFUND_DAYS} days after you subscribe to ask for your money back. Cancel from your billing page whenever you like.</p>'),
        ('I have more than one shop.',
         '<p>Each branch is its own line on the bill, and the price falls as you add them. Get in touch and we will tell you exactly what your group costs before you commit.</p>'),
        ('Is GST included?', '<p>GST is added at the current rate on your invoice, and the invoice carries your GSTIN.</p>'),
    ]

    body = f'''
<section class="hero" style="padding-bottom:0">
  <div class="wrap" style="max-width:760px">
    <h1>{TRIAL_DAYS} days free. Then one flat fee a month.</h1>
    <p class="lede">Per shop, in rupees, with the number on the page. No commission on what you sell and no charge per card issued.</p>
  </div>
</section>

<section>
  <div class="wrap">
    <div class="grid g2" style="align-items:start">
      <div class="price-card">
        <p class="eyebrow" style="margin-bottom:6px">Standard</p>
        <div class="price-fig"><span class="mono">{PRICE_MONTH}</span><small>/ month, per shop</small></div>
        <p class="small" style="margin:0">{TRIAL_DAYS} days free. Everything turned on.</p>
        <ul class="price-list">{li}</ul>
        <a class="btn btn-primary" style="width:100%;margin-top:24px" href="getting-started.html">Start the free {TRIAL_DAYS} days</a>
        <p class="tiny" style="margin:12px 0 0;text-align:center">{REFUND_DAYS}-day money back · cancel any time · GST extra</p>
      </div>
      <div class="price-card alt">
        <p class="eyebrow" style="margin-bottom:6px">Groups</p>
        <div class="price-fig">Let’s talk</div>
        <p class="small" style="margin:0">More than five branches, or more than 5,000 customers.</p>
        <ul class="price-list">{eli}</ul>
        <a class="btn btn-ghost" style="width:100%;margin-top:24px" href="https://wa.me/{WA_NUMBER}">Ask on WhatsApp</a>
        <p class="tiny" style="margin:12px 0 0;text-align:center">We will quote before you commit</p>
      </div>
    </div>
  </div>
</section>

<section class="band band-2">
  <div class="wrap" style="max-width:860px">
    <div class="sec-head"><h2>About the money.</h2></div>
    {faq_block(faqs)}
  </div>
</section>

{cta_band()}
'''
    return shell(title=f'Pricing — {PRICE_MONTH} a month per shop | Passlyte',
                 desc=f'{PRICE_MONTH} a month per shop, {CUSTOMERS_INC} customers included. {TRIAL_DAYS} days free, {REFUND_DAYS}-day money back, no commission.',
                 body=body, depth=0, current='/pricing.html')


# --------------------------------------------------------------------------
# Getting started
# --------------------------------------------------------------------------
def page_started():
    steps = [
        ('Tell us your shop and your reward',
         'Name, trade, and what a customer gets. “Every tenth coffee” is a fine place to start — you can change it later without reissuing anybody’s card.'),
        ('Pick the card',
         f'One of the {len(TRADES)} designs, with your logo and your colours on it. This is the part that takes the longest and it takes about five minutes.'),
        ('Print the code and put it on the counter',
         'We give you a PDF poster with your QR on it. Customers scan it with the camera, and the card is in their wallet about three seconds later.'),
        ('Stamp your first customer',
         'Open Passlyte on any phone, scan their card, done. Show one member of staff and they will show the next one.'),
    ]
    sh = ''
    for i, (h, p) in enumerate(steps, 1):
        sh += f'''<div class="rv" style="display:grid;grid-template-columns:auto 1fr;gap:18px;align-items:start;padding:22px 0;border-bottom:1px solid var(--line)">
  <div class="step-n" style="margin:0">{i}</div><div><h3>{e(h)}</h3><p class="small" style="margin:0">{e(p)}</p></div></div>'''

    body = f'''
<section class="hero" style="padding-bottom:0">
  <div class="wrap" style="max-width:760px">
    <h1>Set up in an afternoon, not a project.</h1>
    <p class="lede">No developer, no new hardware, no change to your till, and nothing for your customers to install.</p>
  </div>
</section>

<section>
  <div class="wrap" style="max-width:820px">
    <h2 style="margin-bottom:22px">Four steps.</h2>
    {sh}
    <div class="btn-row" style="margin-top:32px">
      <a class="btn btn-primary" href="https://wa.me/{WA_NUMBER}">Start on WhatsApp {icon('arrow')}</a>
      <a class="btn btn-ghost" href="pricing.html">See the price first</a>
    </div>
  </div>
</section>

<section class="band band-2">
  <div class="wrap" style="max-width:820px">
    <div class="sec-head"><h2>Three things, and none of them are technical.</h2></div>
    <div class="grid g3">
      <div class="card"><h3>Your logo</h3><p class="small" style="margin:0">Any reasonable image file. We will tidy it up for the card.</p></div>
      <div class="card"><h3>Your reward</h3><p class="small" style="margin:0">What they get, and after how many visits.</p></div>
      <div class="card"><h3>Your addresses</h3><p class="small" style="margin:0">Up to {APPLE_PINS} branches, so the card knows where you are.</p></div>
    </div>
  </div>
</section>

{cta_band()}
'''
    return shell(title='Getting started | Passlyte',
                 desc='What it takes to put a wallet loyalty card on your counter: four steps, no developer, no new hardware.',
                 body=body, depth=0)


# --------------------------------------------------------------------------
# Index pages for features and trades
# --------------------------------------------------------------------------
def index_tile(href, name, blurb, file, depth=1):
    """An index tile: the card art whole, with the label on paper beneath it.

    These were captioned night photographs, then briefly a scrim over the new
    art -- but a veil heavy enough to carry white text on the bright cards
    (a cream bakery, the yellow map) dulled the very art it sat on. Ink on
    paper under the image keeps every card at full strength and puts the
    label at 15:1 instead of fighting for 4.5:1.
    """
    up = '../' * depth
    return f"""<a class="tile-card rv" href="{href}">
  <img src="{up}{ART}/{file}.webp" alt="" loading="lazy" width="640" height="427" />
  <div class="tc-cap"><strong>{e(name)}</strong><span>{e(blurb)}</span></div></a>"""


def page_feature_index():
    tiles = ''.join(
        index_tile(f'{slug}.html', name, blurb, FEATURE_ART.get(slug, CARD_ART.get(art, art)))
        for slug, name, art, blurb in FEATURES)
    body = f'''
<section class="hero" style="padding-bottom:0">
  <div class="wrap" style="max-width:760px">
    <h1>What the card does, one page at a time.</h1>
    <p class="lede">Including the two pages where we tell you what it does not do.</p>
  </div>
</section>
<section><div class="wrap"><div class="grid g3">{tiles}</div></div></section>
{cta_band('../')}
'''
    return shell(title='Features | Passlyte', desc='Stamp cards, points, memberships, lock-screen messages, location relevance, the counter app, analytics and posters.',
                 body=body, depth=1, current='/features/')


def page_trade_index():
    tiles = ''.join(
        index_tile(f'{slug}.html', name, head, CARD_ART.get(art, art))
        for slug, name, art, head, blurb in TRADES)
    body = f'''
<section class="hero" style="padding-bottom:0">
  <div class="wrap" style="max-width:760px">
    <h1>Not only coffee.</h1>
    <p class="lede">The same card, the same counter, the same five-minute setup. {len(TRADES)} trades, each with the design that suits it.</p>
  </div>
</section>
<section><div class="wrap"><div class="grid g3">{tiles}</div></div></section>
{cta_band('../')}
'''
    return shell(title=f'Loyalty cards for {len(TRADES)} trades | Passlyte',
                 desc='Wallet loyalty cards for cafés, restaurants, gyms, car washes, salons, clinics, retail and more.',
                 body=body, depth=1, current='/for/')


# --------------------------------------------------------------------------
# Feature pages. The copy lives here so the two honesty pages cannot drift
# away from what the home page says.
# --------------------------------------------------------------------------
FEATURE_COPY = {
 'stamp-cards': dict(
   h1='Buy ten, get one free. The oldest idea on your counter.',
   lede='A stamp a visit, a reward at the end, and nothing for the customer to carry. You set how many stamps and what they get.',
   points=[('One scan a visit','Your staff scan the customer’s card. The stamp lands and the count changes on their screen while they are standing there.'),
           ('You choose the shape','Eight stamps or twelve, one reward or a ladder of them. Change it later and nobody has to get a new card.'),
           ('It cannot be gamed','One stamp per visit per customer, enforced at our end. A member of staff cannot quietly fill a friend’s card.')],
   truth=None),
 'points-cards': dict(
   h1='A point a rupee, and a reward when they get there.',
   lede='For shops where the basket size varies. Spend decides the points, and you decide what the points buy.',
   points=[('Tied to the bill','Points follow what they actually spent, not how many times they walked in.'),
           ('Levels you set','One reward or several, at the thresholds that make sense for your margins.'),
           ('The balance is on the card','They see it without opening anything. So do you.')],
   truth=None),
 'memberships': dict(
   h1='The membership is the card.',
   lede='Tiers, renewal dates and access on a card that updates from your end. For gyms, clubs and anywhere somebody pays by the month.',
   points=[('Renewals that show','The date is on the card and it changes when they pay.'),
           ('Tiers that mean something','Different art, different perks, moved up or down from your dashboard.'),
           ('Revoke it the day you need to','You control the card after it is issued. It is not a printed thing you have to ask back.')],
   truth=None),
 'push': dict(
   h1='Lock-screen messages, capped on purpose.',
   lede=f'Write it once and it lands on the lock screen of everyone holding your card. You get {PUSH_CAP} per customer per calendar month.',
   points=[('No list to build','Everyone holding the card is already reachable. No email addresses, no app installs, no ad spend.'),
           ('Send now or schedule it','A slow Tuesday, a fresh batch, a last hour. Write it, send it, done.'),
           ('Stamps do not count','Stamps, rewards and balance changes are uncapped. Those are the card working, not you talking.')],
   truth=('Why we cap it when nobody else does',
          f'Every competitor sells “unlimited push”. Google’s own documentation caps push-triggering messages at three in any 24 hours and returns an error on the fourth, so unlimited was never Google’s to offer — we quote it and link it on the '
          f'<a href="../research/india-loyalty-statistics.html#s11">statistics page</a>. Our own cap is lower and monthly, for a different reason: a card that pings somebody every other day is a card they delete, and once it is gone you have lost the customer and the channel. {PUSH_CAP} a month is the number that still works in month six.')),
 'near-you': dict(
   h1='Near your shop, the card comes forward on its own.',
   lede=f'You give the card a list of up to {APPLE_PINS} addresses. When a customer is near one, the phone may put the card on the lock screen, one swipe from their thumb.',
   points=[('You give it the addresses','Your branches, set once. Change them whenever you open or close one.'),
           ('The phone decides the rest','Apple and Google handle it on the device. There is no server of ours involved and no tracking of your customers.'),
           ('It is one swipe away','When it works, the card is already there. They do not go looking for it.')],
   truth=('What this is not, said plainly',
          f'This is not a geofence you control and we will not sell it to you as one. The phone decides whether to show anything, when, and how close is close enough. On iPhone it makes no sound and no vibration — it is a quiet suggestion, not a notification. On Android the customer must have given the wallet app always-on location permission, which most people never have, and Google decides the distance. You get at most {APPLE_PINS} addresses. We cannot tell you it fired, because the phone never tells us. Anybody selling you walk-past alerts as a marketing channel is describing something their software cannot do either.')),
 'counter': dict(
   h1='Built for a staff member with a queue behind them.',
   lede='Open, scan, done. The counter screen does one thing and it does it in about a second.',
   points=[('Any phone','No new hardware, no tablet to buy, no change to the till. The phone in their pocket works.'),
           ('One screen, one button','Nothing to learn. New staff manage it on their first shift without being trained.'),
           ('Mistakes can be undone','A stamp added by accident can be taken back, with a reason recorded, so you can tell training from trouble later.')],
   truth=None),
 'analytics': dict(
   h1='Who came back, who went quiet, what it is worth.',
   lede='The thing a paper card can never tell you. Not a guess from the till roll — a list of names with dates against them.',
   points=[('Visit counts and the gaps between','Who is in weekly, who has slipped to monthly, who has stopped.'),
           ('Rewards against visits','What your loyalty actually costs you, per branch, per month.'),
           ('Your list, exportable','Download the whole thing whenever you like, and take it with you if you leave.')],
   truth=None),
 'posters': dict(
   h1='Print the code. Put it on the counter.',
   lede='A PDF with your QR on it, sized for a counter card or an A5 stand, ready the moment your card goes live.',
   points=[('Your name on it','Not a generic poster with our logo. It says your shop and your reward.'),
           ('Scan with the camera','No app, no scanner, no instructions needed beyond “point your camera at this”.'),
           ('Reprint it free','Change the reward, print a new one. The code does not change.')],
   truth=None),
}


# --------------------------------------------------------------------------
# Feature demos
# --------------------------------------------------------------------------
# One sequence per feature, each showing that feature's own mechanic rather
# than a generic animation. Panel states are baked into the markup and the
# scroll driver only switches between them, so with the script blocked the
# page still shows a real finished state instead of an empty frame.

def fd_pass(file, shop, initials, on, goal, reward, depth=1):
    """A pass in a fixed state, for the feature sequences.

    These panels used to be a dark rectangle with two rows of text on it,
    which showed a number changing but never showed the thing the number was
    attached to. The card the merchant is buying belongs on screen.
    """
    up = '../' * depth
    dots = ''.join('<i class="on"></i>' if i < on else '<i></i>' for i in range(goal))
    return f'''<div class="sx-pass">
  <img src="{up}{ART_SM}/{file}.webp" alt="" loading="lazy" width="320" height="213" />
  <div class="sx-in">
    <div class="sx-shop"><span class="m">{e(initials)}</span>{e(shop)}</div>
    <div>
      <div class="sx-dots">{dots}</div>
      <div class="sx-foot"><span>{e(reward)}</span><span class="sx-count">{on}/{goal}</span></div>
    </div>
  </div></div>'''


def fd_rows(*pairs):
    return ''.join(f'<div class="fd-row"><span class="fd-k">{e(k)}</span>'
                   f'<span class="fd-v">{v}</span></div>' for k, v in pairs)


def _panel(i, inner, first=False):
    return f'<div class="panel{" on" if first else ""}" data-p="{i}">{inner}</div>'


FEATURE_DEMOS = {
 'stamp-cards': dict(
   h2='Ten visits, one reward, then it starts again.',
   steps=[('Nine visits in', 'The card has counted every one of them. Nothing for the customer to carry or remember.'),
          ('The tenth earns it', 'The reward goes live on the card itself. Your staff see it when they scan.'),
          ('They take it, it resets', 'The reward is taken, not banked. The card goes back to zero and starts again.')],
   panels=[fd_pass('loyalty_stamp--tapri-neon','Rivet Coffee','RC',9,10,'One more to go')
             + fd_rows(('Stamps','9/10'),('Reward','One away')),
           fd_pass('loyalty_stamp--tapri-neon','Rivet Coffee','RC',10,10,'Free coffee ready')
             + '<div style="margin-top:11px"><span class="fd-chip fd-ok">Reward unlocked</span></div>',
           fd_pass('loyalty_stamp--tapri-neon','Rivet Coffee','RC',0,10,'Scan to start')
             + fd_rows(('Last reward','Redeemed today'))
             + '<p class="fd-cap">Same card, same customer. No new download, no new code.</p>']),

 'points-cards': dict(
   h2='A point a rupee. The card does the arithmetic.',
   steps=[('They pay the bill', 'Your staff scan the card at the counter and enter what the customer spent.'),
          ('Points land on the card', 'The balance changes on their phone while they are still in front of you.'),
          ('A reward level opens', 'You set the levels. The card shows the next one and how far off it is.')],
   panels=[fd_pass('restaurant_loyalty--set','Copper Pot Kitchen','CP',3,6,'2,340 points')
             + fd_rows(('Bill','&#8377;480'),('Balance','2,340')),
           fd_pass('restaurant_loyalty--set','Copper Pot Kitchen','CP',4,6,'2,820 points')
             + fd_rows(('Added','+480'),('Balance','2,820')),
           fd_pass('restaurant_loyalty--set','Copper Pot Kitchen','CP',5,6,'₹100 off ready')
             + '<div style="margin-top:11px"><span class="fd-chip fd-ok">Unlocked at 2,500</span></div>'
             + '<p class="fd-cap">Next level at 5,000. The card says so, so nobody has to ask.</p>']),

 'memberships': dict(
   h2='A membership that cannot be left at home.',
   steps=[('The card carries the dates', 'Tier, start and expiry, on the card itself. Your staff read it at a glance.'),
          ('Renewal is a change you make', 'You extend it from your end. You do not reissue anything.'),
          ('Their card has already changed', 'The new date is on the phone in their pocket. Nothing for them to do.')],
   panels=[fd_pass('fitness_membership--set','Iron Yard Fitness','IY',5,6,'Gold · to 31 Mar 2027')
             + '<div style="margin-top:11px"><span class="fd-chip fd-stop">Expires in 11 days</span></div>',
           fd_pass('fitness_membership--set','Iron Yard Fitness','IY',5,6,'Extending 12 months')
             + '<p class="fd-cap">You change it once, from the portal. There is no second card.</p>',
           fd_pass('fitness_membership--set','Iron Yard Fitness','IY',6,6,'Gold · to 31 Mar 2028')
             + '<div style="margin-top:11px"><span class="fd-chip fd-ok">Updated on their phone</span></div>']),

 'push': dict(
   h2='Three a month. Then we stop you.',
   steps=[('The first one lands', 'One message reaches every customer holding your card, on the lock screen.'),
          ('The second, later that month', 'Still yours to spend. The count is per customer, per calendar month.'),
          ('The third is the last', 'There is no fourth. The button is gone until the month turns over.')],
   panels=[fd_pass('coupon_offer--set','Sunrise Bakery','SB',4,10,'Fresh batch at 4pm')
             + '<div class="fd-big">1<span style="font-size:.5em;color:rgba(255,255,255,.5)"> / 3</span></div>'
             + '<div style="margin-top:8px"><span class="fd-chip fd-ok">Two left this month</span></div>',
           fd_pass('coupon_offer--set','Sunrise Bakery','SB',4,10,'Closed Thursday')
             + '<div class="fd-big">2<span style="font-size:.5em;color:rgba(255,255,255,.5)"> / 3</span></div>'
             + '<div style="margin-top:8px"><span class="fd-chip fd-ok">One left this month</span></div>',
           fd_pass('coupon_offer--set','Sunrise Bakery','SB',4,10,'Your free loaf is waiting')
             + '<div class="fd-big">3<span style="font-size:.5em;color:rgba(255,255,255,.5)"> / 3</span></div>'
             + '<div style="margin-top:8px"><span class="fd-chip fd-stop">Spent &mdash; opens again on the 1st</span></div>']),

 'counter': dict(
   h2='A scan, a stamp, and the queue keeps moving.',
   steps=[('Your staff open the scanner', 'A web page on the phone already in their pocket. No app, no login each time.'),
          ('They scan the customer’s card', 'One camera frame. It works on a cracked screen in bad light.'),
          ('Done, and the customer sees it', 'The count goes up on their phone while they are still at the counter.')],
   panels=['<div class="fd-title">Counter</div>' + fd_rows(('Staff','Priya &middot; Shivaji Nagar'),('Ready','Scanner open')),
           '<div class="fd-title">Counter</div>' + demo_qr() + '<p class="fd-cap">A demo pattern, not a real code.</p>',
           fd_pass('loyalty_stamp--tapri-neon','Rivet Coffee','RC',7,10,'Stamp added')
             + '<div style="margin-top:11px"><span class="fd-chip fd-ok">Saved</span></div>'
             + '<p class="fd-cap">Under a second. Nothing to type, nothing to reconcile later.</p>']),

 'analytics': dict(
   h2='Who came back, and who stopped.',
   steps=[('Every visit is a row', 'Not a guess from the till roll. A name, a count, and the gap between visits.'),
          ('The quiet ones surface', 'A regular who has not come in for six weeks is listed before you notice it.'),
          ('And what a reward costs', 'Rewards claimed against visits earned, per shop, per month.')],
   panels=['<div class="fd-title">Rivet Coffee</div><div class="fd-list">'
           '<div class="fd-item"><span class="av">AK</span><span><span class="nm">A. Kulkarni</span><br><span class="sb">11 visits &middot; last Tuesday</span></span></div>'
           '<div class="fd-item"><span class="av">SR</span><span><span class="nm">S. Rao</span><br><span class="sb">7 visits &middot; last Friday</span></span></div>'
           '<div class="fd-item"><span class="av">MD</span><span><span class="nm">M. Desai</span><br><span class="sb">4 visits &middot; three weeks ago</span></span></div></div>',
           '<div class="fd-title">Gone quiet</div><div class="fd-list">'
           '<div class="fd-item warn"><span class="av">MD</span><span><span class="nm">M. Desai</span><br><span class="sb">Was weekly &middot; nothing for 6 weeks</span></span></div>'
           '<div class="fd-item warn"><span class="av">RN</span><span><span class="nm">R. Nair</span><br><span class="sb">Was twice a week &middot; nothing for 7 weeks</span></span></div>'
           '</div><p class="fd-cap">Two of your regulars. You would not have spotted either from the counter.</p>',
           '<div class="fd-title">December</div>'
           + fd_rows(('Visits earned','1,284'),('Rewards claimed','106'),('Cost to you','&#8377;8,480'))]),

 'posters': dict(
   h2='The poster that puts the card on the counter.',
   steps=[('Pick a size', 'A4 for the wall, table tent for the counter, a small one for the till.'),
          ('Your name goes on it', 'Your shop, your offer, and the code that saves your card.'),
          ('Print it anywhere', 'A PDF. Any print shop in the market can run it off.')],
   panels=['<div class="fd-title">Poster</div>' + fd_rows(('Size','A4'),('Shop','Not set')),
           '<div class="fd-poster"><div class="pt">Rivet Coffee</div><div class="ps">Every tenth chai free</div>'
           + demo_qr() + '<div class="ps">Scan to save the card</div></div>'
           '<p class="fd-cap">A demo pattern, not a real code.</p>',
           '<div class="fd-poster"><div class="pt">Rivet Coffee</div><div class="ps">Every tenth chai free</div>'
           + demo_qr() + '<div class="ps">Scan to save the card</div></div>'
           '<div style="margin-top:11px"><span class="fd-chip fd-ok">PDF ready &middot; A4</span></div>'],
 ),
}


def feature_scroller(slug):
    """The pinned sequence for one feature page, or '' where none is defined."""
    d = FEATURE_DEMOS.get(slug)
    if not d:
        return ''
    panels = ''.join(_panel(i, p, first=(i == 0)) for i, p in enumerate(d['panels']))
    return f'''
<section class="scroller band band-2" data-demo="{slug}" style="--scroll-len:300vh">
  <div class="stage">
    <div class="wrap stage-grid">
      <div>
        <h2>{d['h2']}</h2>
        {steps_block(d['steps'])}
      </div>
      <div><div class="screen" data-step="0">{panels}</div></div>
    </div>
  </div>
</section>'''


# One illustrated argument per feature page, sitting between the pinned demo
# and the grid of claims. The demo shows the mechanism; this shows the room it
# happens in, which is what an owner is actually buying.
FEATURE_SCENE = {
 'near-you': ('They walk past. The card comes up.',
   'Apple and Google do this part on the phone itself. You pin the shop; the handset decides when the card is worth showing.',
   'ex_near',
   [('No tracking reaches you.', 'We never learn where anybody is. The phone decides on its own and tells nobody.'),
    ('Up to %d places.' % APPLE_PINS, 'Apple allows ten pinned locations per pass. Pick the shops that matter.'),
    ('It is a suggestion, not a message.', 'The card surfaces on the lock screen. It does not buzz, and no one can report on it.')]),
 'counter': ('The scan has to survive a rush.',
   'Four people waiting, one hand on the card machine, a cracked screen in bad light. That is the real test, and it is the one we built for.',
   'ex_scan',
   [('A web page, not an app.', 'Your staff open a link. Nothing to install on a phone that is not yours.'),
    ('One frame is enough.', 'Point and it is done. No focusing, no second attempt, no typing a number.'),
    ('It works per shop.', 'A till at one branch stamps for that branch and sees that branch’s numbers.')]),
 'analytics': ('The question is not how many. It is who stopped.',
   'A till roll tells you what you sold. It cannot tell you that the man who came every Tuesday has not been in since Diwali.',
   'ex_owner',
   [('Counted, not guessed.', 'Every scan is a row with a name and a date against it.'),
    ('The quiet list.', 'Regulars whose gap has stretched, surfaced before you would have noticed at the counter.'),
    ('What a reward costs.', 'Rewards claimed against visits earned, per shop, per month.')]),
 'posters': ('The card does nothing until it is on the counter.',
   'This is the part most loyalty software leaves to you. A poster with your name and the code on it, sized for the counter, ready for any print shop in the market.',
   'ex_poster',
   [('A4, table tent, or till card.', 'Three sizes, because a wall and a counter are not the same surface.'),
    ('Your shop, your offer.', 'Not a software logo with your name underneath it.'),
    ('A PDF you own.', 'Print it where you like, reprint it when the offer changes.')]),
 'push': ('Three a month, counted by us.',
   'Every competitor sells unlimited. Unlimited is how a card gets deleted, and it was never the platforms’ to offer in the first place.',
   'ex_three',
   [('Per customer, per month.', 'Not per campaign. Somebody who joined today has their own three.'),
    ('Stamps are uncapped.', 'Scanning, stamping and rewards never touch the count.'),
    ('Then the button is gone.', 'Not a warning. There is no fourth until the month turns over.')]),
 'memberships': ('It sits with the boarding passes, not in a drawer.',
   'A membership card is only worth anything at the moment somebody is asked for it. That moment is at your door, with their phone already in their hand.',
   'ex_wallet',
   [('Nothing to carry.', 'No plastic to lose, no laminated slip to go soft in a gym bag.'),
    ('The expiry is on the card.', 'Your staff read the date instead of opening a register and taking the member\u2019s word for it.'),
    ('Renewals extend it.', 'The same card gets a new date. You never hand out a second one.')]),
 'points-cards': ('The balance changes while they are still at the counter.',
   'Points that only appear in a monthly email are points nobody counts. The number has to move in front of the customer, on the bill they just paid.',
   'ex_reward',
   [('A point a rupee, or your own rule.', 'You set the rate and the levels. We do the arithmetic.'),
    ('The next level is on the card.', 'How far off the reward is, without anybody having to ask at the till.'),
    ('Claimed, not banked forever.', 'A reward is taken at the counter and the balance drops. No loyalty debt piling up quietly.')]),
 'stamp-cards': ('Both wallets, one card.',
   'An iPhone and an Android phone at the same counter get the same card, the same stamp and the same reward. You do not choose, and neither does the customer.',
   'ex_both',
   [('Apple Wallet and Google Wallet.', 'Already on the phone. Nothing to download, nothing to sign up for.'),
    ('One scheme behind both.', 'You set the rule once. Which phone the customer carries stops being your problem.'),
    ('No app of your own.', 'No store listing, no updates, no one deleting it in six weeks.')]),
}


def page_feature(slug, name, art, blurb):
    c = FEATURE_COPY[slug]
    # near-you already has a purpose-built sequence; the rest come from
    # FEATURE_DEMOS. A feature with neither simply has no scroller.
    demo = scroller_near(depth=1, truth=False) if slug == 'near-you' else feature_scroller(slug)
    sc = FEATURE_SCENE.get(slug)
    scene = scene_band(sc[0], sc[1], sc[2], sc[3], depth=1, flip=True) if sc else ''
    pts = ''
    for h, p in c['points']:
        pts += f'<div class="card rv"><h3>{e(h)}</h3><p class="small" style="margin:0">{e(p)}</p></div>'
    truth = ''
    if c['truth']:
        th, tp = c['truth']
        truth = f'''<section class="band band-2"><div class="wrap" style="max-width:820px">
  <div class="truth"><h3>{e(th)}</h3><p>{e(tp)}</p></div></div></section>'''

    others = ''.join(
        f'<li><a href="{s}.html">{e(n)}</a></li>' for s, n, *_ in FEATURES if s != slug)

    body = f'''
<section class="hero">
  <div class="wrap hero-grid">
    <div>
      <h1>{e(c['h1'])}</h1>
      <p class="lede">{e(c['lede'])}</p>
      <div class="btn-row" style="margin-top:26px">
        <a class="btn btn-primary" href="../pricing.html">See the price {icon('arrow')}</a>
        <a class="btn btn-ghost" href="../getting-started.html">How to start</a>
      </div>
    </div>
    <div><div class="pass"><div class="pass-art" style="background-image:url('../{ART}/{FEATURE_ART.get(slug, CARD_ART.get(art, art))}.webp')"></div>
      <div class="pass-scrim"></div><div class="pass-in">
      <div class="pass-top"><div class="pass-mark">RC</div><div class="pass-shop">Rivet Coffee</div></div>
      <div><div class="pass-label">{e(name)}</div></div>
      <div class="pass-foot"><div class="pass-reward">{e(blurb)}</div></div></div></div></div>
  </div>
</section>

{demo}
{scene}
<section><div class="wrap">
  <h2 class="sec-head">What it does.</h2>
  <div class="grid g3">{pts}</div></div></section>
{truth}

<section class="band band-2"><div class="wrap" style="max-width:820px">
  <h2 style="font-size:24px;margin-bottom:14px">The rest of it</h2>
  <ul style="list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:10px 22px;font-size:16px;font-weight:600">{others}</ul>
</div></section>

{cta_band('../')}
'''
    return shell(title=f'{name} | Passlyte', desc=blurb, body=body, depth=1, current='/features/')


# --------------------------------------------------------------------------
# Per-trade detail
# --------------------------------------------------------------------------
# A cafe and a gym are not the same business wearing different photographs.
# The scheme differs, the scan moment differs, the gap between visits differs,
# and so does the thing we will not let them put on the card. Each page says
# its own trade's version rather than a shared paragraph with the noun swapped.
TRADE_DETAIL = {
 'cafes': dict(
   run='A stamp a visit, the tenth chai free. Nothing to punch, nothing to leave at home.',
   scan='At the till while they are paying. One scan, about a second, and the queue keeps moving.',
   see='Which regulars come daily, which have slipped to weekly, and what the free cup actually costs you each month.',
   note='One stamp per visit, not per cup. Somebody collecting four coffees for the office gets one stamp \u2014 which is what you meant when you wrote the card.',
   facts=[('Usual scheme','Buy 9, get the 10th'),('Scan moment','At payment'),('Visit gap','Daily to weekly')]),

 'restaurants': dict(
   run='A point a rupee on the bill, with the reward levels you set.',
   scan='At the till when the bill is settled. Your staff enter the amount and the balance moves on their phone before they stand up.',
   see='Average bill per customer, who only books at weekends, and which table regulars have gone quiet.',
   note='Points reward spend, not visits. A table of eight earns what a table of eight spends, so one big night can outweigh a month of quiet ones. Set the levels knowing that.',
   facts=[('Usual scheme','1 point per \u20b91'),('Scan moment','At the bill'),('Reward levels','Yours to set')]),

 'gyms': dict(
   run='The membership itself on the card: tier, start date, and the date it runs out.',
   scan='At the door on the way in. Your staff see the expiry without opening a register.',
   see='Who stopped turning up three weeks before their renewal is due \u2014 which is the only useful warning you get.',
   note='This is a membership, not a stamp card. The value is the expiry being right there on the phone, so nobody argues at the desk about when they paid.',
   facts=[('Usual scheme','Tier and expiry'),('Scan moment','At the door'),('Renewal','Extended, never reissued')]),

 'car-washes': dict(
   run='Every fifth wash free, or a monthly plan that shows what is left on it.',
   scan='When the car is handed back, not when it is dropped off, so a wash that never happened never earns a stamp.',
   see='How long each customer leaves between washes, and who has not been in since the rains.',
   note='The card follows the person, not the number plate. A household with two cars uses one card. If you want it per vehicle, issue a card per vehicle and say so on the poster.',
   facts=[('Usual scheme','Every 5th free'),('Scan moment','On handover'),('Also suits','Monthly plans')]),

 'salons': dict(
   run='The fifth cut or treatment on us, or a membership for colour and spa packages.',
   scan='At billing, after the service, so a cancelled appointment never earns one.',
   see='How many weeks each customer leaves between visits, so you know who is overdue before they try the place down the road.',
   note='The gaps here are long: six to ten weeks is normal. The customer worth a message is the one at twelve, and you only get three messages a month \u2014 so spend them on the overdue, not on everybody.',
   facts=[('Usual scheme','5th service free'),('Scan moment','At billing'),('Visit gap','6 to 10 weeks')]),

 'bakeries': dict(
   run='Buy ten, get one. Simple enough to explain while somebody is pointing at a tray.',
   scan='At the counter in the morning rush. One tap, no questions, no form to fill.',
   see='Which days carry the week, and which regulars only ever come on a Sunday.',
   note='A fresh-batch message is the most effective one you will ever send, and you have three a month. Spend them on a real reason, not on a greeting.',
   facts=[('Usual scheme','Buy 10, get 1'),('Scan moment','At the counter'),('Busiest window','Morning')]),

 'retail': dict(
   run='Points, tiers or stamps, whichever suits how you sell \u2014 with your name and colours on the card.',
   scan='At the till. The balance updates before the bag is handed over.',
   see='Who only ever buys in a sale, and who is worth putting on a tier.',
   note='Here the card is a shelf your brand sits on, inside something the customer opens every week. The design matters more in retail than anywhere else on this list.',
   facts=[('Usual scheme','Points or tiers'),('Scan moment','At the till'),('Your branding','Front and centre')]),

 'pet-care': dict(
   run='Grooming visits counted, with the next appointment on the card.',
   scan='At pickup, when the animal goes home.',
   see='Which animals are overdue for a groom, and which owners only book before a festival.',
   note='Keep medical detail off the card. A visit count and a next-appointment date is useful. A vaccination record on a screen anyone standing nearby can read is not something we will help you put there.',
   facts=[('Usual scheme','Visits counted'),('Scan moment','At pickup'),('Keep off the card','Medical records')]),

 'clinics': dict(
   run='A queue token that updates itself, and visit counts where they genuinely help.',
   scan='At reception on arrival. The token lands on the phone and changes as the queue moves.',
   see='How long people actually wait, measured rather than guessed at.',
   note='No marketing on a clinic card. No offers, no campaigns, nothing about why the patient is there. A token, a time and a date is the whole of it.',
   facts=[('Usual use','Queue tokens'),('Scan moment','At reception'),('Never on the card','Diagnosis or history')]),

 'hotels': dict(
   run='Member rates and stay counts, on a card the guest keeps after checkout.',
   scan='At check-in \u2014 and at the restaurant or spa if you want those counted too.',
   see='Which guests come back, how long between stays, and who booked with you rather than through an aggregator.',
   note='The card outlives the stay, and that is the point: a guest who checked out months ago still has your name in their wallet when they start planning the next trip.',
   facts=[('Usual scheme','Stays and rates'),('Scan moment','At check-in'),('The card','Stays after checkout')]),

 'cinemas': dict(
   run='Visits counted towards a free ticket or a snack, and perks for members.',
   scan='At the door or the counter, whichever queue is shorter.',
   see='Who turns up on opening weekend and who waits, and which kinds of film bring the same faces back.',
   note='This is a loyalty card, not your ticketing system. Keep issuing tickets exactly as you do now; the card counts the visits alongside.',
   facts=[('Usual scheme','Visits to a reward'),('Scan moment','Door or counter'),('Not a replacement for','Your ticketing')]),

 'parking': dict(
   run='Monthly and resident passes that carry their own expiry.',
   scan='At the barrier, or on the attendant\u2019s phone.',
   see='Which passes lapse and never come back, and the hours your spaces actually fill.',
   note='A pass that shows its own expiry settles most arguments at the barrier before they start.',
   facts=[('Usual use','Monthly passes'),('Scan moment','At the barrier'),('Shows','Its own expiry')]),

 'tuition': dict(
   run='Attendance counted, with term dates and fee due dates on the card.',
   scan='At the door of the class.',
   see='Attendance per student per month \u2014 the number parents actually ask about.',
   note='The parent is the customer here and the student is the user. Issue the card to the parent\u2019s phone, and the term dates land where the decision about next term gets made.',
   facts=[('Usual use','Attendance and terms'),('Scan moment','At the class door'),('Card goes to','The parent')]),

 'events': dict(
   run='One card for a season or a series, instead of a fresh ticket every time.',
   scan='At entry.',
   see='Who came to one and never returned, and who has been to all of them.',
   note='A season card is worth more than a ticket because it is still there afterwards. Your next announcement lands on a card they already have, instead of an email they already deleted.',
   facts=[('Usual use','Season or series'),('Scan moment','At entry'),('Survives','The event itself')]),

 'transport': dict(
   run='Commuter passes that keep their own dates and balance current.',
   scan='At the gate, or on board.',
   see='Which routes carry which passes, and when renewals bunch up.',
   note='This displays and counts. It is not a fare system and it does not take payment at the gate \u2014 whatever collects your fares today carries on doing it.',
   facts=[('Usual use','Commuter passes'),('Scan moment','Gate or on board'),('Not','A fare system')]),

 'garages': dict(
   run='Service intervals, with the next service date sitting on the card.',
   scan='At handover, when the vehicle goes back.',
   see='Which vehicles are overdue \u2014 a service book you do not have to chase anybody for.',
   note='That next-service date is the whole product here. A customer who sees it every time they open their wallet books the slot before you have to ring them.',
   facts=[('Usual use','Service intervals'),('Scan moment','At handover'),('The useful bit','Next service date')]),

 'deposits': dict(
   run='Deposits taken and returns counted, per bottle, jar or crate.',
   scan='On return, when the empties come back.',
   see='What is still out, what came back, and who never returns anything.',
   note='This is a count you can settle a refund against. It is not a payment system: the money still moves the way it moves at your counter today.',
   facts=[('Usual use','Deposits and returns'),('Scan moment','On return'),('Not','A payment system')]),

 'offices': dict(
   run='Access and identity passes for staff, contractors and visitors, each with its own end date.',
   scan='At the gate or at reception.',
   see='Which passes are about to run out, and which contractors are still carrying one.',
   note='A visitor pass that expires on its own is the point. Nobody has to remember to collect it back at the end of the day.',
   facts=[('Usual use','Staff and visitor passes'),('Scan moment','Gate or reception'),('Expiry','Built into the pass')]),
}


def trade_facts(slug):
    d = TRADE_DETAIL[slug]
    cells = ''.join(f'<div class="tf"><span class="tf-k">{e(k)}</span>'
                    f'<span class="tf-v">{e(v)}</span></div>' for k, v in d['facts'])
    return f'<div class="trade-facts">{cells}</div>'


def page_trade(slug, name, art, head, blurb):
    others = ''.join(
        mini_card(s, n, a, f'{s}.html', depth=1)
        for s, n, a, h, b in TRADES if s != slug)

    # A cafe and a gym are not one business in different photographs: the
    # scheme, the scan moment and the gap between visits all differ, so the
    # three steps are this trade's three steps rather than a shared paragraph.
    d = TRADE_DETAIL[slug]
    steps = [
        ('How the card runs here', d['run']),
        ('When your staff scan it', d['scan']),
        ('What you get to see', d['see']),
    ]
    sh = ''
    for i, (h, p) in enumerate(steps, 1):
        sh += f'<div class="step rv"><div class="step-n">{i}</div><h3>{e(h)}</h3><p>{e(p)}</p></div>'

    body = f'''
<section class="hero">
  <div class="wrap hero-grid">
    <div>
      <h1>{e(TRADE_H1[slug])}</h1>
      <p class="lede">{e(blurb)} No app for them to install, and nothing new at your counter.</p>
      <div class="btn-row" style="margin-top:26px">
        <a class="btn btn-primary" href="../pricing.html">{PRICE_MONTH} a month {icon('arrow')}</a>
        <a class="btn btn-ghost" href="../getting-started.html">How to start</a>
      </div>
      <div class="hero-facts">
        <span>{icon('check')} {TRIAL_DAYS} days free</span>
        <span>{icon('check')} {REFUND_DAYS}-day money back</span>
      </div>
    </div>
    <div>{pass_card(shop='Your shop here', initials='YS', art=art, filled=6, goal=10, reward=e(head))}</div>
  </div>
</section>

<section><div class="wrap">
  <h2 class="sec-head">How it works in {e(name.lower())}.</h2>
  {trade_facts(slug)}
  <div class="grid g3">{sh}</div>
</div></section>

<section class="band band-2"><div class="wrap">
  <div class="truth-pair">
    <div class="truth"><h3>The bit that catches people out</h3><p>{e(d['note'])}</p></div>
    <div class="truth"><h3>Before you ask about walk-past alerts</h3>
    <p>The card can come forward on the lock screen when a customer is near one of your branches, but the phone decides that, not us and not you. On iPhone it is silent. We explain exactly how it works, including what it cannot do, on <a href="../features/near-you.html">the page about it</a>.</p></div>
  </div>
</div></section>

<section><div class="wrap">
  <div class="sec-head"><h2>It is the same card everywhere.</h2></div>
  <div class="trade-grid">{others}</div>
</div></section>

{cta_band('../')}
'''
    return shell(title=f'Loyalty cards for {name.lower()} | Passlyte',
                 desc=f'{head}. Wallet loyalty cards for {name.lower()} in India — {PRICE_MONTH} a month, no app for your customers.',
                 body=body, depth=1, current='/for/')


# --------------------------------------------------------------------------
# Research index
# --------------------------------------------------------------------------
def page_research(stats_meta=None):
    sm = stats_meta or dict(figures='—', sources='—', checked='—')
    standards = [
      ('Primary source first',
       'We cite the organisation that collected the data, not the blog that repeated it. Where a report that repeats a figure is the only trail we have, we say so on the figure itself. When the trail goes in a circle, the number comes off the page.'),
      ('Quoted word for word',
       'We opened each source and matched the sentence we quote against it. Where we could only reach a summary or a paywall, the figure says so or it is not here.'),
      ('Vendors named as vendors',
       'A lot of the good loyalty research is published by loyalty companies. We are one too. So we tag them, and you can weigh the source yourself.'),
      ('Corrections',
       f'Found something we got wrong, or a newer edition? Write to {CONTACT_EMAIL} and we will fix it and date the change.'),
    ]
    st = ''
    for h, p in standards:
        st += f'''<div class="card rv"><h3>{e(h)}</h3>
<p class="small" style="margin:0">{e(p)}</p></div>'''

    body = f'''
<section class="hero" style="padding-bottom:0">
  <div class="wrap" style="max-width:780px">
    <h1>Loyalty numbers you can check.</h1>
    <p class="lede">We trace every figure as close to the study that produced it as we can, quote it word for word, and date it. Where a popular number fails that test, we say so rather than repeating it.</p>
  </div>
</section>

<section>
  <div class="wrap">
    <a class="card rv" href="india-loyalty-statistics.html" style="display:block;text-decoration:none;padding:30px">
      <h2 style="margin-bottom:12px">Loyalty and wallet statistics: India</h2>
      <p class="lede" style="margin-bottom:18px">What is actually known about smartphones, wallets, payments and repeat custom in India — each figure quoted from its source, with the sample and the date against it, and the vendor surveys marked as vendor surveys.</p>
      <p class="mono tiny" style="margin:0">{e(sm['figures'])} FIGURES · {e(sm['sources'])} SOURCES · CHECKED {e(sm['checked'])}</p>
      <p style="margin:18px 0 0;font-weight:650">Read the statistics →</p>
    </a>
  </div>
</section>

<section class="band band-2">
  <div class="wrap">
    <div class="sec-head"><h2>How we check a number.</h2></div>
    <div class="grid g4">{st}</div>
  </div>
</section>

{cta_band('../')}
'''
    return shell(title='Loyalty research you can check | Passlyte',
                 desc='Sourced loyalty and mobile-wallet statistics for India, each figure quoted and traced to the research that produced it.',
                 body=body, depth=1, current='/research/')


# --------------------------------------------------------------------------
def write(path, content):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    return len(content)


def main():
    n = total = 0
    def out(path, html_):
        nonlocal n, total
        total += write(path, html_); n += 1

    out('index.html',            page_home())
    out('404.html',              page_404())
    out('pricing.html',          page_pricing())
    out('getting-started.html',  page_started())
    out('features/index.html',   page_feature_index())
    out('for/index.html',        page_trade_index())
    for slug, name, art, blurb in FEATURES:
        out(f'features/{slug}.html', page_feature(slug, name, art, blurb))
    for slug, name, art, head, blurb in TRADES:
        out(f'for/{slug}.html', page_trade(slug, name, art, head, blurb))

    meta = None
    src = ROOT / 'research' / 'india-stats-source.md'
    if src.exists():
        page, meta = page_stats(src.read_text(encoding='utf-8'))
        out('research/india-loyalty-statistics.html', page)
    out('research/index.html', page_research(meta))

    print(f'{n} pages, {total/1024:.0f} KB of HTML')



# --------------------------------------------------------------------------
# The statistics page is generated from research/india-stats-source.md so the
# page cannot drift away from the evidence file. Nothing is typed twice.
# --------------------------------------------------------------------------
TAG_CLASS = {'VENDOR SURVEY':'tag-vendor', 'GLOBAL NOT INDIA':'tag-global',
             'SECONDARY SOURCE':'tag-secondary', 'UNVERIFIED':'tag-secondary'}
FIELD_RE = re.compile(r'^\*\*(Plain|Quote|Source|Sample|Tags):\*\*\s*(.*)$')


def md_inline(s):
    """The evidence file is markdown; report titles arrive as *emphasis*."""
    s = e(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
    s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',
               r'<a href="\2" rel="nofollow noopener" target="_blank">\1</a>', s)
    return s


def parse_stats(md):
    """Returns (sections, exclusions, counts).

    The evidence file carries headings in four shapes: numbered topics, two
    unnumbered ones (the platform limits and an addendum), two exclusion
    lists, and two count blocks where the second supersedes the first.
    Matching only `## <n>. Title` silently dropped the platform limits,
    which is the most important section on the page.
    """
    sections, excl, counts = [], [], {}
    cur = fig = None
    mode = 'head'

    for line in md.splitlines():
        if line.startswith('## '):
            title = line[3:].strip()
            low = title.lower()
            fig = None
            if low.startswith(('counts and check', 'revised counts')):
                cur, mode = None, 'counts'
            elif 'exclu' in low:
                cur, mode = None, 'excl'
            else:
                title = re.sub(r'^\d+\.\s*', '', title)
                parts = re.split(r'\s+[\u2014\u2013]\s+', title)
                # "PLATFORM LIMITS -- what Apple and Google actually document":
                # the shouted half is a file marker, not a heading. Keep the
                # half that reads as English.
                head = parts[0].strip()
                if head.isupper() and len(parts) > 1:
                    title = parts[1].strip()
                    title = title[0].upper() + title[1:]
                else:
                    title = head
                cur = dict(title=title, note=[], figures=[], tail=[])
                sections.append(cur)
                mode = 'sec'
            continue

        if line.startswith('### '):
            head = line[4:].strip()
            if mode in ('excl', 'counts'):
                if 'exclu' in head.lower():
                    mode = 'excl'
                continue
            if cur is None:
                continue
            fig = dict(figure=head, plain='', quote='', source='', url='',
                       sample='', tags=[])
            cur['figures'].append(fig)
            continue

        m = FIELD_RE.match(line)
        if m and fig is not None:
            k, v = m.group(1), m.group(2).strip()
            if k == 'Plain':
                fig['plain'] = v
            elif k == 'Quote':
                fig['quote'] = v.strip().strip('"').strip('\u201c\u201d')
            elif k == 'Source':
                u = re.search(r'(https?://\S+?)(?:[\s)]|$)', v)
                if u:
                    fig['url'] = u.group(1).rstrip('.,')
                    fig['source'] = v[:u.start()].rstrip(' \u2014-')
                else:
                    fig['source'] = v
            elif k == 'Sample':
                fig['sample'] = v
            elif k == 'Tags':
                fig['tags'] = [x.strip() for x in re.findall(r'\[([A-Z ]+)\]', v)]
            continue

        s = line.strip()
        if not s or s.startswith(('---', '|', '#')):
            continue

        if mode == 'counts':
            mf = re.search(r'Verified figures(?: in this document)?:\s*\*{0,2}(\d+)', s)
            if mf: counts['figures'] = mf.group(1)
            ms = re.search(r'Distinct sources:\s*\*{0,2}(\d+)', s)
            if ms: counts['sources'] = ms.group(1)
            mo = re.search(r'from\s+(\d+)\s+publishing organisations', s)
            if mo: counts['orgs'] = mo.group(1)
            mc = re.search(r'Check date:\s*\*{0,2}([0-9]{1,2} \w+ [0-9]{4})', s)
            if mc: counts['checked'] = mc.group(1)
        elif mode == 'excl':
            mi = re.match(r'^(\d+)\.\s+(.*)$', s)
            if mi:
                rest = mi.group(2)
                mc2 = re.match(r'^\*\*(.+?)\*\*\s*(.*)$', rest)
                if mc2:
                    excl.append(dict(n=mi.group(1), claim=mc2.group(1), why=mc2.group(2)))
                else:
                    excl.append(dict(n=mi.group(1), claim=rest, why=''))
            elif excl and not s.startswith('**'):
                excl[-1]['why'] += ' ' + s
        elif mode == 'sec' and cur is not None:
            (cur['note'] if fig is None else cur['tail']).append(s)

    return sections, excl, counts


def stat_card(f):
    tags = ''.join('<span class="tag %s">%s</span>' % (TAG_CLASS.get(tg, 'tag-secondary'), e(tg))
                   for tg in f['tags'])
    src = e(f['source'])
    if f['url']:
        src = ('<a href="%s" rel="nofollow noopener" target="_blank">%s</a>'
               % (html.escape(f['url'], quote=True), src))
    quote = '<blockquote class="stat-q">%s</blockquote>' % e(f['quote']) if f['quote'] else ''
    sample = ('<span><strong>Sample:</strong> %s</span>' % md_inline(f['sample'])) if f['sample'] else ''
    return ('<div class="stat rv">'
            '<div class="stat-fig">%s</div>'
            '<p class="stat-plain">%s</p>%s'
            '<p class="stat-src">%s</p>'
            '<div class="stat-meta">%s</div>'
            '<div style="margin-top:10px">%s</div></div>'
            % (md_inline(f['figure']), md_inline(f['plain']), quote, src, sample, tags))


def page_stats(md):
    sections, excl, counts = parse_stats(md)
    live = [s for s in sections if s['figures']]

    n_fig = counts.get('figures') or str(sum(len(s['figures']) for s in live))
    n_src = counts.get('sources') or str(len({f['url'] for s in live for f in s['figures'] if f['url']}))
    n_org = counts.get('orgs')
    checked = (counts.get('checked') or '24 December 2026').upper()

    toc = ''.join('<li><a href="#s%d">%s</a></li>' % (i, e(s['title']))
                  for i, s in enumerate(live, 1))

    secs = ''
    for i, s in enumerate(live, 1):
        note = ' '.join(s['note']).strip()
        tail = ' '.join(s['tail']).strip()
        note_html = '<p class="lede" style="margin-bottom:28px">%s</p>' % md_inline(note) if note else ''
        tail_html = ('<div class="truth" style="margin-top:26px"><p>%s</p></div>' % md_inline(tail)) if tail else ''
        cards = ''.join(stat_card(f) for f in s['figures'])
        band = ' class="band band-2"' if i % 2 == 0 else ''
        secs += ('<section id="s%d"%s><div class="wrap">'
                 '<h2 style="margin-bottom:14px">%s</h2>%s'
                 '<div class="grid g2">%s</div>%s</div></section>'
                 % (i, band, e(s['title']), note_html, cards, tail_html))

    excl_html = ''
    if excl:
        rows = ''.join('<div class="stat rv"><h3 style="margin-bottom:8px">%s</h3>'
                       '<p class="small" style="margin:0">%s</p></div>'
                       % (md_inline(x['claim']), md_inline(x['why'].strip()))
                       for x in excl)
        excl_html = ('<section%s><div class="wrap">'
                     '<h2>What we left out, and why.</h2>'
                     '<p class="lede" style="margin-bottom:28px">%d figures you will find quoted all '
                     'over this industry that did not survive the check. The trail went in a circle, '
                     'the primary source could not be opened, or the number turned out to be '
                     'somebody&rsquo;s framing rather than a measurement. They are here because the '
                     'absence is the point.</p>'
                     '<div class="grid g2">%s</div></div></section>'
                     % (' class="band band-2"' if len(live) % 2 == 0 else '', len(excl), rows))

    org_line = ' &middot; %s ORGANISATIONS' % n_org if n_org else ''
    body = '''
<section class="hero" style="padding-bottom:28px">
  <div class="wrap" style="max-width:820px">
    <h1>Loyalty and wallet statistics: India</h1>
    <p class="lede">Every figure here links to its source, and we quote the sentence it came from.
    Where we could only reach a summary, or the trail went in a circle, we say so instead of
    repeating the number.</p>
    <p class="mono tiny" style="margin-top:22px">%s FIGURES &middot; %s SOURCES%s &middot; CHECKED %s</p>
  </div>
</section>

<section style="padding-top:0"><div class="wrap">
  <div class="toc"><h2 style="font-size:24px;margin-bottom:13px">On this page</h2><ol>%s</ol></div>
</div></section>

%s
%s

<section><div class="wrap" style="max-width:820px">
  <div class="truth"><h3>How we check a number</h3>
  <p>We cite the organisation that collected the data, not the blog that repeated it. We open each
  source and match the sentence we quote against it. Where a survey is published by a company that
  sells loyalty software, we tag it &mdash; we are one of those companies too, so weigh ours the same
  way. Found something wrong, or a newer edition? Write to
  <a href="mailto:%s">%s</a> and we will fix it and date the change.</p></div>
</div></section>

%s
''' % (n_fig, n_src, org_line, checked, toc, secs, excl_html,
       CONTACT_EMAIL, CONTACT_EMAIL, cta_band('../'))

    meta = dict(figures=n_fig, sources=n_src, checked=checked)
    return shell(title='Loyalty and wallet statistics: India | Passlyte',
                 desc=('%s sourced figures on smartphones, wallets, payments and repeat custom in '
                       'India. Every one quoted, dated and linked to its source.' % n_fig),
                 body=body, depth=1, current='/research/'), meta


if __name__ == '__main__':
    main()
