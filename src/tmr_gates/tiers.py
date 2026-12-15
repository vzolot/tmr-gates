"""Source tiers: which domains count as primary, which never count as corroboration.

Tier 1: wire agencies, national outlets, public broadcasters, regulators and
courts. Tier 2: everything unknown, deliberately, because regional papers are
where most incidents first appear. Tier 3: social networks, blogs, tabloids and
syndication portals that republish other people's text; they are never enough
on their own and are not counted as independent corroboration.
"""
from __future__ import annotations

TIER1_DOMAINS = {
    "reuters.com", "apnews.com", "bloomberg.com", "bbc.com", "bbc.co.uk", "ft.com",
    "wsj.com", "nytimes.com", "washingtonpost.com", "theguardian.com", "cnbc.com",
    "npr.org", "abcnews.go.com", "cbsnews.com", "nbcnews.com", "cnn.com",
    "latimes.com", "sfchronicle.com", "politico.com", "axios.com",
    # Regulators and courts: primary documents, not accounts of them.
    "osha.gov", "nhtsa.gov", "cpsc.gov", "saferproducts.gov", "justice.gov",
    "sec.gov", "ftc.gov", "europa.eu", "gov.uk", "canada.ca",
    "courtlistener.com",  # RECAP/PACER dockets: a primary court record
    # Non-English sources (added 2026-10-23): wire agencies, public broadcasters
    # and national newspapers. Tabloids and Chinese state agencies are left out
    # on purpose: they stay tier 2 and cannot carry a grave case alone.
    # Germany
    "tagesschau.de", "spiegel.de", "faz.net", "sueddeutsche.de", "zeit.de", "dpa.com",
    "handelsblatt.com", "heise.de",
    # France
    "lemonde.fr", "lefigaro.fr", "afp.com", "francetvinfo.fr", "france24.com", "lesechos.fr",
    # Italy
    "ansa.it", "corriere.it", "repubblica.it", "rainews.it", "ilsole24ore.com",
    # Spain
    "elpais.com", "efe.com", "rtve.es", "elmundo.es", "lavanguardia.com",
    # Netherlands
    "nos.nl", "nrc.nl", "volkskrant.nl", "anp.nl", "nu.nl",
    # Poland
    "pap.pl", "tvn24.pl", "wyborcza.pl", "rp.pl", "polsatnews.pl",
    # Japan
    "nhk.or.jp", "www3.nhk.or.jp", "news.web.nhk", "web.nhk", "asahi.com", "mainichi.jp", "yomiuri.co.jp", "nikkei.com",
    "kyodonews.jp", "jiji.com",
    # Korea
    "yna.co.kr", "yonhapnews.co.kr", "kbs.co.kr", "chosun.com", "joongang.co.kr", "hani.co.kr",
    "koreaherald.com", "koreatimes.co.kr", "khan.co.kr",
    # Switzerland and Austria (added 2026-10-25, after the first Swiss case
    # arrived with NZZ counted as an unknown regional paper)
    "nzz.ch", "tagesanzeiger.ch", "srf.ch", "rts.ch", "swissinfo.ch", "letemps.ch",
    "orf.at", "derstandard.at", "diepresse.com", "apa.at",
    # China, Hong Kong, Taiwan: independent or international newsrooms
    "scmp.com", "caixin.com", "caixinglobal.com", "cna.com.tw", "sixthtone.com", "rthk.hk",
}

# Domain suffixes of regulators and governments outside the US: primary documents, tier 1.
GOV_SUFFIXES = (
    ".gov", ".gov.uk", ".gouv.fr", ".bund.de", ".gov.it", ".gob.es", ".overheid.nl",
    ".gov.pl", ".go.jp", ".go.kr", ".gov.cn", ".gov.hk", ".gov.tw", ".gov.au", ".gc.ca",
    ".europa.eu", ".admin.ch", ".gv.at", ".gov.sg",
    # New Zealand government (WorkSafe NZ) and Japanese local governments
    # (added 2026-12-12).
    ".govt.nz", ".lg.jp",
)

# Court websites outside the government suffixes (added 2026-12-12): the module
# always promised courts tier 1, but these judgments and dockets counted as
# unknown regional press. Matched with their subdomains (portal.scscourt.org).
COURT_SITES = ("judiciaryni.uk", "judiciary.uk", "supremecourt.uk", "bailii.org", "scscourt.org")

