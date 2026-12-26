# Source research C – licence families and PPE facts (study 0599)

Read on 10 Dec 2026. **Not legal advice** – only what the texts say, with short quotes (≤ 40 words) and URLs.

## How the pages were read (read this first)

- This session's network allows only a list of hosts. The owner approved two additions during this work (27 hosts,
  environment "CAD-render-animation"): wiki.creativecommons.org, opensource.org, extensions.blender.org, www.3m.co.uk,
  www.centexbel.be, www.iso.org, www.hse.gov.uk, builduk.org, assets.publishing.service.gov.uk, www.osha.gov,
  cleanpower.org, publishing.energyinst.org, www.energyinst.org, www.globalwindsafety.org, www.petzl.com,
  us.msasafety.com, www.3m.com, oshwiki.osha.europa.eu, kuebler.eu, www.havep.com, www.bp-online.com, www.gov.uk,
  tethys-engineering.pnnl.gov, www.viking-life.com, irata.org, www.ecfr.gov, aimsindustrial.com.au.
- **"READ (WebFetch)"** = fetched with WebFetch. **"READ (download)"** = WebFetch could not see hosts added during the
  session (it kept answering "host not found"), so the page was downloaded from its own address with curl through the
  session's proxy, turned into text and read by me; the quotes are copied from that text. Same source, other tool.
- Sites that **refuse automated readers** whatever the network setting (HTTP 403 from the site itself):
  www.blender.org, www.3m.co.uk, www.3m.com, www.iso.org, www.osha.gov, publishing.energyinst.org. www.ecfr.gov and
  kuebler.eu redirect to hosts that are not allowed. All are marked NOT READ below.
- www.gnu.org answered 429 / 503 / connection reset on about half the tries; each GNU page below was read once in full
  or to the stated extent.
- Nothing below is from memory. Search snippets are labelled "snippet only – not read".

---

# Part 1 – what the licence families say

## 1. CC0 1.0

Pages:
- https://creativecommons.org/publicdomain/zero/1.0/deed.en – READ 10 Dec 2026 (WebFetch)
- https://creativecommons.org/publicdomain/zero/1.0/legalcode.en – READ 10 Dec 2026 (WebFetch + download, full text)
- https://wiki.creativecommons.org/CC0_FAQ (the address /wiki/CC0_FAQ redirects here; page last edited 28 Sep 2016) –
  READ 10 Dec 2026 (download, full text)
- https://creativecommons.org/faq/ – READ 10 Dec 2026 (WebFetch first 100,000 characters + download, full text)

Quotes:
- Deed: "You can copy, modify, distribute and perform the work, even for commercial purposes, all without asking
  permission." (deed.en)
- Deed, Other Information: "In no way are the patent or trademark rights of any person affected by CC0, nor are the
  rights that other persons may have in the work or in how the work is used, such as publicity or privacy rights."
- Deed: "When using or citing the work, you should not imply endorsement by the author or the affirmer."
- Legal code §2 (Waiver): the waiver is "for any purpose whatsoever, including without limitation commercial,
  advertising or promotional purposes".
- Legal code §1 lists among the rights waived: "publicity and privacy rights pertaining to a person's image or likeness
  depicted in a Work" – these are the **Affirmer's own** rights (§2: "all of Affirmer's Copyright and Related Rights").
- Legal code §4(a): "No trademark or patent rights held by Affirmer are waived, abandoned, surrendered, licensed or
  otherwise affected by this document."
- Legal code §4(b): "Affirmer offers the Work as-is and makes no representations or warranties of any kind concerning
  the Work, express, implied, statutory or otherwise, including without limitation warranties of title,
  merchantability, fitness for a particular purpose, non infringement …"
- Legal code §4(c): "Affirmer disclaims responsibility for clearing rights of other persons that may apply to the Work
  or any use thereof … Further, Affirmer disclaims responsibility for obtaining any necessary consents, permissions or
  other rights required for any use of the Work."
- CC0 FAQ, "Can I control how my work is being used…": "anybody will be able to use your work for any purpose, even in
  ways you may find distasteful or objectionable. They can also make money off of your work, and they may give you
  credit or they may not."
- CC0 FAQ, "Does CC0 require others … to give me attribution?": "No … Unlike our licenses, there are no conditions
  contained in CC0. Just like anything in the public domain, it will be possible for others to use or adapt it however
  they wish without attribution."
- CC0 FAQ, "Does CC0 really eliminate all copyright…": "just like our licenses, CC0 does not affect other persons'
  rights in the work or in how it is used, such as publicity or privacy rights."
- CC0 FAQ, "What kinds of rights am I surrendering…": "You are also surrendering your own publicity and privacy rights.
  If your image is captured in the work, for example, you cannot later complain that someone is using it in violation
  of those rights."
- CC0 FAQ, "What rights do I need to use a CC0'd work?": "You may also need to get permission from other people who
  have rights in the work, such as privacy or publicity rights of persons whose likeness or image appear in a
  photograph or in another work."
- CC0 FAQ, "How can I be sure that I have all the rights…": "there is no assurance whatsoever that the affirmer … has
  all the necessary rights to grant permission to use the CC0'd work."
- CC0 FAQ, trademarks: "If others want to associate your trademark with a work you distribute under CC0, they need to
  ask your permission first as required by trademark law."
- CC0 FAQ, software: "Unlike CC licenses, which should not be used for software, CC0 is compatible with many software
  licenses, including the GPL. However, CC0 has not been approved by the Open Source Initiative and does not license or
  otherwise affect any patent rights".
- CC main FAQ, abbreviation key of the adapter's licence chart: "PD = Dedicated to or marked as being in the public
  domain via one of our public domain tools … adaptations of materials in the public domain may be built upon and
  licensed by the creator under any license terms desired." (https://creativecommons.org/faq/)
- CC main FAQ (photo of a public-domain work): "your copyright in the adaptation only extends to the material you
  contributed, not to the underlying work."
- CC main FAQ: "Please note that CC0 is not a license; it is a public domain dedication. When CC0 is applied to a work,
  copyright no longer applies to the work in most jurisdictions around the world."

