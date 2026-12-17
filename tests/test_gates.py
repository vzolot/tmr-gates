"""Tests of the publication gates.

These rules are the only thing standing between an automaton and a public
accusation against a named company. So they are checked by code, not by
review: "it seems to work" is not enough here.

    pytest, or: python tests/test_gates.py
"""
from __future__ import annotations

from datetime import date, timedelta

from tmr_gates.config import Config, DEFAULTS
from tmr_gates.tiers import same_outlet, tier_of
from tmr_gates.gates import (
    check_is_incident,
    court_document,
    official_report,
    primary_document,
    evaluate,
    material_disagreements,
    independent_domains,
    precheck_sources,
    precheck_verification,
    strip_private_names,
)

CFG = Config(dict(DEFAULTS))

OK_VERIFICATION = {
    "same_event": True,
    "verification_score": 0.93,
    "disagreements": [],
    # The event type is as much a publication condition as the date or two
    # domains: a register of incidents does not publish what is not an incident.
    "incident_type": "collision",
    "severity": "minor_injury",
    # The check_robot_subject gate (2026-10-03) requires a robot in the account:
    # a lawsuit by the family of a person shot by an ICE agent passed everything
    # else and was published as TMR-0776.
    "title": "Delivery robot struck a pedestrian in Austin",
    "summary": "A Starship delivery robot collided with a pedestrian on Tuesday.",
    "category": "delivery",
    "robot_model": "Starship",
}
OK_ADVERSARIAL = {"risk_score": 0.05, "red_flags": [], "blocking": []}

TIER1 = {"url": "https://reuters.com/a", "domain": "reuters.com",
         "article_text": "A delivery robot struck a pedestrian in Austin on Tuesday. " * 20,
         "published_at": "2026-07-20"}
TIER1B = {"url": "https://bbc.com/b", "domain": "bbc.com",
          "article_text": "Officials said the machine collided with a person near the campus. " * 20,
          "published_at": "2026-07-20"}
TIER2 = {"url": "https://kxan.com/c", "domain": "kxan.com",
         "article_text": "Local police confirmed the collision outside the university. " * 20,
         "published_at": "2026-07-21"}
TIER3 = {"url": "https://reddit.com/r/x/d", "domain": "reddit.com",
         "article_text": "Saw a robot hit someone downtown today, wild stuff. " * 20,
         "published_at": "2026-07-20"}


def check(name: str, condition: bool) -> bool:
    print(f"  {'PASS' if condition else 'FAIL'}  {name}")
    return condition


