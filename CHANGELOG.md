# Changelog

## 0.2.9 (2026-12-17)

- `official_report(sources)`: an accident investigation report of a Chinese local government (a gov.cn page whose title is the report itself, ending with 调查报告 after an event and without the words of a cover letter, explainer or follow-up audit, whose first 3,000 characters name the investigation commission 调查组, with at least 1,500 characters of text) is a primary document under the policy of court records (editorial decision of 2026-12-17). `primary_document(sources)` is `court_document` or `official_report` and replaces `court_document` in `required_domains`, `min_score` and `evaluate`: such a report carries a case alone, waives the three-source rule for grave allegations, gets the court thresholds and the three court flags waived. `court_document` itself still recognises only CourtListener dockets. `evaluate` records `checks["official_report"]`, and `checks["court_document"]` now means a court record only. Chinese press mostly reprints one account and seldom covers a workplace death when it happens, while the report names the company, the date, the cause and who was punished.
- The fallback `__version__` for a checkout without installed metadata is now the package version.

## 0.2.8 (2026-12-16)

- `independent_domains`: a reprint that names its origin in a byline also counts as that outlet (`tmr_gates.gates.origin_outlets`, `tmr_gates.gates.ORIGIN_OUTLETS`), so a portal reprint of The Paper and Sixth Tone, The Paper's English edition, are one source. A byline only ever joins: the page still belongs to its own domain, no set counts more sources than in 0.2.7, and the counted domain of each group is one that 0.2.7 counted too, so the language policy that reads counted domains cannot become softer. Read from the first 3,000 characters of the text, the part the pipeline stores, so publishing and the recheck of a published case agree.
- Bylines read: "来源：X" and its variants ("来源 | X", "（来源：X）", "稿件来源：《X》", "转载自 X", "本文来自 X") at the start of a line or after whitespace, an opening bracket or "|"; Chinese wire datelines ("新华社北京12月16日电", "中新网…电"); "央视网消息" after a line start or whitespace; "据 X 报道" at the start of a line; Yonhap's "(서울=연합뉴스) 홍길동 기자 ="; English wire datelines at the start of a line with the city in capitals ("BEIJING (Reuters) -", "SACRAMENTO, Calif. (AP) -").
- Skipped, so these behave as in 0.2.7: a match with one of the characters or words 图, 圖, 照片, 视频, 視頻, 截图, 画面, 資料, 摄, 攝 within 30 characters before it ("资料图", "图为…", but also everyday words that contain them, such as 地图 or 试图) or a credit word right after the name ("来源：新华社 摄", "来源：财新网视频", "财新数据通"); a match within 30 characters after a list heading ("相关阅读", "推荐阅读", "上一篇"); a name followed directly by "号", "网" or "·" ("澎湃号" accounts); a 来源 form or a Chinese dateline directly after a comma with no space (Yonhap's dateline is read anywhere); Korean photo and graphic credits ("(사진=연합뉴스)"); the labels VIDEO(S), FILE(S), PHOTO(S), WATCH, READ MORE, EXCLUSIVE, UPDATE(D), LIVE, BREAKING, OPINION, ANALYSIS, RELATED, EDITORIAL and COMMENTARY before an English wire tag; Kyodo's "【…共同】", which Japanese pages also use in sidebars for other stories; a page naming two different origins. These filters are narrow: a credit or a sidebar item with the picture word or the list heading further away can still be read as a byline. That only ever joins sources, never adds one.
- On the 415 stored excerpts of the register eight carry a byline, four of them reprints of another outlet; the verdicts of all published cases are unchanged.

## 0.2.7 (2026-12-15)

- `independent_domains`: editions of one newsroom count as one source whatever the text (`tiers.outlet_of`, `tiers.same_outlet`). Subdomains of one registrable domain collapse, siblings included (cn.nikkei.com and asia.nikkei.com, english.news.cn and news.cn), and so do the sister editions in `tiers.SISTER_EDITIONS`: Caixin and Caixin Global, Huanqiu and Global Times, Xinhua, People's Daily, China News Service and ECNS, The Paper and Sixth Tone, CCTV and CGTN, China Daily, Yicai, Sina, Phoenix (ifeng), FT and FT Chinese, VOA, Nikkei, CNA and Focus Taiwan, Liberty Times and Taipei Times, Yonhap, JoongAng and Korea JoongAng Daily, Hankyung and KED Global, TheElec, Zaobao, China.org.cn, Jiqizhixin and Synced, 36Kr and KrASIA, Sankei and Japan Forward, DigiTimes, BigGo, Notebookcheck, Tech Times, NHK, Kyodo, BBC, The Guardian, Daily Mail. A translation is not caught by text similarity, yet it is one newsroom reporting once. Government and court domains keep the full host without a language or mobile prefix (english.beijing.gov.cn is beijing.gov.cn), and shared hosts (go.com, substack.com, blogspot.com and similar) keep the full host. Under a two-letter country code the registrable domain has three labels when the second label is generic (co, com, gov, police and similar). Language and mobile prefixes (en., english., m.) are ignored for every domain. Of a group of collapsed sources the one with the best tier is kept, so the order of sources does not decide whether a grave case has its tier 1 source (en.yna.co.kr and yna.co.kr). Tier 3 gains the Asian counterparts of the syndication portals already there: news.yahoo.co.jp, news.livedoor.com, news.infoseek.co.jp, excite.co.jp, note.com, BigGo, Sohu, and the self-publishing platforms baijiahao.baidu.com, mp.weixin.qq.com, toutiao.com, dy.163.com, feng.ifeng.com and chejiahao.autohome.com.cn, and the Asian social networks, video sites and portal reprints (Weibo, Zhihu, Bilibili, Douyin, Xiaohongshu, Kuaishou, Naver news and blogs, Daum, goo, nordot). No case of the register that passes the gates rests on them; the one case whose only source was BigGo already had fewer than two. Sources are grouped transitively: a source joins every group it shares an outlet or a text with, and text similarity is taken in both directions (SequenceMatcher is not symmetric on long texts), so the count no longer depends on the order of sources (a portal reprint of Caixin plus both Caixin editions is one source, not two). The README always said subdomains count once; until now only identical domains did.

## 0.2.6 (2026-12-12)

- `tier_of`: court websites outside government suffixes are tier 1 with their subdomains (`COURT_SITES`: judiciaryni.uk, judiciary.uk, supremecourt.uk, bailii.org, scscourt.org), as are `.govt.nz` (WorkSafe NZ), `.lg.jp` (Japanese local governments) and NHK's news.web.nhk. The module always promised regulators and courts tier 1; these domains counted as unknown regional press. `court_document` is unchanged: it still recognises only CourtListener dockets.

## 0.2.5 (2026-11-15)

- `check_robot_subject`: "Cruise" counts as the robotaxi company only when capitalised and not followed by Lines, ship, liner, terminal or port. A tanker that struck an American Cruise Lines ship had passed as an autonomous vehicle case. Of the published cases with a recorded verification, only that case changes verdict.

## 0.2.4 (2026-11-15)

- `check_robot_subject`: a machine word the account itself denies no longer counts as a machine. A negation (no, not, never, without, neither, nor, none) with at most three words before the machine word cancels that mention, so "No robot or autonomous machine is mentioned" fails the gate while "No one was hurt when a Waymo ..." still passes. Found when a building collapse with no machine in it was published. On the 282 cases published on that date the verdict of this gate does not change.

## 0.2.3 (2026-11-13)

- A docstring still quoted a court caption with a plaintiff's surname after 0.2.2; it now describes the case without a name. No rule or threshold changed.

## 0.2.2 (2026-11-12)

- Comments and tests use invented names. Earlier versions quoted names of private individuals from real cases as examples of what the stripper must remove; no rule or threshold changed.

## 0.2.1 (2026-10-25)

- Tier 1 gains Switzerland (NZZ, Tages-Anzeiger, SRF, RTS, swissinfo, Le Temps), Austria (ORF, Der Standard, Die Presse, APA), Kyunghyang Shinmun and RTHK.

## 0.2.0 (2026-10-25)

- `evaluate()` takes `lang`, the collector's language code of the lead source. For press in a language other than English the risk ceiling is `foreign_max_risk_score` (0.5) and the flags `named_private_individual` and `stale_as_new` are waived and recorded (`FOREIGN_NON_BLOCKING`, `foreign_press()`). Every other rule is unchanged; a court record keeps the court policy whatever the language.
- Without `lang` the behaviour is exactly that of 0.1.x.
- 11 new checks in the tests (77 in all).

## 0.1.1 (2026-10-24)

- All inline comments translated into English; no change in behaviour, the tests are unchanged.
- Publishing workflow for PyPI (trusted publishing on a version tag).

## 0.1.0 (2026-10-23)

First release, extracted unchanged from the pipeline of The Machine Record.

- `evaluate()`, `precheck_sources()`, `precheck_verification()`: the publication gates.
- Source tiers for US, UK, EU, Japan, Korea, China and government domains.
- Court-record policy: a lone court document with full text can carry a case.
- `strip_private_names()`: removes names of private individuals from public text.
- Tests ported from the pipeline (66 checks).