What it means for (a) (b) (c) (d):
- (a) Public GPL repository / shipped with a GPL app: the texts say yes. CC: "compatible with many software licenses,
  including the GPL"; FSF (item 3): "Both public domain works and the lax license provided by CC0 are compatible with
  the GNU GPL." Blender's Extensions platform even requires CC0 for assets inside add-ons (item 4).
- (b) Reworked and sold under the company's own licence: the texts say yes – "They can also make money off of your
  work"; an adaptation "may be … licensed by the creator under any license terms desired". Two limits the texts state:
  the company's own rights cover only what it added (the CC0 original stays free for everyone), and the affirmer
  guarantees nothing (no warranty that the uploader really owned the work – §4(b), §4(c)).
- (c) Renders / videos / exported pages: no condition at all (CC0 has "no conditions").
- (d) Asks nothing in law. The deed says one "should not imply endorsement". **Not covered:** trademarks and patents
  (§4(a)); rights of *other* people – publicity / privacy of persons shown, other people's copyright (§4(c), deed, FAQ).
  The affirmer's *own* publicity and privacy rights ARE waived. So a CC0 model of a recognisable real person or with a
  brand logo on it is not cleared by CC0.

## 2. CC BY 4.0 (and BY-SA 4.0, BY-NC 4.0 in one line each)

Pages:
- https://creativecommons.org/licenses/by/4.0/deed.en – READ 10 Dec 2026 (WebFetch)
- https://creativecommons.org/licenses/by/4.0/legalcode.en – READ 10 Dec 2026 (WebFetch + download, full text)
- https://creativecommons.org/faq/ – READ 10 Dec 2026 (download, full text; the "Adapter's license chart" itself is a
  coloured picture whose boxes I could NOT read – only its text and key)
- https://creativecommons.org/licenses/by-sa/4.0/deed.en – READ 10 Dec 2026 (WebFetch)
- https://creativecommons.org/licenses/by-nc/4.0/deed.en – READ 10 Dec 2026 (WebFetch)

Quotes:
- Deed: "Adapt — remix, transform, and build upon the material for any purpose, even commercially."
- Deed: "Attribution — You must give appropriate credit, provide a link to the license, and indicate if changes were
  made. You may do so in any reasonable manner, but not in any way that suggests the licensor endorses you or your use."
- Deed: "No additional restrictions — You may not apply legal terms or technological measures that legally restrict
  others from doing anything the license permits."
- Deed, Notices: "The license may not give you all of the permissions necessary for your intended use. For example,
  other rights such as publicity, privacy, or moral rights may limit how you use the material."
- Legal code §3(a)(1): "If You Share the Licensed Material (including in modified form), You must: retain the following
  if it is supplied by the Licensor …: identification of the creator(s) … a copyright notice; a notice that refers to
  this Public License; a notice that refers to the disclaimer of warranties; a URI or hyperlink to the Licensed
  Material to the extent reasonably practicable" (shortened with "…").
- §3(a)(1)(B)–(C): "indicate if You modified the Licensed Material and retain an indication of any previous
  modifications; and indicate the Licensed Material is licensed under this Public License, and include the text of, or
  the URI or hyperlink to, this Public License."
- §3(a)(2): "You may satisfy the conditions in Section 3(a)(1) in any reasonable manner based on the medium, means, and
  context in which You Share the Licensed Material. For example, it may be reasonable to satisfy the conditions by
  providing a URI or hyperlink to a resource that includes the required information."
- §3(a)(3): "If requested by the Licensor, You must remove any of the information required by Section 3(a)(1)(A) to the
  extent reasonably practicable."
- §3(a)(4): "If You Share Adapted Material You produce, the Adapter's License You apply must not prevent recipients of
  the Adapted Material from complying with this Public License."
- §2(a)(5)(B) "No downstream restrictions": "You may not offer or impose any additional or different terms or
  conditions on, or apply any Effective Technological Measures to, the Licensed Material if doing so restricts exercise
  of the Licensed Rights by any recipient of the Licensed Material."
- §2(a)(6) no endorsement: nothing in the licence is "permission to assert or imply that You are, or that Your use of
  the Licensed Material is, connected with, or sponsored, endorsed, or granted official status by, the Licensor".
- §2(b)(1): "Moral rights, such as the right of integrity, are not licensed under this Public License, nor are
  publicity, privacy, and/or other similar personality rights; however, to the extent possible, the Licensor waives
  and/or agrees not to assert any such rights held by the Licensor".
- §2(b)(2): "Patent and trademark rights are not licensed under this Public License."
- §1 "Share means to provide material to the public by any means or process that requires permission under the Licensed
  Rights, such as reproduction, public display, public performance, distribution, dissemination, communication, or
  importation".
- §1 "Adapted Material means material subject to Copyright and Similar Rights that is derived from or based upon the
  Licensed Material and in which the Licensed Material is translated, altered, arranged, transformed, or otherwise
  modified in a manner requiring permission".
- §6(a): "if You fail to comply with this Public License, then Your rights under this Public License terminate
  automatically." (§6(b): reinstated when cured within 30 days of discovery.)
- FAQ, "If I derive or adapt material…": "the original CC license always applies to the material you are adapting even
  once adapted. … Recipients of the adaptation must comply with both the CC license on the original and your adapter's
  license."
- FAQ, same answer: "When remixing BY or BY-NC material, it is generally recommended that your adapter's license include
  at least the same license elements as the license applied to the original material."
- FAQ, "How do I properly attribute…": "You must also indicate if you have modified the work … It is not necessary to
  note trivial alterations, such as correcting a typo or changing a font size."
- FAQ, same: "you may satisfy the attribution requirement by providing a link to a place where the attribution
  information may be found."
- FAQ, "Do I always have to attribute…": "You must attribute the creator when you provide material to the public by
  any means that is restricted by copyright or similar rights. … if you are only distributing the material or
  adaptations of it within your company or organization, you do not have to comply with the attribution requirement."
- FAQ, "Can I insist on the exact placement of the attribution credit?": "No. … providing attribution to the creator
  when using licensed material in a blog post may be different than doing so in a video remix."
- FAQ, "When is my use considered an adaptation?": "Whether a modification of licensed material is considered an
  adaptation for the purpose of CC licenses depends primarily on the applicable copyright law."
- FAQ, "Does a Creative Commons license give me all the rights I need…": CC licences "do not license trademark or
  patent rights, or the publicity, personality, and privacy rights of third parties."