def main() -> int:
    print("\nGates for automatic publication\n")
    ok = True

    # A single tier 3 source never publishes, under any conditions
    d = evaluate(cfg=CFG, sources=[TIER3], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("single tier3 source never publishes", not d.publish)

    # Even several tier 3 domains are not enough
    tier3b = {**TIER3, "url": "https://x.com/e", "domain": "x.com",
              "article_text": "Different wording about a robot hitting someone. " * 20}
    d = evaluate(cfg=CFG, sources=[TIER3, tier3b], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("several tier3 domains still never publish", not d.publish)

    # Two tier 1 sources with a score above the threshold publish on their own
    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("two tier1 sources with score 0.93 publish", d.publish)

    # The stronger rule for accusations: grave harm requires tier 1
    d = evaluate(cfg=CFG, sources=[TIER2, {**TIER2, "url": "https://wfaa.com/f",
                 "domain": "wfaa.com", "article_text": "Another regional account entirely. " * 20}],
                 verification=OK_VERIFICATION, adversarial=OK_ADVERSARIAL,
                 company="Starship", severity="fatality", incident_type="collision", date_of_incident="2026-07-20")
    ok &= check("named company plus fatality needs a tier1 source", not d.publish)

    # Two domains are no longer enough for a fatality with a named company:
    # `grave_min_sources` used to equal the ordinary threshold, so the stronger
    # requirement strengthened nothing.
    d = evaluate(cfg=CFG, sources=[TIER1, TIER2], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="fatality", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("named company plus fatality needs more than two sources", not d.publish)

    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B, TIER2], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="fatality", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("named company plus fatality with three sources publishes", d.publish)

    # Low score
    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B],
                 verification={**OK_VERIFICATION, "verification_score": 0.7},
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("verification score below threshold blocks", not d.publish)

    # Contradictions in key facts
    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B],
                 verification={**OK_VERIFICATION, "disagreements": ["sources name different cities"]},
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("disagreement on key facts blocks", not d.publish)

    # A blocking flag from the adversarial pass
    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                 adversarial={"risk_score": 0.2, "red_flags": [],
                              "blocking": [{"flag": "unattributed_accusation",
                                            "evidence": "says the firm ignored safety rules"}]},
                 company="Starship", severity="minor_injury", incident_type="collision", date_of_incident="2026-07-20")
    ok &= check("unattributed accusation is blocked by the adversarial pass", not d.publish)

    # A date in the future
    future = (date.today() + timedelta(days=10)).isoformat()
    d = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident=future)
    ok &= check("incident date in the future blocks", not d.publish)

    # Kill switch
    off = Config({**DEFAULTS, "auto_publish": False})
    d = evaluate(cfg=off, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("kill switch stops everything", not d.publish)

    print("\nSyndication and independence\n")
    syndicated = {**TIER1, "url": "https://otheroutlet.com/g", "domain": "otheroutlet.com"}
    domains = independent_domains([TIER1, syndicated])
    ok &= check("same text on two domains counts as one source", len(domains) == 1)
    ok &= check("different texts count separately",
                len(independent_domains([TIER1, TIER1B])) == 2)
    def _src(domain, text):
        return {"url": f"https://{domain}/a", "domain": domain, "article_text": text * 20,
                "published_at": "2026-07-20"}
    cn = _src("caixin.com", "Chinese edition text about the robot accident in the factory. ")
    en = _src("caixinglobal.com", "An English translation written quite differently, different words. ")
    ok &= check("sister editions count as one source (Caixin, Caixin Global)",
                len(independent_domains([cn, en])) == 1)
    ok &= check("sister editions count as one source (Huanqiu, Global Times)",
                len(independent_domains([_src("huanqiu.com", "Text one about a humanoid robot. "),
                                         _src("globaltimes.cn", "Unrelated wording entirely here now. ")])) == 1)
    ok &= check("a subdomain is the same outlet (asia.nikkei.com, nikkei.com)",
                len(independent_domains([_src("nikkei.com", "Japanese text about an AGV crash. "),
                                         _src("asia.nikkei.com", "English story with other wording. ")])) == 1)
    ok &= check("english.news.cn and xinhuanet.com are one outlet",
                len(independent_domains([_src("xinhuanet.com", "Xinhua Chinese copy of the event. "),
                                         _src("english.news.cn", "Xinhua English copy, rewritten fully. ")])) == 1)
    ok &= check("sibling subdomains are one outlet (cn.nikkei.com, asia.nikkei.com)",
                len(independent_domains([_src("cn.nikkei.com", "Chinese edition text on the crash. "),
                                         _src("asia.nikkei.com", "Another rewritten English text. ")])) == 1)
    ok &= check("FT Chinese is the FT", len(independent_domains([
        _src("ftchinese.com", "FT Chinese text about the recall. "),
        _src("ft.com", "FT English story, other words. ")])) == 1)
    ok &= check("two agencies under one government suffix stay separate (gov.uk, hse.gov.uk)",
                len(independent_domains([_src("gov.uk", "Government notice on the incident. "),
                                         _src("hse.gov.uk", "Regulator's own report, different. ")])) == 2)
    ok &= check("three-label registrable domains (news.ltn.com.tw, ec.ltn.com.tw) are one outlet",
                len(independent_domains([_src("news.ltn.com.tw", "Liberty Times story one. "),
                                         _src("ec.ltn.com.tw", "Liberty Times other desk text. ")])) == 1)
    for x, y in [("joongang.co.kr", "koreajoongangdaily.com"), ("hankyung.com", "kedglobal.com"),
                 ("thelec.kr", "thelec.net"), ("zaobao.com.sg", "zaobao.com"),
                 ("china.org.cn", "china.com.cn"), ("jiqizhixin.com", "syncedreview.com"),
                 ("36kr.com", "kr-asia.com"), ("sankei.com", "japan-forward.com"),
                 ("digitimes.com.tw", "digitimes.com"), ("beijing.gov.cn", "english.beijing.gov.cn"),
                 ("www.gov.cn", "english.www.gov.cn")]:
        ok &= check(f"one newsroom or body: {x} and {y}",
                    len(independent_domains([_src(x, "First text about the event. "),
                                             _src(y, "Second, differently written text. ")])) == 1)
    for x, y in [("thenews.com.pk", "tribune.com.pk"), ("rri.co.id", "koranmanado.co.id"),
                 ("pib.gov.in", "dgms.gov.in"), ("met.police.uk", "northumbria.police.uk"),
                 ("nation.co.ke", "standardmedia.co.ke")]:
        ok &= check(f"separate outlets or bodies: {x} and {y}",
                    len(independent_domains([_src(x, "First text about the event. "),
                                             _src(y, "Second, differently written text. ")])) == 2)
    yna_en = _src("en.yna.co.kr", "Yonhap English text about the fatal crash. ")
    yna = _src("yna.co.kr", "Yonhap Korean text, written in other words here. ")
    ok &= check("collapsed editions keep the better tier, either order",
                independent_domains([yna_en, yna]) == ["yna.co.kr"]
                and independent_domains([yna, yna_en]) == ["yna.co.kr"])
    for x, y in [("en.news.am", "news.am"), ("m.news.de", "news.de"), ("magazine.web.de", "web.de"),
                 ("danas.net.hr", "net.hr"), ("finance.biggo.com", "finance.biggo.jp"),
                 ("notebookcheck.net", "notebookcheck.biz"), ("techtimes.com", "techtimes.co.uk")]:
        ok &= check(f"one outlet: {x} and {y}", same_outlet(x, y))
    ok &= check("Japanese reprint portal is tier3", tier_of("news.yahoo.co.jp") == 3)
    ok &= check("Sohu and Baijiahao are tier3, a lookalike domain is not",
                tier_of("www.sohu.com") == 3 and tier_of("baijiahao.baidu.com") == 3
                and tier_of("am.sohu.com") == 3 and tier_of("denote.com") == 2)
    import itertools
    caixin_text = "Caixin reports that the delivery robot struck a cyclist on the bridge. " * 3
    sets = [
        [_src("qq.com", "QQ own short note about a crash on a bridge in the city. "),
         {**_src("finance.sina.com.cn", "x"), "article_text": caixin_text * 20},
         _src("caixinglobal.com", "English translation in quite different words here. "),
         {**_src("caixin.com", "x"), "article_text": caixin_text * 20}],
        [{**_src("163.com", "x"), "article_text": ("The Paper says the robot fell. " * 3) * 20},
         {**_src("thepaper.cn", "x"), "article_text": ("The Paper says the robot fell. " * 3) * 20},
         _src("sixthtone.com", "Sixth Tone English report, other wording entirely. ")],
    ]
    for srcs in sets:
        results = {tuple(sorted(independent_domains(list(p)))) for p in itertools.permutations(srcs)}
        ok &= check(f"count does not depend on order: {sorted(results)}", len(results) == 1)
    import random
    voc = ("the a robot delivery vehicle struck pedestrian police said company statement on monday city street "
           "driver passenger hospital injured minor crash sidewalk camera footage video operator remote fleet "
           "service suspended investigation local officials incident reported afternoon near intersection "
           "witness told reporters spokesperson declined comment safety review data recorder speed limit").split()
    rnd = random.Random(95)
    words = [rnd.choice(voc) for _ in range(380)]
    cut = random.Random(1095)
    k = len(words) // 6
    st = cut.randint(0, len(words) - k)
    original = {"url": "https://original.example/a", "domain": "original.example", "article_text": " ".join(words)}
    reprint = {"url": "https://reprint.example/a", "domain": "reprint.example",
               "article_text": " ".join(words[:st] + words[st + k:])}
    ok &= check("a reprint missing a sixth of the words is one source in either order",
                len(independent_domains([original, reprint])) == 1
                and len(independent_domains([reprint, original])) == 1)
    ok &= check("reprint plus both Caixin editions is two sources, not three",
                sorted(independent_domains(sets[0])) == ["caixin.com", "qq.com"])
    from tmr_gates.gates import origin_outlets
    menu = "首页 新闻 图片来源 财经 科技 汽车 房产 体育 娱乐 " * 30 + "\n财经 科技 汽车 房产 体育 娱乐 首页 新闻 财经 科技 汽车 房产\n"
    body_zh = "某地一台配送机器人撞倒行人，当地警方已介入调查。" * 8
    portal = _src("163.com", menu + "来源：澎湃新闻 " + body_zh)
    sixth = _src("sixthtone.com", "A delivery robot knocked down a pedestrian, police are investigating. " * 6)
    ok &= check("a portal reprint naming The Paper after a long menu plus Sixth Tone is one source",
                len(independent_domains([portal, sixth])) == 1
                and len(independent_domains([sixth, portal])) == 1)
    ok &= check("a portal reprint plus the outlet itself is one source",
                len(independent_domains([portal, _src("thepaper.cn", body_zh + "澎湃")])) == 1)
    for form in ("来源 | 澎湃新闻", "来源丨澎湃新闻", "来源/澎湃新闻", "稿件来源：《澎湃新闻》", "转载自澎湃新闻",
                 "本文来自澎湃新闻"):
        ok &= check(f"reprint form {form}", origin_outlets(menu + form + " " + body_zh) == {"thepaper.cn"})
    for form, want in (("新华社北京12月16日电 记者", "xinhuanet.com"), ("中新网上海12月16日电", "chinanews.com.cn"),
                       ("央视网消息：", "cctv.com"), ("\n据财新报道，一台机器人", "caixin.com"),
                       ("(서울=연합뉴스) 홍길동 기자 = 로봇이", "yna.co.kr"),
                       ("SACRAMENTO, Calif. (AP) \u2014 The DMV", "apnews.com"),
                       ("BEIJING (Reuters) - A robotaxi", "reuters.com"),
                       ("WASHINGTON, Nov 8 (Reuters) - The agency", "reuters.com"),
                       ("SEOUL, Dec. 16 (Yonhap) -- A robot", "yna.co.kr"),
                       ("SAN FRANCISCO (AP) \u2014 A Waymo", "apnews.com")):
        ok &= check(f"wire byline {want}: {form[:22]}", origin_outlets("Menu Home News " * 20 + "\n" + form + " text") == {want})
    for credit in ("图片来源：新华社", "视频来源：新华社", "数据来源：新华社", "消息来源：新华社", "(사진=연합뉴스)",
                   "(그래픽=연합뉴스)", "来源：APPSO", "来源：共同体", "来源：澎湃号·湃客", "The Associated Press (AP) - said",
                   "多家媒体包括澎湃新闻也关注了此事", "记者引述据新华社报道称",
                   "社会の新着 【アンタルヤ共同】国連気候変動枠組み条約", "资料图 来源：新华社", "图为事故现场。来源：新华社",
                   "\n来源：新华社视频截图", "\n来源：财新数据通", "，来源：第一财经研究院", "\n来源：澎湃新闻·澎湃号·湃客",
                   "报道称据央视网消息", "(사진=연합뉴스)\n홍길동 기자 =", "officials said NASA (Reuters) - added",
                   "图为北京市海淀区事故现场的情况。\n来源：新华社", "（图为事故现场）\n\n来源：新华社", "资料图片\n\n\n来源：新华社",
                   "\n来源：新华社 摄", "\n来源：财新网视频", "\n相关阅读 来源：新华社", "\n推荐阅读\n来源：澎湃新闻",
                   "\nVIDEO (Reuters) - clip", "\nFILE (AP) \u2014 photo", "\nREAD MORE (Reuters) - more", "\nPHOTOS (AP) - more", "\nUPDATED (Reuters) - more"):
        ok &= check(f"credit or mention is not a reprint: {credit.strip()}", origin_outlets(body_zh + credit + body_zh) == set())
    for form in ("（来源：澎湃新闻）", "【来源：澎湃新闻】"):
        ok &= check(f"reprint form {form}", origin_outlets(menu + form + body_zh) == {"thepaper.cn"})
    d1 = _src("jiemian.com", "本报记者 " + body_zh + "\n资料图 来源：新华社")
    d2 = _src("bjnews.com.cn", "新京报讯 机器人伤人后续，公司回应。" * 8 + "\n资料图 来源：新华社")
    ok &= check("same photo credit line keeps two outlets apart", len(independent_domains([d1, d2])) == 2)
    a = _src("jiemian.com", "本报记者 " + body_zh + "图片来源：新华社")
    b = _src("bjnews.com.cn", "新京报讯 机器人伤人后续，公司回应。" * 8 + "图片来源：新华社")
    ok &= check("two outlets with the same photo credit stay two", len(independent_domains([a, b])) == 2)
    ok &= check("a page naming two origins names none",
                origin_outlets("来源：澎湃新闻 " + body_zh + " 新华社北京12月16日电 ") == set())
    ok &= check("two portal reprints of the same outlet are one source",
                len(independent_domains([portal, _src("sina.com.cn", "转载自澎湃新闻 " + "机器人撞人事件后续，公司回应。" * 8)])) == 1)
    other = _src("163.com", "新华社北京12月16日电 " + "工厂机器人致工人受伤，应急管理部门调查。" * 8)
    ok &= check("a byline never splits one portal into two sources",
                len(independent_domains([portal, other])) == 1)
    lv1 = _src("news3lv.com", "Menu\nLAS VEGAS (AP) \u2014 A robotaxi hit a cyclist downtown. " * 5)
    lv2 = _src("news3lv.com", "Our own reporting from the scene, with witnesses and police statements. " * 5)
    ok &= check("one domain with a wire copy and its own story is still one source",
                len(independent_domains([lv1, lv2])) == 1)
    sina = [_src("sina.com.cn", "来源：澎湃新闻 " + body_zh),
            _src("k.sina.com.cn", "新华社北京12月16日电 " + "工厂机器人致工人受伤，应急管理部门调查。" * 8),
            _src("finance.sina.com.cn", "公司股价下跌，市场关注机器人安全问题。" * 8)]
    ok &= check("three pages of one portal are one source", len(independent_domains(sina)) == 1)
    ok &= check("a byline inside the window is read", origin_outlets("x" * 2990 + "\n来源：澎湃新闻") == {"thepaper.cn"})
    ok &= check("a byline past the window is not read", origin_outlets("x" * 3000 + "\n来源：澎湃新闻") == set())
    ok &= check("different newsrooms still count separately (Caixin, SCMP)",
                len(independent_domains([cn, _src("scmp.com", "SCMP's own reporting on it. ")])) == 2)
    ok &= check("sibling subdomains of a portal host stay separate (abcnews.go.com, espn.go.com)",
                len(independent_domains([_src("abcnews.go.com", "ABC report on a robotaxi. "),
                                         _src("espn.go.com", "Some other newsroom wrote this. ")])) == 2)

    print("\nSource quality\n")
    tabloid = {"url": "https://dailymail.co.uk/x", "domain": "dailymail.co.uk",
               "article_text": "A robot went berserk at the warehouse, sources say. " * 20,
               "published_at": "2026-07-20"}
    syndicated_portal = {"url": "https://autos.yahoo.com/y", "domain": "autos.yahoo.com",
                         "article_text": "Entirely different wording about the same crash. " * 20,
                         "published_at": "2026-07-20"}
    ok &= check("tabloid is tier3", tier_of("dailymail.co.uk") == 3)
    ok &= check("republishing portal is tier3", tier_of("autos.yahoo.com") == 3)
    ok &= check("rewrite farm is tier3", tier_of("futurism.com") == 3)
    ok &= check("local paper stays tier2", tier_of("statesman.com") == 2)
    ok &= check("trade press stays tier2", tier_of("therobotreport.com") == 2)
    ok &= check("agency stays tier1", tier_of("reuters.com") == 1)
    ok &= check("tier3 does not count as an independent domain",
                independent_domains([TIER1, tabloid, TIER3]) == ["reuters.com"])
    d = evaluate(cfg=CFG, sources=[TIER1, tabloid], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("one real outlet plus a tabloid is not two sources", not d.publish)
    d = evaluate(cfg=CFG, sources=[TIER1, syndicated_portal], verification=OK_VERIFICATION,
                 adversarial=OK_ADVERSARIAL, company="Starship", severity="minor_injury", incident_type="collision",
                 date_of_incident="2026-07-20")
    ok &= check("one real outlet plus a portal reprint is not two sources", not d.publish)

    print("\nEarly exits must never be more permissive than the gates\n")
    # Both early exits exist only so that the model is not paid for material the
    # gates will reject anyway. So the one property to prove is that a failed
    # early exit always means a failed evaluate on the same data. The converse
    # is not needed: the gates are allowed to reject more.
    syndicated_pair = [TIER1, {**TIER1, "url": "https://otheroutlet.com/h",
                               "domain": "otheroutlet.com"}]
    cases = [
        ("one independent domain", syndicated_pair, OK_VERIFICATION, "2026-07-20"),
        ("only tier3 domains", [TIER3, {**TIER3, "url": "https://x.com/i", "domain": "x.com",
          "article_text": "A completely different retelling of the same thing. " * 20}],
         OK_VERIFICATION, "2026-07-20"),
        ("not the same event", [TIER1, TIER1B],
         {**OK_VERIFICATION, "same_event": False}, "2026-07-20"),
        ("verification score below threshold", [TIER1, TIER1B],
         {**OK_VERIFICATION, "verification_score": 0.4}, "2026-07-20"),
        ("date of incident missing", [TIER1, TIER1B], OK_VERIFICATION, None),
        ("sources disagree on key facts", [TIER1, TIER1B],
         {**OK_VERIFICATION, "disagreements": ["different company"]}, "2026-07-20"),
    ]
    for name, sources, verification, incident_date in cases:
        pre = precheck_sources(cfg=CFG, sources=sources)
        early = precheck_verification(
            cfg=CFG, verification=verification, date_of_incident=incident_date,
            date_precision="day" if incident_date else None, sources=sources)
        skipped = not (pre.publish and early.publish)
        full = evaluate(cfg=CFG, sources=sources, verification=verification,
                        adversarial=OK_ADVERSARIAL, company="Starship",
                        severity="minor_injury", incident_type="collision", date_of_incident=incident_date)
        ok &= check(f"{name}: skipped early", skipped)
        ok &= check(f"{name}: gates would have refused it anyway", not full.publish)

    # And the other way round: what the gates publish, no early exit may stop.
    pre = precheck_sources(cfg=CFG, sources=[TIER1, TIER1B])
    early = precheck_verification(cfg=CFG, verification=OK_VERIFICATION,
                                  date_of_incident="2026-07-20", date_precision="day",
                                  sources=[TIER1, TIER1B])
    ok &= check("a publishable case passes both early exits", pre.publish and early.publish)

    print("\nWhat counts as a disagreement\n")
    # The gates refused for any item in the `disagreements` list, and the model
    # listed there a source's silence and differences in retelling alike. That
    # produced 59 cases marked Disputed, and the publishing circuit breaker
    # tripped on that share. Now the model judges materiality and the
    # expression is a safeguard.

    # 1. The current form: the model's decision on materiality is respected.
    for label, item, keep in [
        ("model says material", {"fact": "robot_model", "material": True,
                                 "detail": "S1 identifies the H1, S2 the G1."}, True),
        ("model says immaterial", {"fact": "other", "material": False,
                                   "detail": "S1 calls it a performance, S2 a routine."}, False),
        ("material but no detail is not dismissed", {"fact": "severity", "material": True}, True),
        # The model's decision is final even when the explanation looks weak.
        # The expression that read `detail` cancelled real contradictions: "This
        # is a contradiction, not merely a difference in wording" died on the
        # word "wording", and "S3 does not mention the injury count" on the
        # silence of the third source. What the model called material stays.
        ("model decides, the regex does not overrule it",
         {"fact": "date", "material": True,
          "detail": "S1 gives the publication date as Feb 8, S3 as Feb 9."}, True),
    ]:
        ok &= check(label, bool(material_disagreements([item])) == keep)

    # 2. Old records are bare strings judged by the expression alone. Every one
    #    is taken from the production audit log, from the cases that stopped
    #    publishing.
    for text, is_real in [
        ("S1 identifies the robot as the Unitree H1, while S2 identifies it as the G1.", True),
        ("S3 describes 'two unoccupied cars crashed into a manned vehicle,' which contradicts "
         "S1 and S2, which describe one unoccupied Zoox robotaxi colliding with a passenger "
         "vehicle.", True),
        ("The sources describe two different incidents: S1 covers a near-miss with a UPS truck, "
         "while S2 covers a separate crash in a parking lot.", True),
        ("S1 reports no collision occurred, while S2 reports an actual crash with property "
         "damage.", True),
        ("S1, S2 and S3 do not specify the robot model; S4 identifies it as H1.", False),
        ("S1 does not mention the injury; S2 says the worker was hospitalised.", False),
        ("S2 omits the company name entirely.", False),
        ("No source provides a precise date for the incident itself.", False),
        ("S1 states calls to traffic police surged from 8:57pm, while S2 states reports began "
         "around 9pm - a minor timing difference.", False),
        ("S1 identifies the location as Cupertino, while S2 describes it as near San Jose - "
         "these are adjacent cities and may refer to the same location.", False),
        ("S4 describes the routine as a 'martial arts routine' while S1 and S3 describe it more "
         "generally as a public performance.", False),
        ("Publication date vs incident date: S4 was published 2026-07-28 while S1 and S2 were "
         "published earlier.", False),
    ]:
        kept = bool(material_disagreements([text]))
        ok &= check(("real: " if is_real else "not a contradiction: ") + text[:58],
                    kept == is_real)

    print("\nWhat the register counts as an incident\n")
    # Three of the four most recent publications turned out not to be
    # incidents: a stock market debut and two partnerships. The adversarial
    # pass has a flag for this and never once raised it, so the line is now in code.
    for label, itype, severity, is_incident in [
        ("collision with injury", "collision", "minor_injury", True),
        ("fatality", "fatality", "fatality", True),
        ("recall with nobody hurt", "recall", "no_harm", True),
        ("near miss", "near_miss", "no_harm", True),
        ("regulator investigation", "investigation", "no_harm", True),
        ("malfunction with nobody hurt", "malfunction", "no_harm", True),
        ("collision where nobody was hurt is still a collision", "collision",
         "no_harm", True),
        ("fire where nobody was hurt", "fire", "no_harm", True),
        ("'injury' with no harm contradicts itself", "injury", "no_harm", False),
        ("stock market debut", "market_debut", "no_harm", False),
        ("business partnership announcement", "business partnership announcement",
         "no_harm", False),
        ("partnership and deployment announcement",
         "partnership and deployment announcement", "no_harm", False),
        ("funding round", "funding_round", "no_harm", False),
        ("product launch", "product launch", "no_harm", False),
        ("'other' with nobody hurt", "other", "no_harm", False),
        ("a free-text type with a real injury", "pedestrian struck and dragged by "
         "autonomous vehicle", "serious_injury", True),
        ("a free-text type with damage", "robot collapse during live demonstration",
         "property_damage", True),
        ("no type at all but somebody was hurt", None, "minor_injury", True),
        ("no type and nobody hurt", None, "no_harm", False),
        ("severity unknown", "collision", None, False),
    ]:
        reason = check_is_incident(itype, severity)
        ok &= check(label + (" is kept" if is_incident else " is refused"),
                    (reason is None) == is_incident)

    # A vocabulary type must not break because of the description around it.
    ok &= check("a described collision still reads as a collision",
                check_is_incident("rear-end collision", "minor_injury") is None)
    ok &= check("'non collision' is not smuggled in by the word collision",
                check_is_incident("business_announcement", "no_harm") is not None)

    print("\nPrivate names\n")
    cleaned, removed = strip_private_names(
        "Maria Gonzalez was struck by the delivery robot outside the campus."
    )
    ok &= check("private individual is removed", "Maria Gonzalez" not in (cleaned or ""))
    kept, _ = strip_private_names(
        "Company spokesperson Daniel Reeves said the fleet was grounded."
    )
    ok &= check("named spokesperson is kept", "Daniel Reeves" in (kept or ""))

    # The name pattern is just two capitalised words, so without these
    # exceptions it removed "Boston Dynamics" and "San Francisco" along with
    # surnames. This is not cosmetic: a vanished company name makes a case about
    # that company meaningless.
    known = {"Boston Dynamics", "Waymo"}
    for text, must_keep in [
        ("A Boston Dynamics robot struck a worker at the plant.", "Boston Dynamics"),
        ("A Waymo vehicle crashed with an suv in San Francisco, CA.", "San Francisco"),
        ("Agility Robotics said the unit stopped after the collision.", "Agility Robotics"),
        ("An employee at Traffic Materials Supplier, Llc was pinned.", "Traffic Materials"),
        ("The robot was deployed at Stanford University last spring.", "Stanford University"),
    ]:
        out, _ = strip_private_names(text, protected=known)
        ok &= check(f"kept: {must_keep}", must_keep in (out or ""))

    mixed, removed_mixed = strip_private_names(
        "A robot made by Nimble Robotics injured John Carter at the depot.", protected=known
    )
    ok &= check("company kept and person removed in the same sentence",
                "Nimble Robotics" in (mixed or "") and "John Carter" not in (mixed or ""))

    # Court texts of 2026-10-22: a capital inside a surname, an initial, a month in the middle
    for text, gone in [
        ("On April 25, 2019, Callum McTavish was driving a Tesla when he dropped his phone.", "McTavish"),
        ("Dr. Helen R. Varga used a Globus Excelsius GPS robot to operate on Peter J. Osterman "
         "at Merit Health River Oaks in Mississippi.", "Osterman"),
        ("Dr. Helen R. Varga used a Globus Excelsius GPS robot to operate on Peter J. Osterman "
         "at Merit Health River Oaks in Mississippi.", "Varga"),
        ("The plaintiff Ruth May Pellow was injured by the machine.", "Pellow"),
    ]:
        out, _ = strip_private_names(text, protected=known | {"Globus Medical"})
        ok &= check(f"removed: {gone}", gone not in (out or ""))
    for text, must_keep in [
        ("Dr. Helen R. Varga used a Globus Excelsius GPS robot to operate on a patient "
         "at Merit Health River Oaks in Mississippi.", "Globus Excelsius"),
        ("Dr. Helen R. Varga used a robot to operate on a patient at Merit Health River Oaks.", "Merit Health River Oaks"),
        ("The passenger was injured on Rosa L. Jones Drive in Cocoa, Florida.", "Rosa L. Jones Drive"),
        ("The veteran was treated at the Ralph H. Johnson VAMC after the injury.", "Ralph H. Johnson VAMC"),
        ("His wife sued under the Federal Tort Claims Act after he was injured.", "Federal Tort Claims Act"),
        ("A worker was injured near the San Francisco Bay shoreline.", "San Francisco Bay"),
        ("The May Mobility shuttle struck and injured a cyclist.", "May Mobility"),
    ]:
        out, _ = strip_private_names(text, protected=known | {"Globus Medical"})
        ok &= check(f"kept: {must_keep}", must_keep in (out or ""))

    print("\nCourt documents\n")
    # A complaint with its text is a public record; it needs no second outlet.
    COURT = {"url": "https://www.courtlistener.com/docket/1/x-v-y/", "domain": "courtlistener.com",
             "title": "Doe v. Robot Co. (D. Mass., No. 1:26-cv-1)", "published_at": "2026-03-20",
             "tier": 1, "article_text": "COMPLAINT. Plaintiff alleges the surgical robot arm moved unexpectedly. " * 40}
    ok &= check("court document with text is recognised", court_document([COURT]))
    ok &= check("docket without text is not a document",
                not court_document([{**COURT, "article_text": "Docket entry 1."}]))
    pre = precheck_sources(cfg=CFG, sources=[COURT])
    ok &= check("court document alone passes the source precheck", pre.publish)
    alone = evaluate(cfg=CFG, sources=[COURT], verification=OK_VERIFICATION, adversarial=OK_ADVERSARIAL,
                     company="Robot Co.", severity="minor_injury", date_of_incident="2026-01-10",
                     date_precision="day", today=date(2026, 7, 21))
    ok &= check("court document alone publishes a non-grave case", alone.publish)
    low = evaluate(cfg=CFG, sources=[COURT], verification={**OK_VERIFICATION, "verification_score": 0.78},
                   adversarial=OK_ADVERSARIAL, company="Robot Co.", severity="minor_injury",
                   date_of_incident="2026-01-10", date_precision="day", today=date(2026, 7, 21))
    ok &= check("court document alone passes with score 0.78 (court threshold 0.75)", low.publish)
    press_low = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification={**OK_VERIFICATION, "verification_score": 0.78},
                         adversarial=OK_ADVERSARIAL, company="Robot Co.", severity="minor_injury",
                         date_of_incident="2026-01-10", date_precision="day", today=date(2026, 7, 21))
    ok &= check("press-only case still needs 0.80", not press_low.publish)
    grave = evaluate(cfg=CFG, sources=[COURT], verification=OK_VERIFICATION, adversarial=OK_ADVERSARIAL,
                     company="Robot Co.", severity="fatality", date_of_incident="2026-01-10",
                     date_precision="day", today=date(2026, 7, 21))
    ok &= check("court document: named company with a fatality publishes as an allegation", grave.publish)
    ok &= check("court document: grave rule recorded as waived", grave.checks.get("grave_waived") == "court_document")
    press_grave = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION, adversarial=OK_ADVERSARIAL,
                           company="Robot Co.", severity="fatality", date_of_incident="2026-01-10",
                           date_precision="day", today=date(2026, 7, 21))
    ok &= check("press: named company with a fatality still needs three sources", not press_grave.publish)
    flagged = {**OK_ADVERSARIAL, "risk_score": 0.6, "blocking": [
        {"flag": "named_private_individual", "evidence": "plaintiff named in the complaint"},
        {"flag": "unattributed_accusation", "evidence": "only the complaint alleges it"},
        {"flag": "stale_as_new", "evidence": "incident 2023, filing 2026"}]}
    waived = evaluate(cfg=CFG, sources=[COURT], verification=OK_VERIFICATION, adversarial=flagged,
                      company="Robot Co.", severity="minor_injury", date_of_incident="2023-10-31",
                      date_precision="day", today=date(2026, 7, 21))
    ok &= check("court document: complaint flags and risk 0.6 do not block", waived.publish)
    ok &= check("court document: waived flags are recorded",
                sorted(waived.checks.get("flags_waived") or []) == ["named_private_individual", "stale_as_new", "unattributed_accusation"])
    fake = evaluate(cfg=CFG, sources=[COURT], verification=OK_VERIFICATION,
                    adversarial={**flagged, "blocking": [{"flag": "satire_or_fake", "evidence": "x"}]},
                    company="Robot Co.", severity="minor_injury", date_of_incident="2023-10-31",
                    date_precision="day", today=date(2026, 7, 21))
    ok &= check("court document: other adversarial flags still block", not fake.publish)

    print("\nOfficial accident investigation reports\n")
    # A Chinese local government's 事故调查报告 is the record itself (2026-12-17).
    REPORT = {"url": "https://www.by.gov.cn/attachment/8/8109/8109624/11070610.pdf", "domain": "by.gov.cn",
              "title": "白云人和“6·14”一般机械伤害事故调查报告 - 广州市白云区人民政府", "published_at": "2026-10-26",
              "tier": 1, "article_text": "区政府成立了事故调查组。2026年6月14日，坯片叠料机器人机械臂将作业人员压住，经抢救无效死亡。" * 60}
    ok &= check("report with text is a document", official_report([REPORT]) and primary_document([REPORT]))
    ok &= check("report without text is not", not official_report([{**REPORT, "article_text": "短"}]))
    ok &= check("approval of a report is not the report",
                not official_report([{**REPORT, "title": "关于“6·14”一般机械伤害事故调查报告的批复"}]))
    ok &= check("other gov.cn page is not a report",
                not official_report([{**REPORT, "title": "机器人产业发展情况通报"}]))
    ok &= check("report title on a non-government domain is not a document",
                not official_report([{**REPORT, "domain": "thepaper.cn"}]))
    ok &= check("a report titled 关于...事故的调查报告 is a document",
                official_report([{**REPORT, "title": "关于观澜街道“8·25”触电死亡事故的调查报告 - 深圳市龙华区人民政府"}]))
    MENU = {**REPORT, "url": "https://www.lg.gov.cn/xxgk/zwgk/zdlyxxgk/scaq/sgdcbg/index.html", "domain": "lg.gov.cn",
            "title": "事故调查报告 - 龙岗政府在线", "article_text": "网站首页 信息公开 政务服务 互动交流 " * 120}
    ok &= check("a section index titled 事故调查报告 is not a document", not official_report([MENU]))
    ok &= check("a section index with a report-like body but no event in the title is not a document",
                not official_report([{**MENU, "article_text": REPORT["article_text"] + "事故调查组"}]))
    for t in ("《白云人和“6·14”一般机械伤害事故调查报告》解读",
              "白云人和“6·14”一般机械伤害事故调查报告公布",
              "白云人和“6·14”一般机械伤害事故调查报告整改措施落实情况评估报告"):
        ok &= check(f"not the report itself: {t[-6:]}", not official_report([{**REPORT, "title": t}]))
    ok &= check("text without the investigation commission in its first 3,000 characters is not a document",
                not official_report([{**REPORT, "article_text": "安全生产工作情况。" * 400 + "事故调查组"}]))
    ok &= check("press plus a section index is not a primary document", not primary_document([MENU, TIER1]))
    ok &= check("court_document stays CourtListener only", not court_document([REPORT]))
    ok &= check("report alone passes the source precheck", precheck_sources(cfg=CFG, sources=[REPORT]).publish)
    rep = evaluate(cfg=CFG, sources=[REPORT], verification=OK_VERIFICATION, adversarial=flagged,
                   company="Wanbao", severity="fatality", date_of_incident="2026-06-14",
                   date_precision="day", today=date(2026, 12, 17), lang="zh")
    ok &= check("report alone publishes a named-company fatality under the document policy", rep.publish)
    ok &= check("report: grave rule recorded as waived by the report",
                rep.checks.get("grave_waived") == "official_report" and rep.checks.get("official_report"))
    rep_fake = evaluate(cfg=CFG, sources=[REPORT], verification=OK_VERIFICATION,
                        adversarial={**flagged, "blocking": [{"flag": "satire_or_fake", "evidence": "x"}]},
                        company="Wanbao", severity="fatality", date_of_incident="2026-06-14",
                        date_precision="day", today=date(2026, 12, 17), lang="zh")
    ok &= check("report: other adversarial flags still block", not rep_fake.publish)
    press_flagged = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION, adversarial=flagged,
                             company="Robot Co.", severity="minor_injury", date_of_incident="2023-10-31",
                             date_precision="day", today=date(2026, 7, 21))
    ok &= check("press: the same flags still block", not press_flagged.publish)
    bare = precheck_sources(cfg=CFG, sources=[{**COURT, "article_text": "Docket entry 1."}])
    ok &= check("bare docket entry alone does not pass", not bare.publish)

    # Press in another language: two of the three complaint flags are waived,
    # the risk ceiling is 0.5, everything else is the press policy.
    local_flags = {**OK_ADVERSARIAL, "risk_score": 0.45, "blocking": [
        {"flag": "named_private_individual", "evidence": "the worker is named"},
        {"flag": "stale_as_new", "evidence": "the accident was in August"}]}
    foreign_ok = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                          adversarial=local_flags, company="Robot Co.", severity="minor_injury",
                          date_of_incident="2026-07-15", date_precision="day",
                          today=date(2026, 7, 21), lang="de")
    ok &= check("foreign press: named individual and stale flags do not block, risk 0.45 passes", foreign_ok.publish)
    ok &= check("foreign press: waived flags are recorded",
                sorted(foreign_ok.checks.get("flags_waived") or []) == ["named_private_individual", "stale_as_new"])
    ok &= check("foreign press: policy recorded in checks", foreign_ok.checks.get("foreign_press") is True)
    english_same = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                            adversarial=local_flags, company="Robot Co.", severity="minor_injury",
                            date_of_incident="2026-07-15", date_precision="day",
                            today=date(2026, 7, 21), lang="en")
    ok &= check("English press: the same flags still block", not english_same.publish)
    no_lang = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                       adversarial=local_flags, company="Robot Co.", severity="minor_injury",
                       date_of_incident="2026-07-15", date_precision="day", today=date(2026, 7, 21))
    ok &= check("no language given means English policy", not no_lang.publish)
    foreign_accusation = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                                  adversarial={**local_flags, "blocking": [
                                      {"flag": "unattributed_accusation", "evidence": "x"}]},
                                  company="Robot Co.", severity="minor_injury",
                                  date_of_incident="2026-07-15", date_precision="day",
                                  today=date(2026, 7, 21), lang="ja")
    ok &= check("foreign press: unattributed accusation still blocks", not foreign_accusation.publish)
    foreign_risky = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                             adversarial={**OK_ADVERSARIAL, "risk_score": 0.6},
                             company="Robot Co.", severity="minor_injury",
                             date_of_incident="2026-07-15", date_precision="day",
                             today=date(2026, 7, 21), lang="ko")
    ok &= check("foreign press: risk 0.6 is above the 0.5 ceiling", not foreign_risky.publish)
    foreign_single = evaluate(cfg=CFG, sources=[TIER1], verification=OK_VERIFICATION,
                              adversarial=OK_ADVERSARIAL, company="Robot Co.", severity="minor_injury",
                              date_of_incident="2026-07-15", date_precision="day",
                              today=date(2026, 7, 21), lang="de")
    ok &= check("foreign press: one domain is still not enough", not foreign_single.publish)
    foreign_grave = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                             adversarial=OK_ADVERSARIAL, company="Robot Co.", severity="fatality",
                             date_of_incident="2026-07-15", date_precision="day",
                             today=date(2026, 7, 21), lang="de")
    ok &= check("foreign press: the grave rule is unchanged", not foreign_grave.publish)
    foreign_no_date = evaluate(cfg=CFG, sources=[TIER1, TIER1B], verification=OK_VERIFICATION,
                               adversarial=local_flags, company="Robot Co.", severity="minor_injury",
                               date_of_incident=None, date_precision=None,
                               today=date(2026, 7, 21), lang="de")
    ok &= check("foreign press: stale waiver does not excuse a missing date", not foreign_no_date.publish)

    # A machine word that the account itself denies does not count (2026-11-13:
    # a building collapse passed because its summary said "No robot ... is mentioned").
    from tmr_gates import check_robot_subject
    collapse = {"category": "other", "robot_model": None, "company": None,
                "title": "A three-story apartment building collapsed into an adjacent construction site, killing eight people.",
                "summary": "The cause was under investigation. No robot or autonomous machine is mentioned in any source."}
    ok &= check("subject: a denied robot is not a robot", check_robot_subject(collapse) is not None)
    not_a = dict(collapse, summary="Officials said it was not a robot but a manually driven excavator.")
    ok &= check("subject: 'not a robot' is not a robot", check_robot_subject(not_a) is not None)
    hurt = dict(collapse, title="No one was hurt when a Waymo robotaxi struck a parked car.", summary="")
    ok &= check("subject: 'No one was hurt when a Waymo' still names a machine", check_robot_subject(hurt) is None)
    both = dict(collapse, summary="No robot arm was involved; an AGV struck the worker.")
    ok &= check("subject: a later undenied machine still counts", check_robot_subject(both) is None)
    plain = dict(collapse, summary="A delivery robot was not damaged after it struck a curb.")
    ok &= check("subject: negation after the machine word does not deny it", check_robot_subject(plain) is None)

    tanker = dict(collapse, category="autonomous_vehicle",
                  title="A tanker that lost steering struck a docked American Cruise Lines river cruise ship.",
                  summary="The cruise ship rolled onto its side.")
    ok &= check("subject: a cruise line is not Cruise", check_robot_subject(tanker) is not None)
    cruise = dict(collapse, title="A Cruise vehicle blocked an ambulance in San Francisco.", summary="")
    ok &= check("subject: Cruise the operator still counts", check_robot_subject(cruise) is None)

    print(f"\n{'ALL GATES PASS' if ok else 'GATE TESTS FAILED'}\n")
    return 0 if ok else 1


def test_gates() -> None:
    assert main() == 0


if __name__ == "__main__":
    raise SystemExit(main())


def test_courts_and_nz_government_are_tier1():
    from tmr_gates import tier_of
    for d in ("judiciaryni.uk", "www.judiciary.uk", "supremecourt.uk", "bailii.org", "scscourt.org",
              "portal.scscourt.org", "worksafe.govt.nz", "www.city.yahiko.lg.jp", "news.web.nhk"):
        assert tier_of(d) == 1, d
    # A lookalike is not a court, and an unknown domain stays tier 2.
    assert tier_of("notjudiciary.uk") == 2
    assert tier_of("govt.nz.example.com") == 2