TIER3_HINTS = (
    "reddit.com", "medium.com", "substack.com", "blogspot.", "wordpress.",
    "x.com", "twitter.com", "facebook.com", "instagram.com", "youtube.com",
    "tiktok.com", "quora.com", "pinterest.com",
    # Syndication portals. They do not report, they reprint someone else's text,
    # so as corroboration they are worth nothing: it is the same article under
    # another domain, and they were the usual trigger of the
    # single_source_wrappers flag.
    "yahoo.com", "msn.com", "aol.com", "news.google.com", "flipboard.com",
    "newsbreak.com", "smartnews.com", "inkl.com", "headtopics.com", "biztoc.com",
    # Their Asian counterparts (added 2026-12-15): Japanese reprint portals, a
    # blog platform, an AI aggregator writing in three languages, Sohu (its
    # article pages are mostly self-published accounts) and the self-publishing
    # platforms of Baidu, WeChat, Toutiao, NetEase, Phoenix and Autohome. Until
    # 0.2.7 they were tier 2 while yahoo.com and medium.com were tier 3.
    "news.yahoo.co.jp", "news.livedoor.com", "news.infoseek.co.jp", "excite.co.jp",
    "note.com", "biggo.com", "biggo.jp", "biggo.com.tw",
    "sohu.com", "baijiahao.baidu.com", "mp.weixin.qq.com", "toutiao.com", "dy.163.com",
    "feng.ifeng.com", "chejiahao.autohome.com.cn",
    # Chinese, Korean and Japanese social networks, video sites and portal
    # reprints, as x.com, youtube.com and tiktok.com above.
    "weibo.com", "weibo.cn", "zhihu.com", "bilibili.com", "douyin.com", "xiaohongshu.com",
    "kuaishou.com", "n.news.naver.com", "blog.naver.com", "v.daum.net", "news.goo.ne.jp",
    "nordot.app",
)

# Exact domains that cannot corroborate an incident. Not because they are
# "yellow", but because the register publishes allegations against named
# companies: whatever goes into a case has to survive that company's lawyer.
# A tabloid, or a site that retells someone else's news in its own words, will not.
TIER3_DOMAINS = {
    # Tabloids
    "dailymail.com", "dailymail.co.uk", "nypost.com", "mirror.co.uk",
    "metro.co.uk", "thesun.co.uk", "express.co.uk", "dailystar.co.uk",
    "nydailynews.com", "ibtimes.com", "ibtimes.co.uk", "people.com",
    "the-sun.com", "radaronline.com",
    # Rewrite farms and content farms: no reporting of their own
    "futurism.com", "interestingengineering.com", "techeblog.com",
    "uniladtech.com", "unilad.com", "ladbible.com", "dailydot.com",
    "boredpanda.com", "indy100.com", "motorbiscuit.com", "carscoops.com",
    "techbuzz.ai", "knowyourmeme.com", "gizmochina.com", "wccftech.com",
    "cybernews.com", "tweaktown.com",
}


# Editions of one newsroom under different domains (added 2026-12-15). The
# Chinese and English editions of Caixin, Huanqiu and Global Times, Xinhua and
# its English site are one source, not two: the English text is usually a
# translation of the Chinese one, so text similarity does not catch it. A domain
# in a group takes all its subdomains with it (cn.nikkei.com, asia.nikkei.com).
SISTER_EDITIONS = (
    ("caixin.com", "caixinglobal.com"),
    ("huanqiu.com", "globaltimes.cn"),
    ("xinhuanet.com", "news.cn", "xinhua.net", "xinhua.org"),
    ("people.com.cn", "people.cn"),
    ("chinanews.com.cn", "chinanews.com", "ecns.cn"),
    ("thepaper.cn", "sixthtone.com"),
    ("cctv.com", "cctv.cn", "cntv.cn", "cgtn.com", "yangshipin.cn"),
    ("chinadaily.com.cn", "chinadailyhk.com", "chinadailyasia.com"),
    ("yicai.com", "yicaiglobal.com"),
    ("china.com.cn", "china.org.cn"),
    ("jiqizhixin.com", "syncedreview.com"),
    ("36kr.com", "kr-asia.com"),
    ("zaobao.com.sg", "zaobao.com"),
    ("sina.com.cn", "sina.cn", "sina.com"),
    ("ifeng.com", "ifeng.com.cn"),
    ("ft.com", "ftchinese.com"),
    ("voanews.com", "voachinese.com"),
    ("nikkei.com", "nikkei.co.jp"),
    ("sankei.com", "japan-forward.com"),
    ("digitimes.com.tw", "digitimes.com"),
    ("cna.com.tw", "focustaiwan.tw"),
    ("ltn.com.tw", "taipeitimes.com"),
    ("yna.co.kr", "yonhapnews.co.kr", "yonhapnewstv.co.kr"),
    ("joongang.co.kr", "joins.com", "koreajoongangdaily.com"),
    ("hankyung.com", "kedglobal.com"),
    ("thelec.kr", "thelec.net"),
    ("nhk.or.jp", "web.nhk", "nhk.jp"),
    ("kyodonews.jp", "kyodonews.net"),
    ("biggo.com", "biggo.jp", "biggo.com.tw"),
    ("notebookcheck.net", "notebookcheck.biz", "notebookcheck.com"),
    ("techtimes.com", "techtimes.co.uk"),
    ("bbc.com", "bbc.co.uk"),
    ("theguardian.com", "guardian.co.uk"),
    ("dailymail.co.uk", "dailymail.com"),
)