- FAQ, third parties: "those rights are not affected by your application of a CC license, and a reuser must seek
  permission for relevant uses."
- FAQ on software: "our licenses are currently not compatible with the major software licenses, so it would be
  difficult to integrate CC-licensed work with other free software." Then: "Version 4.0 of CC's
  Attribution-ShareAlike (BY-SA) license is one-way compatible with the GNU General Public License version 3.0".
- BY-SA 4.0 deed: "ShareAlike — … you must distribute your contributions under the same license as the original."
- BY-NC 4.0 deed: "NonCommercial — You may not use the material for commercial purposes."
- FAQ on NC: NC licences "prohibit uses that are 'primarily intended for or directed toward commercial advantage or
  monetary compensation.'" and "CC's definition does not turn on the type of user … if you are a for-profit entity,
  your use of an NC-licensed work does not necessarily mean you have violated the term." Also: "CC cannot advise you on
  what is and is not commercial use."

What it means for (a) (b) (c) (d):
- (a) Public GPL repository / shipped with the app: **sources differ in wording.** FSF's list says CC BY 4.0 "is
  compatible with all versions of the GNU GPL; however, like all CC licenses, it should not be used on software"
  (item 3). CC's own FAQ says its licences are "currently not compatible with the major software licenses" and names
  only BY-SA 4.0 → GPLv3. Both agree it is a licence for art, not code. As a separate art / data file that keeps its
  own BY notice and credit, nothing in the texts read forbids it; the file stays under CC BY (it does not become GPL).
  (If the app were ever listed on extensions.blender.org: that platform accepts only CC0 for bundled assets – item 4.)
- (b) Reworked and sold under the company's own licence: selling is allowed ("for any purpose, even commercially").
  But the company's licence can cover only **its own contribution**; "the original CC license always applies to the
  material you are adapting even once adapted", the pack licence "must not prevent recipients … from complying", and no
  term or DRM may restrict what CC BY grants for the original material. So a CC-BY-derived item can be sold, but it can
  never be made fully "ours": the credit, the change note and the licence link travel in the pack, and buyers keep
  their CC BY rights in the original part. CC "generally recommend[s]" an adapter's licence with at least the same
  elements; whether a stricter one is "not recommended" or "may not" per the chart I could not read (picture).
- (c) Renders / videos / exported pages: **the texts do not mention renders.** The trigger is "Share the Licensed
  Material (including in modified form)" to the public; whether a picture of a 3D model is that "depends primarily on
  the applicable copyright law". If it is, the credit may be given "in any reasonable manner based on the medium" (a
  link to a credits page is named as an example); inside one company no credit is needed. So a CC BY item that shows in
  users' pictures passes a possible credit duty on to every user – the texts leave it open rather than excluding it.
  An exported 3D page that *contains* the model file clearly shares the material itself: credit, licence link and
  change note are then required.
- (d) Asks: name the creator(s) as requested, keep copyright notice, licence notice, warranty-disclaimer notice and a
  link to the source where practicable; say that you changed it and keep earlier change notes; name the licence with
  link; remove the credit if the licensor asks; no hint of endorsement; no extra legal terms or technical locks.
  Ends automatically on a breach (back if cured within 30 days). **Not covered:** moral rights, publicity / privacy /
  personality rights (the licensor waives only its own, only as far as needed), patents, trademarks, and all rights of
  third parties – "a reuser must seek permission".
- **CC BY-SA 4.0** (one line): adaptations must go out "under the same license as the original" → cannot be sold under a
  non-open pack licence; FSF: one-way compatible with GPLv3 only.
