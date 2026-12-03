# Facts left out (no maker page)

Facts we looked for on the phone makers' own pages and did not find, so they are not on the site. Checked 2026-12-03.

## Samsung
- Model codes (SM-…) by region for every Galaxy line. Samsung's eSIM list and its support articles name models only; the regional product pages for older models are gone (404), and Samsung publishes no table of codes by region. The tables list model names only.
- How many eSIMs a Galaxy phone can store or use at once, for every line except the Galaxy S24, S24+ and S24 Ultra (Samsung UK article: one physical SIM plus one physical SIM or eSIM). Shown as "Not stated".
- Where to find the model code in Settings. Samsung's pages we read give only the EID location (Settings → About phone → Status).
- Galaxy Note20, Note20 Ultra, S20 FE, S21 FE and every Galaxy M model: not on Samsung's current eSIM list, and no other Samsung page we found says whether they have eSIM. Shown as "Not listed".
- Galaxy S10 and older: no Samsung page lists them one by one; shown as one row, "not on Samsung's eSIM list".
- Data Roaming steps for a travel eSIM: not on the Samsung pages read.

## Google
- Model codes for Pixel 3, Pixel 3 XL and Pixel 3a: not on Google's spec pages (the Pixel 3a XL section lists G020A to G020H; we do not split them between 3a and 3a XL).
- Region of some model codes (Pixel 6, 6 Pro, 7, 7 Pro, 7a, 8 Pro, 8a): Google labels them by network version (5G Sub-6, 5G mmWave) or Japan, not by country. Shown as Google labels them.
- Pixel 2 and 2 XL: Google's earlier-models spec page lists eSIM, but Google's dual SIM help starts at the Pixel 3a, and our verdict list says No for the line. The pixel-2-older page is held at its old date until this is settled (see the planner report).
- Pixel Fold (2023): Google lists it with dual SIM (nano SIM and eSIM), codes G9FPL and GOB96 (Japan), but no line on the site covers it. Not shown.
- Where Settings shows the G-code: Google's store help names only Settings → About phone → Model.
- Data Roaming steps for a travel eSIM: not on the Google page read.

## Apple
- Data Roaming steps for a travel eSIM: Apple's travel page tells you to choose the travel line for Cellular Data; it does not give a Data Roaming step, so the site does not either.
- Region of some older model numbers (iPhone XS, XS Max, XR, X, 8, 8 Plus, 7, 7 Plus and older): Apple lists them without a region except Japan or China mainland. Shown without a region.
- Whether the iPhone XS, iPhone 12 mini, iPhone 13 mini and iPhone SE versions sold in Hong Kong and Macao have eSIM: Apple's nano-SIM page points owners of these models in Hong Kong or Macao to the eSIM page, but Apple lists no separate Hong Kong model number. Not shown as a separate row.

## Guides (read 2026-12-03)
- That dialling *#06# shows the EID: no Apple, Samsung or Google page we read says so (Samsung's IMEI pages say *#06# shows the IMEI; Apple's and Google's ID pages don't mention the code). The guides give only the Settings paths. Note: the shared 30-second check on the home page and model pages still says *#06# shows an EID; that wording predates the guides and is flagged to the planner.
- A Settings screen that shows the carrier-lock status on a Samsung Galaxy or a Google Pixel: none on the Samsung or Google pages read (carrier pages such as AT&T's describe one, but they are not the maker). The carrier-lock guide gives the Settings check for iPhone only.
- Whether a carrier lock hides the "Add eSIM" option on Android: no maker page says so either way. Not claimed.
- Whether resetting network settings removes a downloaded eSIM: no Apple, Samsung or Google page read says either way. Not claimed.
- Which iPhone models and countries can activate an eSIM without Wi-Fi: Apple says "some eSIM-only models in some countries" without a list. Shown as Apple says it.
- Flight mode, SIM toggle or eSIM-specific troubleshooting steps for Galaxy phones: Samsung's official mobile-data page has none (only Samsung Community posts, which are not maker guidance). The Galaxy steps use the official page only.
- Menu names for other Android makers (Xiaomi, OnePlus, Motorola, Oppo, Nothing, Honor, Sony, Vivo, Huawei): not researched for guides 1 to 4; the guides send readers to their maker's support site.
- Google's steps to refresh the SIM status after a lock is removed (a dial code on the Pixel page): not copied, as the page frames it for one carrier case only; the guides link the page instead.

## "Check this phone" and Samsung model numbers (read 2026-12-03)
- What we match: the first letter and three digits after "SM-" (for example SM-A546), each paired with the phone name on one Samsung shop or business page (data/model-codes.json, listed on /methodology/). Samsung publishes no table of model numbers, so each pairing comes from one product page.
- Regional letters after those four characters (B, E, F, U, U1, W, N, 0 and so on): the Samsung pages read show different letters for the same phone in different countries (for example SM-A536W in Canada, SM-S906E in Australia), but no Samsung page says in words that every version with the same four characters is the same phone. The site reads them as the same phone and keeps the 30-second test as the final check.
- Galaxy Fold (2019, SM-F900 / SM-F907), Galaxy Z TriFold, Galaxy Note20 4G (SM-N980) and Galaxy S20+ 4G (SM-G985): no live Samsung page pairing the name and the model number was found in Samsung's UK, US, DE, IN, CA, AU, HK, SG, AE, NZ, ZA, PH, MY, IE, Levant, Africa, PK, ID, VN, TH, SA, BR, MX, IT, ES, FR, NL, SE, PL, TR or JP sitemaps. A phone reporting these model numbers gets "not on our list" and the Samsung test.
- Galaxy XCover, Note10 and tablets: model numbers seen on Samsung's pages, but no phone line on the site covers them. Not mapped.
- The model a browser reports: Chrome and most Android browsers now send a fixed placeholder ("K") in the User-Agent; the model comes only from the browser's own model hint (User-Agent Client Hints), which Firefox and Safari don't offer. Browser behaviour, not a maker fact: not cited.
- iPhones: Safari reports no model. The site shows the iPhone EID test (Settings → General → About, Apple's page) instead of a guess.