# Second-level suffixes under which the registrable domain has three labels
# (scmp.com but asahi.co.jp, yna.co.kr, chinadaily.com.cn, tribune.com.pk).
# Under a two-letter country code any of these second labels counts; the list
# below adds the few generic ones that are not under a country code.
_SECOND_LABELS = {
    "co", "com", "net", "org", "gov", "go", "ac", "edu", "or", "ne", "gob", "govt", "police",
    "nhs", "mil", "nic", "gouv", "lg", "gv",
}
# Names under a country code that look like a suffix but are one outlet.
_NOT_SUFFIXES = {"net.hr"}

# Hosts whose subdomains are different publishers (blogs, sites of different
# newsrooms of one company): a subdomain there is its own outlet.
_SHARED_HOSTS = {
    "go.com", "blogspot.com", "wordpress.com", "substack.com", "medium.com", "github.io",
    "tumblr.com", "wixsite.com", "weebly.com", "yahoo.com", "msn.com", "google.com",
    "squarespace.com", "beehiiv.com", "ghost.io",
}


def _norm(domain: str | None) -> str:
    return (domain or "").lower().strip().rstrip(".").removeprefix("www.")


def _is_official(d: str) -> bool:
    return any(d.endswith(s) or d == s.lstrip(".") for s in GOV_SUFFIXES) \
        or any(d == c or d.endswith("." + c) for c in COURT_SITES)


def _registrable(d: str) -> str:
    labels = d.split(".")
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _SECOND_LABELS \
            and ".".join(labels[-2:]) not in _NOT_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


# Language and mobile prefixes of one host (english.beijing.gov.cn is the
# English page of beijing.gov.cn). Stripped for official domains, which
# otherwise keep their full host.
_EDITION_PREFIXES = ("english.", "en.", "eng.", "m.", "mobile.", "www.")


def _strip_edition(d: str) -> str:
    changed = True
    while changed:
        changed = False
        for p in _EDITION_PREFIXES:
            if d.startswith(p) and d.count(".") > 1:
                d, changed = d[len(p):], True
    return d


def outlet_of(domain: str | None) -> str:
    """The newsroom a domain belongs to.

    The first domain of its sister-edition group; otherwise its registrable
    domain (asia.nikkei.com and cn.nikkei.com are nikkei.com). Two exceptions
    keep the full host: government and court domains, because two agencies
    under one government suffix are two bodies (hse.gov.uk and gov.uk,
    mem.gov.cn and www.gov.cn), only without a language or mobile prefix
    (english.beijing.gov.cn is beijing.gov.cn), and shared hosts where each subdomain is a
    different publisher (abcnews.go.com and espn.go.com, blogs on substack.com).
    """
    d = _norm(domain)
    if not d:
        return ""
    for group in SISTER_EDITIONS:
        if any(d == g or d.endswith("." + g) for g in group):
            return group[0]
    d = _strip_edition(d)
    if _is_official(d):
        return d
    reg = _registrable(d)
    if reg in _SHARED_HOSTS:
        return d
    return reg


def same_outlet(a: str | None, b: str | None) -> bool:
    """Two domains of one newsroom: equal, sister editions, or subdomains of one
    registrable domain (`outlet_of`)."""
    x, y = outlet_of(a), outlet_of(b)
    return bool(x) and x == y


def tier_of(domain: str | None) -> int:
    """1: agencies, national media, regulators; 2: regional and trade press;
    3: blogs, social networks, tabloids, syndication portals, never enough alone.

    An unknown domain stays tier 2 on purpose. A local paper that alone wrote
    about an incident at a warehouse in its town is the register's main value,
    and requiring it to be on an allow-list would lose exactly what the wire
    agencies do not have.
    """
    if not domain:
        return 3
    d = domain.lower().removeprefix("www.")
    if d in TIER1_DOMAINS or any(d.endswith(s) or d == s.lstrip(".") for s in GOV_SUFFIXES) \
            or any(d == c or d.endswith("." + c) for c in COURT_SITES):
        return 1
    # Match by domain, not by substring.
    #
    # `any(h in d ...)` demoted `vox.com`, `linux.com` and `phoenix.com` through
    # the substring `x.com`, taking corroboration away from real outlets. A hint
    # now has to equal the domain or be its suffix at a dot boundary.
    if d in TIER3_DOMAINS or any(
        d == h.rstrip(".") or d.endswith("." + h.rstrip(".")) or
        (h.endswith(".") and h[:-1] in d.split("."))
        for h in TIER3_HINTS
    ):
        return 3

    # An unknown domain stays tier 2 deliberately: there are thousands of
    # regional outlets, listing them in advance is impossible, and demoting every
    # unknown one to tier 3 would switch corroboration off altogether. The cost
    # of this assumption is carried not by this gate but by the tier 1
    # requirement for grave cases with a named company, exactly where a mistake
    # is most expensive.
    return 2