- **CC BY-NC 4.0** (one line): "You may not use the material for commercial purposes" (= "primarily intended for or
  directed toward commercial advantage or monetary compensation", judged by the use, not by who uses it) → not for a
  sold pack; FSF calls it non-free (item 3).

## 3. GNU – licence list and GPL FAQ

Pages:
- https://www.gnu.org/licenses/license-list.html – READ 10 Dec 2026 (WebFetch; characters 0–100,000 of 107,312 – the
  entries quoted below are all in that part; the last 7,312 characters were NOT read: two retries got "connection
  reset")
- https://www.gnu.org/licenses/gpl-faq.en.html – READ 10 Dec 2026 (download, full text; WebFetch got 429 / 503)
- https://www.gnu.org/licenses/gpl-3.0.en.html – READ 10 Dec 2026 (download, full text)

Quotes (licence list):
- CC0: "A work released under CC0 is dedicated to the public domain to the fullest extent permitted by law. If that is
  not possible for any reason, CC0 also provides a lax, permissive license as a fallback. Both public domain works and
  the lax license provided by CC0 are compatible with the GNU GPL."
- CC0: "If you want to release your non-software work to the public domain, we recommend you use CC0. For works of
  software it is not recommended, as CC0 has a term expressly stating it does not grant you any patent licenses."
- CC BY 4.0: "This is a non-copyleft free license that is good for art and entertainment works, and educational works.
  It is compatible with all versions of the GNU GPL; however, like all CC licenses, it should not be used on software."
- CC BY-SA 4.0: "CC BY-SA 4.0 is one-way compatible with the GNU GPL version 3: this means you may license your
  modified versions of CC BY-SA 4.0 materials under GNU GPL version 3, but you may not relicense GPL 3 licensed works
  under CC BY-SA 4.0."
- CC BY-NC: "This license does not qualify as free, because there are restrictions on charging money for copies."
- Expat: "This is a lax, permissive non-copyleft free software license, compatible with the GNU GPL." and "Some people
  call this license 'the MIT License,' but that term is misleading, since MIT has used many licenses for software."

Quotes (GPL FAQ):
- #GPLOutput: "In general this is legally impossible; copyright law does not give you any say in the use of the output
  people make from their data using your program. If the user uses your program to enter or convert her own data, the
  copyright on the output belongs to her, not you."
- #GPLOutput: "So the only way you have a say in the use of the output is if substantial parts of the output are copied
  (more or less) from text in your program."
- #WhatCaseIsOutputGPL: "The output of a program is not, in general, covered by the copyright on the code of the
  program. So the license of the code of the program does not apply to the output, whether you pipe it into a file,
  make a screenshot, screencast, or video."
- #WhatCaseIsOutputGPL: "The exception would be when the program displays a full screen of text and/or art that comes
  from the program. Then the copyright on that text and/or art covers the output."
- #WhatCaseIsOutputGPL: "If the art/music is under the GPL, then the GPL applies when you copy it no matter how you
  copy it. However, fair use may still apply."
- #WhatCaseIsOutputGPL: "some programs, particularly video games, can have artwork/audio that is licensed separately
  from the underlying GPLed game. In such cases, the license on the artwork/audio would dictate the terms under which
  video/streaming may occur."
- #CanIUseGPLToolsForNF: "Some programs copy parts of themselves into the output for technical reasons … In such cases,
  the copied text in the output is covered by the same license that covers it in the source code."
- #MereAggregation: "An 'aggregate' consists of a number of separate programs, distributed together on the same CD-ROM
  or other media. The GPL permits you to create and distribute an aggregate, even when the licenses of the other
  software are nonfree or GPL-incompatible."
- #MereAggregation: "The only condition is that you cannot release the aggregate under a license that prohibits users
  from exercising rights that each program's individual license would grant them."
- #MereAggregation: "Where's the line between two separate programs, and one program with two parts? This is a legal
  question, which ultimately judges will decide."
- #IfInterpreterIsGPL: "The interpreted program, to the interpreter, is just data; a free software license like the
  GPL, based on copyright law, cannot limit what data you use the interpreter on."
- #GPLOtherThanSoftware: "You can apply the GPL to any kind of work, as long as it is clear what constitutes the
  'source code' for the work."

Quotes (GPLv3 text):
- §2: "The output from running a covered work is covered by this License only if the output, given its content,
  constitutes a covered work."
- §5, last paragraph: "A compilation of a covered work with other separate and independent works, which are not by
  their nature extensions of the covered work, and which are not combined with it such as to form a larger program … is
  called an 'aggregate'".
- §5: "Inclusion of a covered work in an aggregate does not cause this License to apply to the other parts of the
  aggregate."
- §10: "You may not impose any further restrictions on the exercise of the rights granted or affirmed under this
  License."

What it means for (a) (b) (c) (d):
- (a) FSF lists CC0, CC BY 4.0 and Expat/MIT as GPL-compatible; CC BY-SA 4.0 only one way (into GPLv3); CC BY-NC as
  non-free. FSF recommends CC0 for non-software works given to the public domain and says CC licences "should not be
  used on software".
- (b) Not a GNU topic, except: a separately licensed data pack next to a GPL program is the "aggregate" case – allowed
  when the works are "separate and independent" and "not by their nature extensions of the covered work". The FAQ's
  own examples are *programs*; where a data pack that the app loads stands is, in the FAQ's words, "a legal question,
  which ultimately judges will decide". The interpreter answer ("just data") points the same way but is about scripts.
- (c) **Output:** the GPL does not reach a user's renders in general ("screenshot, screencast, or video"). **But two
  exceptions are stated and matter here:** (1) art "that comes from the program" keeps its own copyright in the output
  – "If the art/music is under the GPL, then the GPL applies when you copy it no matter how you copy it"; separately
  licensed artwork "would dictate the terms". So for the app's **own built-in props / people / looks** (GPL today,
  because they are in the GPL repository) and for the **pack's items**, it is the licence of that art, not the GPL
  rule on output, that decides what users may do with pictures showing them. (2) Parts of the program copied into the
  output (the exported web page's viewer code) stay under the program's licence. Neither exception says the user's
  own model or the whole picture becomes GPL. → A point for the lead: say in the app's and the pack's licence texts
  that pictures, videos and exported pages may be used freely.
- (d) GPL asks nothing of output as such; "no further restrictions" (§10) applies to the covered work itself.

## 4. Blender

Pages:
- https://www.blender.org/about/license/ – **NOT READ** – the site answers HTTP 403 ("Just a moment…", a bot check) to
  WebFetch (2 tries, with and without the final slash) and to a plain download (2 tries); /support/faq/ and /?p=658
  the same. No snippet text obtained either. Someone must open it in a browser.
- https://docs.blender.org/manual/en/latest/getting_started/about/license.html (Blender 5.3 Manual, "About Free
  Software and the GPL") – READ 10 Dec 2026 (download; WebFetch got 403)
- https://docs.blender.org/manual/en/latest/advanced/extensions/licenses.html (Blender 5.3 Manual, "Extension
  Licenses") – READ 10 Dec 2026 (download; WebFetch got 403)
- https://extensions.blender.org/terms-of-service/ ("Last updated: 10 August 2026") – READ 10 Dec 2026 (download)
- https://extensions.blender.org/policies/ – NOT READ – HTTP 404 (no such page)

Quotes:
- Manual: "The GPL only applies to the Blender application and not the artwork you create with it; for more info see
  the Blender License."
- Manual: "If you modify the code and distribute the modified version, you must license your modifications available
  under the GPL (or a compatible license)."
- Manual, Extension Licenses: "The Blender Extensions Platform only supports free and open source extensions compliant
  with the Blender's license: Add-ons – The required license is GNU General Public License v3.0 or later. For assets
  used in add-ons, the required license is Public Domain (CC0)."
- Manual, same page: "Asset Libraries – The required license is Public Domain (CC0)." and "Themes – The recommended
  license is GNU General Public License v3.0 or later, but any GPL-compatible license is supported."
- Terms 1.1: "Uploaded add-ons must be wholly compliant with the GNU General Public License, version 3 or later."
- Terms 1.2: "Binary files or other types of assets included in the extension (images, SVG files, fonts, etc.) must be
  licensed as Public Domain (CC0)."
- Terms 1.3: "If the extension bundles copyrighted code (or other materials) all copyright holders should be properly
  credited in blender_manifest (copyright section)."
- Terms 2.4: "Logo or other trademarked images of third-party software/companies should only be used if guidelines of
  that software/company allow it and extension authors can provide evidence of that."
- Terms 3.10: "It is not allowed to have additional requirements (such as purchasing additional content, registration
  on external service, payments or keys, etc.) blocking functionality of the extension."
- Terms 6.2: "Showcasing features from commercial versions will be considered an advertisement and is not allowed."

What it means for (a) (b) (c) (d):
- (a) What blender.org's licence page says about add-ons having to be GPL and about bundled data: **not established
  here** (page not readable). What was read: the manual says the GPL does not apply to artwork made with Blender, and
  the Extensions platform's own rules are GPL-3.0-or-later for add-ons and **CC0 only** for assets inside them.
- These platform rules are worded for extensions *uploaded to extensions.blender.org*. Fresing Render ships from its
  own GitHub releases, so by their wording they bind it only if it is ever listed there. If it were: built-in assets
  would have to be CC0 (CC BY and MIT assets would not pass 1.2), no paid content may block functions (3.10) and the
  pack may not be advertised in the UI (6.1–6.3).
- (b) Nothing read speaks about selling data packs outside the platform.
- (c) Renders: "not the artwork you create with it" – no condition from Blender's side in what was read.
- (d) Third-party logos / trademarked images only with the owner's guidelines allowing it (2.4, platform rule).

## 5. MIT licence

Pages:
- https://opensource.org/license/mit – READ 10 Dec 2026 (download, full text; WebFetch: host not found)
- FSF's entry "Expat License" – see item 3 (READ).

Quotes:
- "Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
  documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
  rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software".
- The one condition: "The above copyright notice and this permission notice shall be included in all copies or
  substantial portions of the Software."
- "THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED".
- OSI page footer: "Opensource.org is not the author of any of the licenses reproduced on this site."

What it means for (a) (b) (c) (d):
- (a) Yes per FSF ("compatible with the GNU GPL"). The text speaks of "software and associated documentation files";
  a 3D asset released under it is "the Software" for that licence.
- (b) Yes – "sublicense, and/or sell copies" is in the grant; the reworked item may sit in a pack under other terms,
  **provided** the original copyright line and the permission notice are included with every copy or "substantial
  portion" (e.g. in the pack's third-party notices).
- (c) Nothing about output. The notice duty is tied to "copies or substantial portions of the Software"; a picture is
  not addressed by the text.
- (d) Only the notice. No credit in pictures, no share-alike, no change note. The text is **silent** on trademarks,
  patents and rights of persons shown – it neither grants nor excludes them; no warranty.

---

# Part 2 – PPE facts for generic look-alike clothing

## 6. Hi-vis clothing (EN ISO 20471)

Pages:
- https://oshwiki.osha.europa.eu/en/themes/protective-clothing-reflective-clothing (EU-OSHA's OSHwiki) – READ 10 Dec
  2026 (download)
- https://www.centexbel.be/en/problem-solving/testing/high-visibility-clothing-according-en-iso-204712013a12016
  (Belgian textile test institute) – READ 10 Dec 2026 (download)
- https://www.havep.com/en/node/150 (workwear maker HAVEP, "EN ISO 20471") – READ 10 Dec 2026 (download)
- https://www.bp-online.com/en-gb/work-protection/norms/en-iso-20471 (workwear maker BP; says of itself "abridged
  summaries … does not claim to fully reflect the requirements") – READ 10 Dec 2026 (download)
- https://www.hse.gov.uk/workplacetransport/factsheets/clothing.htm (HSE UK) – READ 10 Dec 2026 (download) – **out of
  date**: it still names "BS EN 471" as "the new British Standard"
- https://www.gov.uk/government/publications/msn-1870-mf-amendment-6-personal-protective-equipment-regs-1999/msn-1870-mf-amendment-6-the-merchant-shipping-and-fishing-vessels-personal-protective-equipment-regulations-1999
  (UK Maritime & Coastguard Agency, published 11 Feb 2026) – READ 10 Dec 2026 (download)
- https://www.iso.org/standard/42816.html – NOT READ – HTTP 403 from the site (2 ways: WebFetch host not found, download
  403). Snippet only – not read: "ISO 20471:2013 … last reviewed in 2018", a revision under development.
- https://www.3m.co.uk/3M/en_GB/scotchlite-uk/resources/standards/ – NOT READ – HTTP 403. Snippet only – not read: same
  class table; "Class 1 also allows a 0.20 m² combined-performance material"; "Distance between two bands must be at
  least 50mm".
- https://kuebler.eu/en/service/protection-standards/en-iso-20471 – NOT READ – redirects to www.kuebler.eu (not
  allowed). Snippet only – not read: jackets "one horizontal torso band, in which case reflective bands running over
  the shoulders are mandatory, or two torso bands without shoulder bands".

Facts (each with its page):
- Three classes; minimum areas in m² – background (fluorescent) / retroreflective: **Class 1: 0.14 / 0.10 · Class 2:
  0.50 / 0.13 · Class 3: 0.80 / 0.20.** OSHwiki Table 1 ("Background material 0.80 0.50 0.14 – Retroreflective material
  0.20 0.13 0.10", classes 3, 2, 1); Centexbel table (same); BP ("class 1 = 0.14 m² … + 0.10 m²", "class 2 = 0.50 m²
  HM + 0.13 m² RM", "class 3 = 0.80 m² HM + 0.20 m² RM"); HAVEP (classes 3 and 2, same numbers). All four agree.
- "Combined performance material" exists as an option (Centexbel: "(Optionally) Combined performance material"); its
  area figure was only in a snippet (3M) – not verified.
- Band width: at least 50 mm. HAVEP: "The width of the reflective bands must be at least 50mm (otherwise it will not be
  included in surface calculation and seen as decorative". BP: "Reflective strips for clothing must be at least 50 mm
  wide". (OSHwiki's own sentence is garbled: "should not be at least 50 mm".)
- Tilt: at most ±20° from horizontal (OSHwiki "maximum inclination of ± 20°"; BP; HAVEP "maximum angle of 20˚").
- Distance between two bands: at least 50 mm (OSHwiki, HAVEP, BP).
- Lowest band at least 50 mm above the bottom edge. OSHwiki: "The lower edge of the lower band on the torso should be
  at a distance of at least 50 mm from the bottom edge of the jacket, vest, tabard or shirt"; legs the same "from the
  bottom edge of the leg"; BP "≥ 50 mm from the hem (sleeve, trouser leg)".
- Torso (vest, tabard): OSHwiki "one or more bands of retroreflective material encircling the torso". HAVEP: torso, legs
  and arms "have to be encircled twice (or once horizontally with vertical bands across the shoulder)".
- Sleeves: OSHwiki "If a sleeve blocks a clear view of a horizontal torso band, then the sleeve has to be encircled by
  a retroreflective band. If it is a long sleeve … two bands of retroreflective material at least 50 mm apart." BP
  agrees ("long sleeves must always have two reflective strips").
- Trousers: OSHwiki "two bands or more of retroreflective material encircling each leg".
- Class 3: OSHwiki "All class 3 garments must cover the torso and have as a minimum either sleeves with retroreflective
  bands or full length trouser legs with retroreflective bands."
- Gaps in a band (zip, seam): at most 50 mm each; HAVEP: total "won't exceed 100mm around the torso and 50mm around the
  sleeves and legs"; BP: "Gaps in the reflective material ≤ 50 mm and sum of all gaps/stripes ≤ 100 mm."
- Fluorescent cloth goes all round: OSHwiki "both the fluorescent and the retroreflective materials should encircle the
  torso as well as the legs and sleeves"; HAVEP "must encircle the torso, sleeves and legs with at least 5cm".
- Front / back balance (one source only): HAVEP "the reflective material shall have an equal 50% ratio +/- 10%".
- Colours: OSHwiki "the material should be of a fluorescent colour: yellow, orange-red or red". BP: "bright orange,
  yellow or red". HSE (old page): "the best colours … are likely to be day-glo, or fluorescent yellow".
- Edition in force in UK lists: "BS EN ISO 20471:2013+A1:2016" (MCA MSN 1870 Amendment 6, 11 Feb 2026).
- Label: a pictogram of a vest with the class number beside it (OSHwiki Figure 6; HAVEP "only one value (x)").
- Sceptical notes: the standard's own text was not read (paid); every number above is from secondary pages that agree
  with each other. The jacket "one torso band + shoulder bands" route is from HAVEP and a Kübler snippet only.

## 7. Hard-hat colour codes – "there is no universal rule"

Pages:
- https://builduk.org/SafetyHelmetColours (Build UK "Safety Helmet Colours Standard", a one-page PDF, "Published in
  2016 and reviewed in 2023") – READ 10 Dec 2026 (download)
- https://assets.publishing.service.gov.uk/media/5a8185dbe5274a2e8ab5471f/B31_Safety_Helmet_Colours_Sept_16_V2.pdf
  (Highways England, "Raising the bar 31 – Safety helmet colours", Sept 2016, Crown copyright) – READ 10 Dec 2026
  (download)
- https://aimsindustrial.com.au/blogs/product-guides/hard-hat-guide-australia (an Australian safety supplier's guide –
  a shop page, not an authority) – READ 10 Dec 2026 (download)
- https://www.petzl.com/INT/en/Professional/Helmets/VERTEX (a maker's product page) – READ 10 Dec 2026 (download)
- https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926.100 and …/1910/1910.135 – NOT READ – HTTP 403
  from the site. Snippet only – not read (from shop / blog pages, not OSHA): "OSHA does not have a specific standard
  requiring hard hats to be color-coded".
- https://www.ecfr.gov/current/title-30/chapter-I/subchapter-O/part-75/subpart-R/section-75.1720-1 – NOT READ – the
  site redirects to a host that is not allowed. Snippet only – not read: US mining rule 30 CFR 75.1720-1, "Hard hats or
  hard caps distinctively different in color from those worn by experienced miners shall be worn by each newly
  employed, inexperienced miner for at least one year".
- Network Rail's own PPE standard – NOT READ (not searched for as a page); it is described by the two UK documents.
- No offshore-wind operator's helmet-colour rule was found in public.

Facts:
- **Build UK (UK construction):** Black = "Supervisor"; Orange = "Slinger Signaller"; White = "Site Manager, Competent
  Operative, Vehicle Marshal*" ("*Distinguished by the wearing of a different coloured high visibility vest"); Blue =
  "All those on site not undertaking one of the other roles". Stickers mark First Aider and Fire Marshal. "All helmets
  must meet BS EN 397, BS EN 12492 or BS EN 14052". (builduk.org)
- **Network Rail, as told by Build UK:** "Network Rail's PPE standard only permits white and blue helmets when working
  on its infrastructure"; as told by Highways England: "white for general use or blue for inexperienced people /
  visitors".
- **Highways England (UK roads, from 1 Jan 2017):** Black "Site Supervisors"; Orange "Slinger / Signaller"; Blue
  "Inexperienced Person / Visitor"; White "General Use (Including sites where colour coding impractical), Manager,
  Client, Competent Operative". Note Blue differs from Build UK's wording although the guide "aligns to BuildUK and
  Network Rail requirements".
- Highways England on the state before: "At present contractors specify different requirements on helmets as there is
  no industry agreed standard." and "This inconsistent approach is confusing and potentially dangerous."
- **Australia (supplier's summary of site custom):** "White = manager/supervisor/engineer · Blue =
  electrician/technical · Yellow = general labourer · Green = first aid officer · Red = fire/emergency · Orange = road
  crew/traffic · Brown = welder/heat trades · Pink = visitor/new starter (varies by site)". And: "Australia does not
  have a single national colour code standard for hard hats. … the same colour can mean different things on different
  sites."
- A maker sells one helmet "in seven colors: white, yellow, red, black, orange, blue and green" plus "two
  high-visibility versions: yellow and orange" (Petzl) – colour is the buyer's choice.
- **Verdict:** the claim "there is no universal rule" is supported by what was read: two UK schemes and a rail
  exception inside one country, an Australian custom that gives the same colours other meanings (blue = everyone else /
  visitor in the UK, electrician in Australia; supervisors black in the UK, white in Australia), and explicit
  statements of "no industry agreed standard" (UK 2016, before Build UK's) and "no single national colour code"
  (Australia). A US source could not be read (OSHA 403) – the US part rests on snippets only.

## 8. Offshore PPE – transfer vessel to turbine, work at height

Pages:
- https://cleanpower.org/wp-content/uploads/gateway/2024/03/ACP-Offshore-Marine-Transfer-Guidance.pdf (American Clean
  Power, "Offshore Marine Transfer Guidance", May 2023, 14 pages; it quotes the G+ transfer guideline section by
  section; its copyright note allows internal use only – cite, do not copy) – READ 10 Dec 2026 (download)
- https://tethys-engineering.pnnl.gov/sites/default/files/publications/Offshore_Marine_HealthSafety_Guidelines.pdf
  (RenewableUK, "Offshore Wind and Marine Energy Health and Safety Guidelines", 2014 Issue 2 – the original PDF, held
  in a US national lab's library; 12 years old) – READ 10 Dec 2026 (download; PPE passages)
- MCA MSN 1870 (M+F) Amendment 6 (URL in item 6; standards for PPE on UK ships, 11 Feb 2026; Amendment 5 was withdrawn
  12 Feb 2026) – READ 10 Dec 2026 (download)
- https://assets.publishing.service.gov.uk/media/5cc2c7ffed915d0567d2360c/Chapter_32_Ships_serving_offshore_renewables_installations_consultation_2019.pdf
  (UK Code of Safe Working Practices, chapter 32 – a **2019 consultation draft**) – READ 10 Dec 2026 (download)
- https://www.hse.gov.uk/pubns/ais1.pdf (HSE, "Personal buoyancy equipment on inland and inshore waters"; uses the old
  standard numbers BS EN 393–399) – READ 10 Dec 2026 (download)
- https://irata.org/uploads/documents/TC-102ENG_ICOP_Annex_S__001_03.10.2024.pdf (IRATA code of practice, Annex S
  "Working Over Water", 2024) – READ 10 Dec 2026 (download)
- https://www.petzl.com/INT/en/Professional/Helmets/VERTEX, …/Harnesses/VOLT-WIND-European-Version,
  https://www.petzl.com/int/en/professional/products/fall-arrest-energy-absorbing-lanyards/absorbica-y-mgo-european-version/ABSORBICA-Y-MGO-version-europe_PRO_a2m68000001126VAAQ.html
  (maker's product pages – used for how such gear looks and which standard it names) – READ 10 Dec 2026 (download)
- https://www.viking-life.com/industries/offshore-wind/ppe-offshore-wind/ and three product pages under
  /products/personal-protective-equipment/ (transfer suit, immersion suit, lifejacket; a maker) – READ 10 Dec 2026
  (download)
- https://www.globalwindsafety.org/standards/basic-safety-training-standard (GWO, BST V20, 10 March 2026) – READ 10 Dec
  2026 (download) – overview page only; the standard itself is in a page viewer on a host not allowed – NOT READ
- G+ "Good practice guideline – Offshore wind farm transfer" (2nd ed., Oct 2024) and "Working at height in the offshore
  wind industry" at publishing.energyinst.org / www.energyinst.org – **NOT READ** – HTTP 403 from the site (and the
  PDFs need a registered account, per the search result). Known only through ACP's quotes.
- https://www.hse.gov.uk/offshore/assets/docs/is1-2025.pdf (HSE, offshore oil and gas escape systems) – READ (download)
  – about lifeboats, not wind transfer; not used below.
- IMCA guidance on personnel transfer – NOT READ (host not on the list).

Facts (what is worn, standard, look – with page):
- **The set, in one sentence (RenewableUK C.1.2.6.3):** PPE for transfers "is likely to comprise: Harness, helmet,
  lanyards, boots and gloves; Immersion suit, thermal clothing, lifejacket (with a light and possibly a PLB)." And:
  "the lifejacket and harness must not interfere with the correct operation of either item."
- **Lifejacket / PFD:** ACP, citing the G+ guideline's section 7.1.1: "personal flotation device (PFD) (275 Newton SOLAS
  approved, not U.S. Coast Guard approved as of publication of this guidance)". IRATA: "The minimum of 275N buoyancy,
  twin chamber life jacket with 'crotch' straps may be a requirement on commercial offshore installations." Standard:
  "Lifejackets, performance level 275 … BS EN ISO 12402-2:2020" (level 150: BS EN ISO 12402-3:2020) (MSN 1870).
  Automatic: RenewableUK "lifejackets used on vessels will generally be auto-inflating"; HSE AIS1 "Automatically
  inflated lifejackets are suitable for those likely to fall into the water unexpectedly". Why 275: HSE AIS1 "when heavy
  protective clothing is being worn or loads such as tool belts are being carried". Look (one maker): a slim
  collar-style inflatable in a cover "Black wipeclean", "Red / Black" or "Yellow / Black", "180N" or "275N", "Double
  buoyancy chamber", buckle "Bikini front w. Harness", release "man+auto", optional "Spray hood", an emergency light
  (Viking YouSafe Pro page). So "275 N, automatic, with light" is supported; "always 275 N" is not – a risk-based
  choice in the documents read.
- **PLB (personal locator beacon):** RenewableUK "lifejacket (with a light and possibly a PLB)"; IRATA "PLBs are devices
  to be equipped with when working at open sea." No look described in what was read.
- **Immersion / transfer suit:** not always worn – ACP lists G+ section 8 "Use of immersion suits during standard CTV
  transfers" under "a risk-based approach to the use of immersion suits"; the UK draft chapter: "Consideration should
  be given to requiring an immersion/survival suit to be worn, particularly in cold conditions." Two kinds on a maker's
  pages: a **constant-wear crew-transfer suit** ("Approvals SOLAS/MED, CE/ISO", "High-vis yellow/black",
  "Retro-reflective piping", "3 mm Neoprene cuffs", "Hood stored in thigh pocket", "Compatible with multiple industry
  standard harness") and an **immersion (abandonment) suit** ("High visibility yellow", "Strap-attached gloves",
  "Heavy duty soles", "Light, whistle and buddy line", some with "A total of 275 N buoyancy … eliminating the need for a
  separate lifejacket"). No standard *number* for suits was on the pages read (ISO 15027 / SOLAS LSA wording: not
  verified). Colours seen: hi-vis yellow with black; orange / red were not on the pages read.
- **Helmet with chin strap:** Build UK: helmets "must meet BS EN 397, BS EN 12492 or BS EN 14052". Maker page: "DUAL
  chinstrap allows the worker to adjust chinstrap strength … work at height (EN 12492) or on the ground (EN 397)";
  certification line "CE, EN 397, EN 12492 (1), EN 50365"; unvented shell, brimless climbing-style, seven colours.
  MSN 1870: "Industry protective helmets - head protection to: EN 397:2025".
- **Full-body harness:** "Full body harnesses - BS EN 361:2002" (MSN 1870). Look (maker's wind harness): "fall-arrest
  and work positioning harness with five attachment points", colours "Black, Yellow", padded waistbelt and leg loops,
  "Protective plates on the back of the shoulder straps and waistbelt", tool loops; "CE EN 361, CE EN 358, CE EN 813".
- **Twin lanyard with energy absorber:** "Energy absorbers - BS EN 355:2002", "Lanyards - BS EN 354:2010", "Connectors -
  BS EN 362:2004" (MSN 1870). Look (maker): "a double lanyard with compact energy absorber", two large hooks at the
  ends, one connector to the harness, "80 (rope arms), or 150 FLEX (elasticized arms)"; "CE EN 355". On the boat-landing
  ladder a self-retracting lifeline is used instead (ACP: SRLs "conform to EN 360"; quick connector "certified according
  to EN 362 and EN 12275").
- **Gloves:** in RenewableUK's list; "Protective gloves against mechanical risks - BS EN 388:2016+A1:2018" (MSN 1870).
  ACP: connecting to the lifeline must work "while wearing gloves".
- **Safety boots:** in RenewableUK's list; "Safety footwear - BS EN ISO 20345:2022+A1:2024" (MSN 1870). The class
  "S3" was NOT found in any page read – not verified.
- **Eye protection:** "Personal eye protection – Specifications - BS EN 166:2002" and the newer "BS EN ISO
  16321-1:2022+A1:2025" both listed (MSN 1870) – EN 166 is being replaced.
- **Hearing protection:** "Hearing protectors. General requirements earmuffs - … BS EN 352-1:2020"; ear plugs EN 352-2,
  muffs on a helmet EN 352-3 (MSN 1870).
- **Hi-vis:** BS EN ISO 20471:2013+A1:2016 (MSN 1870); see item 6.
- Sceptical notes: MSN 1870 is for ships' crews, not a wind-farm rule – it is used here only as an official list of
  the standard numbers and titles (its §5.4 says it does not cover life-saving appliances). The G+ and GWO documents,
  which are the industry's own rules, were not readable; the offshore set above rests on RenewableUK (2014), ACP's
  quotes of G+ (2023), IRATA (2024) and makers' pages.

## 9. Trademarks / logos on PPE

Pages:
- https://us.msasafety.com/Trademarks ("Trademark Information", MSA Safety) – READ 10 Dec 2026 (download)
- https://www.petzl.com/INT/en/Professional/Helmets/VERTEX and the two other Petzl product pages – READ 10 Dec 2026
- https://www.petzl.com/INT/en/legal – downloaded, but the legal text is filled in by script and was not in the page –
  NOT READ. Snippet only – not read: the site's elements incl. trademarked names belong to Petzl Distribution.
- https://www.3m.com/3M/en_US/p/d/b00012428/ and www.3m.co.uk – NOT READ – HTTP 403 from the site. Snippet only – not
  read: Scotchlite material is "printed with 3M trademarks" so buyers can tell it is genuine.
- https://extensions.blender.org/terms-of-service/ – READ (item 4). CC texts – READ (items 1, 2).

Quotes:
- MSA (US list; shortened with "…"): "… V (Stylized) (2D), V (STYLIZED/V-GARD DESIGN) (2D), V and Design 3D, V-DESIGN
  (3D), … V-GARD, V-GARD 500 (2D Design), V-GARD C1 … are registered trademarks or trademarks in the United States owned
  or licensed by MSA Technology, LLC or its subsidiaries."
- MSA (EU list): "… V Design (3D), V-Design (2D), V-Design Stylized, … V-GARD, V-GARD C1 … are registered trademarks or
  trademarks in the EU and/or individual European countries owned or licensed by MSA Technology, LLC".
- MSA lists also name shapes as marks: "Cross-Shaped Design (Overhead View of , headgear)" [sic], "H1 Climbing Helmet 3D
  Design", "TOPGARD Design (3D)", "V-GARD (Crown Device) (2D)".
- MSA, about others' marks: "3M, SCOTCHLITE, and designs are trademarks of 3M, used under license in Canada."
- Petzl writes its product names with the registered sign on its own pages: "VERTEX®", "VOLT® WIND", "ABSORBICA®-Y MGO";
  page footer "© 2014 - 2026 Petzl Distribution".
- Blender Extensions terms 2.4: "Logo or other trademarked images of third-party software/companies should only be used
  if guidelines of that software/company allow it".
- CC BY 4.0 §2(b)(2): "Patent and trademark rights are not licensed under this Public License." CC0 §4(a): "No
  trademark or patent rights held by Affirmer are waived".

Facts:
- A helmet maker claims as trademarks not only names (V-GARD) but **designs and 3D shapes** of helmets (the "V" on the
  crown as "V Design (3D)", "H1 Climbing Helmet 3D Design"). (us.msasafety.com/Trademarks)
- SCOTCHLITE is named as a 3M trademark on MSA's page; 3M's own page could not be read.
- Petzl marks its product names with ®; its legal notice could not be read.
- No open licence read here (CC0, CC BY, MIT) gives any trademark right – so a free model that carries a brand name,
  a logo or a protected product shape is not cleared by its licence.
- Design consequence the pages support: no brand names, no logos, no printed tape markings, and no copy of a
  recognisable branded shape (for example a raised "V" ridge on a helmet crown) – generic shapes only.

---

## Open points (what could not be established)

1. blender.org/about/license – not readable by any tool here (bot check). What it says about artwork, add-ons and
   bundled data is still to be read in a browser.
2. CC's "Adapter's license chart" boxes (which adapter licences are green / yellow / grey for BY) – a picture.
3. The G+ transfer and work-at-height guidelines and the GWO standards' PPE lists – behind a 403 / a viewer.
4. ISO's own abstract of ISO 20471, 3M's standards page, OSHA's head-protection rules, the US mining rule – 403 or
   redirect; snippets only.
5. "S3" for boots, a standard number for immersion / transfer suits, and suit colours other than hi-vis yellow / black
   – not in any page read.
6. The last 7,312 characters of FSF's licence list were not read (the quoted entries are in the part that was).
