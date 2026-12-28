/* eSIM.win phone checker. Runs in the browser; nothing typed is sent anywhere.
   Matching rules ported from the eSIM Genius phone matcher; verdicts come from
   data/phones.json (injected by build.py). The same file runs the home page
   and the embeddable checker (/embed/checker). "Check this phone" (home page
   only) reads the model the browser itself reports; it sends nothing. */
(function () {
  "use strict";
  var D = {"lines":[{"line":"Galaxy A54 / A55 / A56","verdict":"maybe","name":"Galaxy A54, A55 and A56","url":"/phones/galaxy-a54-a55-a56/"},{"line":"iPhone SE (2020 or 2022)","verdict":"yes","name":"iPhone SE (2020 or 2022)","url":"/phones/iphone-se/"},{"line":"iPhone XS / XS Max / XR","verdict":"yes","name":"iPhone XR, XS and XS Max","url":"/phones/iphone-xr-xs/"},{"line":"Galaxy S20 FE / S21 FE","verdict":"maybe","name":"Galaxy S20 FE and S21 FE","url":"/phones/galaxy-s20-fe-s21-fe/"},{"line":"iPhone 11 / 11 Pro","verdict":"yes","name":"iPhone 11","url":"/phones/iphone-11/"},{"line":"iPhone 12 / 12 mini / 12 Pro","verdict":"yes","name":"iPhone 12","url":"/phones/iphone-12/"},{"line":"iPhone 13 / 13 mini / 13 Pro","verdict":"yes","name":"iPhone 13","url":"/phones/iphone-13/"},{"line":"Other Galaxy A / M series","verdict":"maybe","name":"other Galaxy A and M phones","url":"/phones/galaxy-a-m-series/"},{"line":"iPhone bought in mainland China","verdict":"maybe","name":"an iPhone bought in mainland China","url":"/phones/iphone-mainland-china/"},{"line":"Pixel 6 / 7 series","verdict":"yes","name":"Pixel 6 and Pixel 7","url":"/phones/pixel-6-7/"},{"line":"iPhone X / 8 or older","verdict":"no","name":"iPhone X, iPhone 8 and older","url":"/phones/iphone-x-8-older/"},{"line":"Galaxy S20 series / Note20","verdict":"yes","name":"Galaxy S20 and Note20","url":"/phones/galaxy-s20-note20/"},{"line":"Galaxy S21 series","verdict":"yes","name":"Galaxy S21","url":"/phones/galaxy-s21/"},{"line":"Pixel 3 / 3a series","verdict":"yes","name":"Pixel 3 and 3a","url":"/phones/pixel-3-3a/"},{"line":"Pixel 4 / 5 series","verdict":"yes","name":"Pixel 4 and 5","url":"/phones/pixel-4-5/"},{"line":"Galaxy S10 or older","verdict":"no","name":"Galaxy S10 and older","url":"/phones/galaxy-s10-older/"},{"line":"iPhone 14 / 14 Pro","verdict":"yes","name":"iPhone 14","url":"/phones/iphone-14/"},{"line":"Galaxy S22 series","verdict":"yes","name":"Galaxy S22","url":"/phones/galaxy-s22/"},{"line":"Galaxy Z Flip / Z Fold (any)","verdict":"yes","name":"Galaxy Z Flip and Z Fold","url":"/phones/galaxy-z-flip-fold/"},{"line":"Pixel 8 / 8 Pro / 8a","verdict":"yes","name":"Pixel 8","url":"/phones/pixel-8/"},{"line":"iPhone 15 / 15 Pro","verdict":"yes","name":"iPhone 15","url":"/phones/iphone-15/"},{"line":"Galaxy S23 series","verdict":"yes","name":"Galaxy S23","url":"/phones/galaxy-s23/"},{"line":"Pixel 2 or older","verdict":"no","name":"Pixel 2 and older","url":"/phones/pixel-2-older/","reason":"Not for a travel eSIM: Google says eSIM on the Pixel 2 works only on phones bought with Google Fi service, and the first Pixel has none. You'd need a physical SIM instead."},{"line":"iPhone 16 / 16 Pro / 16e","verdict":"yes","name":"iPhone 16","url":"/phones/iphone-16/"},{"line":"Galaxy S24 series","verdict":"yes","name":"Galaxy S24","url":"/phones/galaxy-s24/"},{"line":"Pixel 9 / 9 Pro / 9a","verdict":"yes","name":"Pixel 9","url":"/phones/pixel-9/"},{"line":"Xiaomi 13T / 14 / 15 series (or newer)","verdict":"maybe","name":"Xiaomi phones","url":"/phones/xiaomi/"},{"line":"OnePlus 11 or newer","verdict":"maybe","name":"OnePlus phones","url":null},{"line":"iPhone 17 / 17 Pro / iPhone Air / 17e","verdict":"yes","name":"iPhone 17 and iPhone Air","url":"/phones/iphone-17/"},{"line":"Galaxy S25 series / S25 Edge","verdict":"yes","name":"Galaxy S25","url":"/phones/galaxy-s25/"},{"line":"Pixel 10 series (or newer)","verdict":"yes","name":"Pixel 10 and newer","url":"/phones/pixel-10/"},{"line":"Motorola Razr / Edge (2022+)","verdict":"maybe","name":"Motorola Razr and Edge","url":null},{"line":"Oppo Find X3 or newer","verdict":"maybe","name":"Oppo Find X","url":null},{"line":"Nothing Phone (2) or newer","verdict":"maybe","name":"Nothing phones","url":"/phones/nothing-phone/"},{"line":"Honor Magic5 / 90 or newer","verdict":"maybe","name":"Honor phones","url":"/phones/honor/"},{"line":"Sony Xperia 1 IV or newer","verdict":"maybe","name":"Sony Xperia","url":null},{"line":"Vivo X90 or newer","verdict":"maybe","name":"vivo phones","url":"/phones/vivo/"},{"line":"Huawei P40 or newer","verdict":"maybe","name":"Huawei phones","url":null},{"line":"iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)","verdict":"yes","name":"iPhone 18 Pro and iPhone Duo","url":"/phones/iphone-18/"},{"line":"Galaxy S26 series (or newer)","verdict":"yes","name":"Galaxy S26","url":"/phones/galaxy-s26/"},{"line":"Another recent phone (2021+)","verdict":"maybe","name":"another recent phone","url":null},{"line":"A phone from 2018 or earlier","verdict":"no","name":"a phone from 2018 or earlier","url":null}],"reason":{"yes":"This model line supports eSIM in essentially all retail versions. Make sure it is carrier-unlocked.","maybe":"eSIM depends on the exact version of this phone, for example where it was sold. The steps below tell you for sure.","no":"This model line has no eSIM hardware. You'd need a physical SIM instead.","brand":"Some models of this brand have eSIM and some don't, depending on the model and where it was sold. The steps below tell you for sure.","se":"The first iPhone SE (2016) has no eSIM. The 2020 and 2022 models do. Add the year, for example “iPhone SE 2022”.","unknown":"We can't place this model on our list, so we won't guess. The steps below tell you for sure.","model_yes":"The maker's own pages list eSIM for this model. Make sure it is carrier-unlocked.","model_no":"The maker lists no eSIM for this model. You'd need a physical SIM instead."},"checked":"28 Dec 2026","steps":{"apple":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → General → About</span> and scroll down. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Cellular</span>, then Add eSIM (Apple also names this step “Set Up Cellular or Add eSIM”).</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","samsung":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → About phone → Status</span>. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Connections → SIM manager → Add eSIM</span>.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","google":"<ol class=\"steps\"><li>Open <span class=\"path\">Settings → About phone → SIM status</span>. If an <b>EID</b> is listed, the phone has eSIM.</li><li>No EID? Look for the eSIM option in Settings: <span class=\"path\">Settings → Network &amp; internet → SIMs → Add SIM → Set up an eSIM</span>.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>","other":"<ol class=\"steps\"><li>Look for an <b>EID</b> in Settings: on iPhone <span class=\"path\">Settings → General → About</span>, on Samsung <span class=\"path\">Settings → About phone → Status</span>, on Pixel <span class=\"path\">Settings → About phone → SIM status</span>. If an EID is listed, the phone has eSIM. <a href=\"/guides/find-eid/\">Where to find the EID</a>.</li><li>No EID? Open Settings and look for an option to add an eSIM in the SIM or mobile network section. If there is one, the phone has eSIM.</li><li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>"},"models":[["Galaxy A56",0,1,"/phones/galaxy-a56-5g/","yes"],["Galaxy A55",0,2,"/phones/galaxy-a55-5g/","yes"],["Galaxy A54",0,3,"/phones/galaxy-a54-5g/"],["iPhone SE (2nd generation)",1,4,"/phones/iphone-se-2nd-generation/"],["iPhone SE (3rd generation)",1,5,"/phones/iphone-se-3rd-generation/"],["iPhone XS",2,6],["iPhone XS Max",2,7],["iPhone XR",2,8,"/phones/iphone-xr/"],["Galaxy S20 FE",3,9],["Galaxy S21 FE",3,9],["iPhone 11",4,10],["iPhone 11 Pro",4,11],["iPhone 11 Pro Max",4,12],["iPhone 12 mini",5,13],["iPhone 12",5,14],["iPhone 12 Pro",5,15],["iPhone 12 Pro Max",5,16],["iPhone 13 mini",6,17],["iPhone 13",6,18],["iPhone 13 Pro",6,19],["iPhone 13 Pro Max",6,20],["Galaxy A57",7,21,"/phones/galaxy-a57-5g/","yes"],["Galaxy A37",7,22,"/phones/galaxy-a37-5g/"],["Galaxy A36",7,23,"/phones/galaxy-a36-5g/"],["Galaxy A35",7,24,"/phones/galaxy-a35-5g/"],["Galaxy A27",7,25,"/phones/galaxy-a27-5g/"],["Galaxy A26",7,25,"/phones/galaxy-a26-5g/"],["Galaxy A25 5G",7,26],["Galaxy A23 5G",7,26],["Galaxy A17 5G",7,25,"/phones/galaxy-a17/"],["Galaxy A17",7,27,"/phones/galaxy-a17/"],["Galaxy A16 5G",7,28,"/phones/galaxy-a16/"],["Galaxy A16",7,29,"/phones/galaxy-a16/"],["Galaxy M series (any)",7,30],["Pixel 7",9,0],["Pixel 7 Pro",9,0],["Pixel 7a",9,0,"/phones/pixel-7a/"],["Pixel 6",9,0],["Pixel 6 Pro",9,0],["Pixel 6a",9,0,"/phones/pixel-6a/"],["iPhone X",10,0],["iPhone 8 Plus",10,0],["iPhone 8",10,0],["iPhone 7 Plus",10,0],["iPhone 7",10,0],["iPhone SE (1st generation)",10,0],["iPhone 6s Plus",10,0],["iPhone 6s",10,0],["iPhone 6 Plus",10,0],["iPhone 6",10,0],["Galaxy S20",11,0],["Galaxy S20+",11,0],["Galaxy S20 Ultra",11,0],["Galaxy Note20",11,9],["Galaxy Note20 Ultra",11,9],["Galaxy S21",12,0],["Galaxy S21+",12,0],["Galaxy S21 Ultra",12,0],["Pixel 3a",13,31],["Pixel 3a XL",13,32],["Pixel 3",13,33],["Pixel 3 XL",13,33],["Pixel 5a (5G)",14,0],["Pixel 5",14,0],["Pixel 4a (5G)",14,0],["Pixel 4a",14,34],["Pixel 4",14,35],["Pixel 4 XL",14,35],["Galaxy S10, S10+, S10e and older S models",15,36],["iPhone 14",16,37],["iPhone 14 Plus",16,38],["iPhone 14 Pro",16,39],["iPhone 14 Pro Max",16,40],["Galaxy S22",17,0],["Galaxy S22+",17,0],["Galaxy S22 Ultra",17,0],["Galaxy Z Fold8 Ultra",18,0],["Galaxy Z Fold8",18,0],["Galaxy Z Flip8",18,0],["Galaxy Z TriFold",18,0],["Galaxy Z Fold7",18,0],["Galaxy Z Flip7",18,0],["Galaxy Z Flip7 FE",18,0],["Galaxy Z Fold6",18,0],["Galaxy Z Flip6",18,0],["Galaxy Z Fold5",18,0],["Galaxy Z Flip5",18,0],["Galaxy Z Fold4",18,0],["Galaxy Z Flip4",18,0],["Galaxy Z Fold3",18,0],["Galaxy Z Flip3",18,0],["Galaxy Z Fold2",18,0],["Galaxy Z Flip 5G",18,0],["Galaxy Z Flip",18,0],["Galaxy Fold",18,0],["Pixel 8",19,0],["Pixel 8 Pro",19,0],["Pixel 8a",19,0,"/phones/pixel-8a/"],["iPhone 15",20,41],["iPhone 15 Plus",20,42],["iPhone 15 Pro",20,43],["iPhone 15 Pro Max",20,44],["Galaxy S23",21,0],["Galaxy S23+",21,0],["Galaxy S23 Ultra",21,0],["Galaxy S23 FE",21,0,"/phones/galaxy-s23-fe/"],["Pixel 2",22,45],["Pixel 2 XL",22,45],["Pixel",22,46],["Pixel XL",22,46],["iPhone 16",23,47],["iPhone 16 Plus",23,48],["iPhone 16 Pro",23,49],["iPhone 16 Pro Max",23,50],["iPhone 16e",23,51],["Galaxy S24",24,0],["Galaxy S24+",24,0],["Galaxy S24 Ultra",24,0],["Galaxy S24 FE",24,0,"/phones/galaxy-s24-fe/"],["Pixel 9",25,0],["Pixel 9 Pro",25,0],["Pixel 9 Pro XL",25,0],["Pixel 9 Pro Fold",25,0],["Pixel 9a",25,0,"/phones/pixel-9a/"],["Xiaomi 18 Pro Max",26,52],["Xiaomi 18 Pro",26,53],["POCO X8s",26,54],["POCO F9 Ultra",26,55],["POCO F9 Pro",26,56],["Redmi Note 17 Pro Max",26,57],["Redmi Note 17 Pro 5G",26,58],["Xiaomi 17",26,59],["Xiaomi 17 Ultra",26,60],["Xiaomi 17T",26,61],["Xiaomi 17T Pro",26,61],["Redmi Note 15 Pro+ 5G",26,62],["Redmi Note 15 Pro 5G",26,63],["POCO F8 Ultra",26,55],["POCO F8 Pro",26,52],["Xiaomi 15T",26,59],["Xiaomi 15T Pro",26,64],["Xiaomi 15 Ultra",26,65],["Xiaomi 15",26,66],["Redmi Note 14 Pro+ 5G",26,67],["Redmi Note 14 Pro 5G",26,55],["Xiaomi 14T Pro",26,68],["Xiaomi 14T",26,68],["Xiaomi 14",26,69],["Redmi Note 13 Pro+ 5G",26,70],["Redmi Note 13 Pro 5G",26,70],["Xiaomi 13T Pro",26,55],["Xiaomi 13T",26,69],["Xiaomi 13 Lite",26,71],["Xiaomi 13",26,72],["Xiaomi 13 Pro",26,72],["Xiaomi 12T Pro",26,73],["iPhone 17",28,74],["iPhone 17 Pro",28,75],["iPhone 17 Pro Max",28,76],["iPhone Air",28,0,"/phones/iphone-air/"],["iPhone 17e",28,0,"/phones/iphone-17e/"],["Galaxy S25",29,0],["Galaxy S25+",29,0],["Galaxy S25 Ultra",29,0],["Galaxy S25 Edge",29,0],["Galaxy S25 FE",29,0],["Pixel 11",30,0],["Pixel 11 Pro",30,0],["Pixel 11 Pro XL",30,0],["Pixel 11 Pro Fold",30,0],["Pixel 10",30,0],["Pixel 10 Pro",30,0],["Pixel 10 Pro XL",30,0],["Pixel 10 Pro Fold",30,0],["Pixel 10a",30,0,"/phones/pixel-10a/"],["Nothing Phone (4b)",33,77,"/phones/nothing-phone-4b/"],["Nothing Phone (4a) Pro",33,78,"/phones/nothing-phone-4a-pro/","yes"],["Nothing Phone (4a)",33,77,"/phones/nothing-phone-4a/"],["Nothing Phone (3)",33,0,"/phones/nothing-phone-3/","yes"],["Nothing Phone (3a) Pro",33,78,"/phones/nothing-phone-3a-pro/","yes"],["Nothing Phone (3a)",33,77,"/phones/nothing-phone-3a/"],["Nothing Phone (3a) Lite",33,77],["CMF Phone 2 Pro",33,77,"/phones/cmf-phone-2-pro/"],["Nothing Phone (2a) Plus",33,0,"","no"],["Nothing Phone (2a)",33,0,"","no"],["Nothing Phone (2)",33,0,"","no"],["Nothing Phone (1)",33,0,"","no"],["CMF Phone 1",33,0,"","no"],["Honor Magic8 Pro",34,79],["Honor Magic7 Pro",34,79,"/phones/honor-magic7-pro/","yes"],["Honor Magic6 Pro",34,79],["Honor Magic5 Pro",34,79],["Honor Magic4 Pro",34,79],["Honor Magic V6",34,79,"/phones/honor-magic-v6/","yes"],["Honor Magic V5",34,79,"/phones/honor-magic-v5/","yes"],["Honor Magic V3",34,79],["Honor Magic V2",34,79],["Honor Magic Vs",34,79],["Honor 600 Pro",34,79],["Honor 600",34,79],["Honor 400 Pro",34,79],["Honor 400",34,79,"/phones/honor-400/","yes"],["Honor 200 Pro",34,79],["Honor 200",34,79],["Honor 90",34,79],["Honor Magic8 Lite",34,0],["Honor Magic7 Lite",34,0],["Honor 600 Lite",34,80],["Honor 400 Lite",34,81,"/phones/honor-400-lite/"],["Honor X9e Pro",34,82,"/phones/honor-x9e-pro/","no"],["Honor X9d",34,83,"/phones/honor-x9d/"],["Honor X9c",34,83,"/phones/honor-x9c/"],["Honor X8c",34,83],["vivo X500 E",36,0],["vivo X500",36,0],["vivo X500 Pro",36,0],["vivo X500 Pro Max",36,0],["vivo X Fold6",36,0],["vivo X300 Ultra",36,0],["vivo X300 FE",36,0],["vivo X200T",36,0],["vivo X300",36,0],["vivo X300 Pro",36,0],["vivo X Fold5",36,0],["vivo X200 FE",36,0],["vivo X200",36,0],["vivo X200 Pro",36,0],["vivo X100 Pro",36,0],["vivo X90 Pro",36,0],["vivo V80",36,0],["vivo V80 Lite 5G",36,84],["vivo V70 FE",36,84],["vivo V70",36,85,"/phones/vivo-v70/"],["vivo V60",36,86,"/phones/vivo-v60/"],["vivo V60 Lite 5G",36,0],["vivo V50",36,87,"/phones/vivo-v50/"],["vivo V50e",36,88],["vivo V50 Lite 5G",36,88],["vivo V40",36,89],["vivo V40 SE",36,0],["vivo V40 SE 5G",36,0],["vivo V40 Lite",36,90,"/phones/vivo-v40-lite/"],["vivo V29 Lite 5G",36,88],["vivo V29",36,89],["vivo V27",36,91,"/phones/vivo-v27/","no"],["vivo Y31 5G",36,0],["iPhone 18 Pro",38,0],["iPhone 18 Pro Max",38,0],["iPhone Duo",38,0,"/phones/iphone-duo/"],["Galaxy S26",39,0],["Galaxy S26+",39,0],["Galaxy S26 Ultra",39,0],["Galaxy S26 FE",39,0]],"notes":["","eSIM on Samsung's product pages for 27 countries. Only the pages for Hong Kong and Taiwan list none.","eSIM on Samsung's product pages for 18 countries. Only the pages for Hong Kong and Taiwan list none.","Samsung lists eSIM for this model only in Europe, North America, Korea and Japan.","A2298 (China mainland): not among the iPhones that Apple says support eSIM in China mainland.","A2785 (China): not among the iPhones that Apple says support eSIM in China mainland.","A2100 (China mainland): not among the iPhones that Apple says support eSIM in China mainland.","A2104 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2108 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","Not on Samsung's current eSIM list. Test the phone.","A2223 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2217 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2220 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2400 (China mainland): not among the iPhones that Apple says support eSIM in China mainland.","A2404 (China Mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2408 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2412 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2629 (China mainland): not among the iPhones that Apple says support eSIM in China mainland.","A2634 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2639 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2644 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","eSIM on Samsung's product pages for 28 countries. Hong Kong's page lists none; the US answer comes from Samsung's eSIM list.","eSIM on Samsung's product pages in most countries, but not on the ones for India, Kazakhstan and Hong Kong.","eSIM on Samsung's product pages for 20 countries, from the UK and Türkiye to Australia, and on its list for the US and Canada. The pages for India, Bangladesh, Kazakhstan, Latin America, Hong Kong and Taiwan list none.","Samsung lists eSIM for this model only in Europe, North America and Korea. The versions sold in Türkiye, India and Mexico list none.","Samsung lists eSIM for this model only in North America. The version sold in Mexico lists none.","Samsung lists eSIM for this model only in Japan.","The A17 without 5G is not on Samsung's eSIM list. Only the A17 5G sold in the US and Canada has eSIM.","Samsung lists eSIM for this model only in North America.","The A16 without 5G is not on Samsung's eSIM list. Only the A16 5G sold in North America is.","No Galaxy M model is on Samsung's eSIM list.","Google: eSIM in select markets. Google's eSIM help says a Pixel 3a bought with Verizon service or in Japan doesn't work with eSIM.","Google: eSIM in select markets. Google's eSIM help says a Pixel 3a bought with Verizon service (G020A, G020E) or in Japan (G020D, G020H) doesn't work with eSIM.","Google's eSIM help: in the US and Canada, only a Pixel 3 bought from Sprint or Google Fi works with eSIM; one bought in Australia, Taiwan or Japan doesn't.","Google: eSIM in select markets, see your carrier.","Google: eSIM enabled only for AU, CA, DE, ES, GB, JP, TW and US.","Not on Samsung's eSIM list: the oldest S model on it is the Galaxy S20.","A2884 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2888 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2892 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A2896 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3092 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3096 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3104 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3108 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","Google's spec sheet lists eSIM, but Google's eSIM help says only phones bought with Google Fi service work with it.","Google's spec sheet lists a nano SIM slot and no eSIM; Google's eSIM help says no Pixel (2016) works with eSIM.","A3288 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3291 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3294 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3297 (China mainland, Hong Kong, Macao): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3410 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","eSIM carriers listed in 54 countries and regions.","eSIM carriers listed in 51 countries and regions.","eSIM carriers listed in 41 countries and regions.","eSIM carriers listed in 50 countries and regions.","eSIM carriers listed in 52 countries and regions.","eSIM carriers listed in 61 countries and regions.","eSIM carriers listed in 62 countries and regions.","eSIM carriers listed in 56 countries and regions.","eSIM carriers listed in 51 countries and regions. Xiaomi: the Leica Version supports either dual eSIM or single eSIM.","eSIM carriers listed in 64 countries and regions.","eSIM carriers listed in 55 countries and regions.","eSIM carriers listed in 58 countries and regions.","eSIM carriers listed in 57 countries and regions.","eSIM carriers listed in 39 countries and regions.","eSIM carriers listed in 45 countries and regions.","eSIM carriers listed in 53 countries and regions.","eSIM carriers listed in 50 countries and regions. Xiaomi: takes an eSIM in either SIM slot.","eSIM carriers listed in 59 countries and regions.","eSIM carriers listed in 60 countries and regions.","eSIM carriers listed in 27 countries and regions.","eSIM carriers listed in 29 countries and regions.","eSIM carriers listed in 44 countries and regions.","A3521 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3524 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","A3527 (China mainland): Apple lists this version with Dual SIM with two nano-SIM cards, and not among the iPhones that support eSIM in China mainland.","eSIM only in the versions sold in Japan, Nothing says.","eSIM in every country except India, Nothing says.","Except the version sold in mainland China.","Honor ties eSIM to the European models, Luna-N31A and Luna-N31C.","eSIM only in the European model, Honor says.","Not on Honor's eSIM list; its product pages list two nano-SIM cards.","On Honor's eSIM list, but its product pages list two nano-SIM cards and no eSIM.","eSIM only in some regions, vivo says.","eSIM only in some regions, vivo says: 28 countries on its pages. India's page lists two nano-SIM cards.","eSIM only in the Middle East and Africa, vivo says: 11 countries on its pages. India's version lists two nano-SIM cards.","eSIM only in some regions, vivo says. It names carriers in 15 countries; India's version has none.","eSIM only in Europe, vivo says.","eSIM only in Europe and Latin America, vivo says.","vivo's carrier list names Austria, Czechia, Italy, Portugal and Spain only, and no product page we read mentions eSIM.","Not on vivo's eSIM list; its product pages list two nano-SIM cards."],"codes":{"A032":"Galaxy A03 Core","A035":"Galaxy A03","A037":"Galaxy A03s","A042":"Galaxy A04e","A045":"Galaxy A04","A047":"Galaxy A04s","A055":"Galaxy A05","A057":"Galaxy A05s","A065":"Galaxy A06","A066":"Galaxy A06 5G","A075":"Galaxy A07","A076":"Galaxy A07 5G","A077":"Galaxy A07s","A085":"Galaxy A08","A135":"Galaxy A13","A136":"Galaxy A13 5G","A137":"Galaxy A13 2022","A145":"Galaxy A14","A146":"Galaxy A14 5G","A155":"Galaxy A15","A156":"Galaxy A15 5G","A165":"Galaxy A16","A166":"Galaxy A16 5G","A175":"Galaxy A17","A176":"Galaxy A17 5G","A185":"Galaxy A18","A205":"Galaxy A20","A225":"Galaxy A22","A226":"Galaxy A22 5G","A235":"Galaxy A23","A236":"Galaxy A23 5G","A245":"Galaxy A24","A256":"Galaxy A25 5G","A266":"Galaxy A26 5G","A276":"Galaxy A27 5G","A325":"Galaxy A32","A326":"Galaxy A32 5G","A336":"Galaxy A33 5G","A346":"Galaxy A34 5G","A356":"Galaxy A35 5G","A366":"Galaxy A36 5G","A376":"Galaxy A37 5G","A525":"Galaxy A52","A528":"Galaxy A52s 5G","A536":"Galaxy A53 5G","A546":"Galaxy A54 5G","A556":"Galaxy A55 5G","A566":"Galaxy A56 5G","A576":"Galaxy A57 5G","A736":"Galaxy A73 5G","F700":"Galaxy Z Flip","F707":"Galaxy Z Flip 5G","F711":"Galaxy Z Flip3 5G","F721":"Galaxy Z Flip4","F731":"Galaxy Z Flip5","F741":"Galaxy Z Flip6","F761":"Galaxy Z Flip7 FE","F766":"Galaxy Z Flip7","F776":"Galaxy Z Flip8","F916":"Galaxy Z Fold2","F926":"Galaxy Z Fold3 5G","F936":"Galaxy Z Fold4","F946":"Galaxy Z Fold5","F956":"Galaxy Z Fold6","F966":"Galaxy Z Fold7","F971":"Galaxy Z Fold8","F976":"Galaxy Z Fold8 Ultra","G780":"Galaxy S20 FE","G781":"Galaxy S20 FE 5G","G970":"Galaxy S10e","G973":"Galaxy S10","G975":"Galaxy S10+","G980":"Galaxy S20","G981":"Galaxy S20 5G","G986":"Galaxy S20+ 5G","G988":"Galaxy S20 Ultra 5G","G990":"Galaxy S21 FE 5G","G991":"Galaxy S21 5G","G996":"Galaxy S21+ 5G","G998":"Galaxy S21 Ultra 5G","M055":"Galaxy M05","M066":"Galaxy M06 5G","M075":"Galaxy M07","M076":"Galaxy M17e 5G","M085":"Galaxy M08 LTE","M127":"Galaxy M12","M156":"Galaxy M15 5G Prime","M166":"Galaxy M16 5G","M176":"Galaxy M17 5G","M325":"Galaxy M32","M336":"Galaxy M33 5G","M346":"Galaxy M34 5G","M356":"Galaxy M35 5G","M366":"Galaxy M36 5G","M476":"Galaxy M47 5G","M536":"Galaxy M53 5G","M546":"Galaxy M54 5G","M556":"Galaxy M55 5G","M558":"Galaxy M55s 5G","M566":"Galaxy M56 5G","N981":"Galaxy Note20 5G","N986":"Galaxy Note20 Ultra","S711":"Galaxy S23 FE","S721":"Galaxy S24 FE","S731":"Galaxy S25 FE","S741":"Galaxy S26 FE","S901":"Galaxy S22 5G","S906":"Galaxy S22+","S908":"Galaxy S22 Ultra","S911":"Galaxy S23","S916":"Galaxy S23+","S918":"Galaxy S23 Ultra","S921":"Galaxy S24","S926":"Galaxy S24+","S928":"Galaxy S24 Ultra","S931":"Galaxy S25","S936":"Galaxy S25+","S937":"Galaxy S25 Edge","S938":"Galaxy S25 Ultra","S942":"Galaxy S26","S947":"Galaxy S26+","S948":"Galaxy S26 Ultra"},"how":"/methodology/samsung-model-numbers/"};
  var byLine = {};
  D.lines.forEach(function (l) { byLine[l.line] = l; });

  function norm(s) {
    return String(s).normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
      .replace(/[_+]/g, " ").replace(/\s+/g, " ").trim();
  }
  /* Exact model names from the maker tables on the phone pages (models[] in
     data/phones.json). "Galaxy S23 FE" sits in the Galaxy S23 series line
     there, so it resolves to that line. A name without "5G" also matches with
     it ("Galaxy A54" = "Galaxy A54 5G"); a name with "5G" matches only with it. */
  function mkey(s) {
    /* Nothing writes "Phone (4b)", people write "nothing 4b": brackets and the word "phone" don't count */
    return norm(String(s).replace(/\+/g, " plus ").replace(/[()]/g, " ")).replace(/^(samsung|google|apple) /, "").replace(/^galaxy /, "")
      .replace(/^cmf by nothing /, "cmf ").replace(/^(nothing|cmf) phone /, "$1 ")
      .replace(/^honor magic (?=\d)/, "honor magic"); /* Honor writes "Magic7 Pro", people write "magic 7 pro" */
  }
  var byModel = {};
  (D.models || []).forEach(function (m) {
    var rec = {name: m[0], line: D.lines[m[1]], note: D.notes[m[2]], url: m[3] || "", verdict: m[4] || ""}, k = mkey(m[0]);
    if (!byModel[k]) byModel[k] = rec;
    if (!/ 5g$/.test(k) && !byModel[k + " 5g"]) byModel[k + " 5g"] = rec;
  });

  function family(t) {
    if (/\biphone\b|\bapple\b/.test(t)) return "apple";
    if (/\bsamsung\b|\bgalaxy\b/.test(t)) return "samsung";
    if (/\bpixel\b|\bgoogle\b/.test(t)) return "google";
    return "other";
  }
  function iphone(t) {
    if (/\bchina\b|\bchinese\b|\bmainland\b/.test(t)) return "iPhone bought in mainland China";
    if (/\bduo\b|\bfold\b/.test(t)) return "iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)";
    if (/\bair\b/.test(t)) return "iPhone 17 / 17 Pro / iPhone Air / 17e";
    if (/\bse\b/.test(t)) {
      if (/2016|\b1st\b|\bfirst\b/.test(t)) return "iPhone X / 8 or older";
      if (/2020|2022|\b2nd\b|\b3rd\b|\bsecond\b|\bthird\b/.test(t)) return "iPhone SE (2020 or 2022)";
      return null;
    }
    if (/\bxs\b|\bxs ?max\b|\bxr\b/.test(t)) return "iPhone XS / XS Max / XR";
    var m = t.match(/iphone ?(\d{1,2})(?!\d)/) || t.match(/^(?:apple )?(\d{1,2})(?!\d)/);
    if (!m) return /iphone ?x\b/.test(t) ? "iPhone X / 8 or older" : null;
    var v = +m[1];
    if (v >= 18) return "iPhone 18 Pro / 18 Pro Max / iPhone Duo (or newer)";
    var L = {17: "iPhone 17 / 17 Pro / iPhone Air / 17e", 16: "iPhone 16 / 16 Pro / 16e", 15: "iPhone 15 / 15 Pro",
      14: "iPhone 14 / 14 Pro", 13: "iPhone 13 / 13 mini / 13 Pro", 12: "iPhone 12 / 12 mini / 12 Pro", 11: "iPhone 11 / 11 Pro"};
    if (L[v]) return L[v];
    if (v >= 2 && v <= 8) return "iPhone X / 8 or older";
    return null;
  }
  function galaxy(t) {
    if (/\bz ?flip|\bz ?fold|\bflip ?\d|\bfold ?\d|\bflip\b|\bfold\b/.test(t)) return "Galaxy Z Flip / Z Fold (any)";
    var note = t.match(/\bnote ?(\d{1,2})\b/);
    if (note) return +note[1] === 20 ? "Galaxy S20 series / Note20" : null;
    var s = t.match(/(?:^|[\s-])s ?(\d{1,2})(?:\s|$|[a-z+-])/);
    if (s) {
      var v = +s[1];
      if (/\bfe\b/.test(t)) return v === 20 || v === 21 ? "Galaxy S20 FE / S21 FE" : null;
      if (v >= 26) return "Galaxy S26 series (or newer)";
      var L = {25: "Galaxy S25 series / S25 Edge", 24: "Galaxy S24 series", 23: "Galaxy S23 series",
        22: "Galaxy S22 series", 21: "Galaxy S21 series", 20: "Galaxy S20 series / Note20"};
      if (L[v]) return L[v];
      if (v >= 2 && v <= 10) return "Galaxy S10 or older";
      return null;
    }
    /* A and M models, with or without a letter after the number (A05s, A52s, M17e) */
    var a = t.match(/(?:^|[\s-])a ?(\d{2})[a-z]?\b/);
    if (a) return ["54", "55", "56"].indexOf(a[1]) >= 0 ? "Galaxy A54 / A55 / A56" : "Other Galaxy A / M series";
    if (/(?:^|[\s-])m ?\d{2}[a-z]?\b/.test(t)) return "Other Galaxy A / M series";
    return null;
  }
  function pixel(t) {
    var m = t.match(/pixel ?(\d{1,2})/);
    if (!m) return null;
    var v = +m[1];
    if (v >= 10) return "Pixel 10 series (or newer)";
    var L = {9: "Pixel 9 / 9 Pro / 9a", 8: "Pixel 8 / 8 Pro / 8a", 7: "Pixel 6 / 7 series", 6: "Pixel 6 / 7 series",
      5: "Pixel 4 / 5 series", 4: "Pixel 4 / 5 series", 3: "Pixel 3 / 3a series", 2: "Pixel 2 or older", 1: "Pixel 2 or older"};
    return L[v] || null;
  }
  /* Other brands: the list has one "check your variant" line per brand. We only
     use it to point at the brand page; the verdict stays "check". */
  var OTHER = [[/xiaomi|redmi|poco/, "Xiaomi 13T / 14 / 15 series (or newer)"], [/oneplus|one plus/, "OnePlus 11 or newer"],
    [/\boppo\b/, "Oppo Find X3 or newer"], [/motorola|\bmoto\b|\brazr\b/, "Motorola Razr / Edge (2022+)"],
    [/\bnothing\b/, "Nothing Phone (2) or newer"], [/\bhonor\b/, "Honor Magic5 / 90 or newer"],
    [/xperia|\bsony\b/, "Sony Xperia 1 IV or newer"], [/\bvivo\b/, "Vivo X90 or newer"], [/huawei/, "Huawei P40 or newer"]];

  function match(input) {
    var t = norm(input), f = family(t), line = null, brandLine = null;
    /* A Samsung model number, typed or reported by the browser: SM-A546B → Galaxy A54 5G */
    var sm = t.match(/^(?:samsung )?sm[- ]?([a-z])(\d{3})/);
    if (sm) {
      var stem = sm[1].toUpperCase() + sm[2], nm = D.codes && D.codes[stem];
      if (!nm) return {family: "samsung", line: null, model: null, brand: null, verdict: "maybe"};
      var r = match(nm);
      r.code = "SM-" + stem;
      r.codeName = nm;
      return r;
    }
    var exact = byModel[mkey(input)];
    if (exact) {
      f = family(norm(exact.line.line));
      return {family: f, line: exact.line, model: exact, brand: null, verdict: exact.verdict || exact.line.verdict};
    }
    if (f === "apple") line = iphone(t);
    else if (f === "samsung") line = galaxy(t);
    else if (f === "google") line = pixel(t);
    else OTHER.some(function (o) { if (o[0].test(t)) { brandLine = o[1]; return true; } return false; });
    var l = line ? byLine[line] : null;
    return {family: f, line: l, model: null, brand: brandLine ? byLine[brandLine] : null, verdict: l ? l.verdict : "maybe"};
  }

  /* ---- "Check this phone": what the browser itself reports ------------- */
  var QUIET = {"": 1, k: 1, mobile: 1, tablet: 1, wv: 1, linux: 1, u: 1};
  /* Model token in an Android User-Agent: "(Linux; Android 13; SM-A546B Build/…)".
     Chrome and most Android browsers now send "K" there instead of the model. */
  function uaModel(ua) {
    var p = String(ua).match(/\(([^)]*)\)/);
    if (!p) return "";
    var parts = p[1].split(/;\s*/), i;
    for (i = 0; i < parts.length; i++) {
      if (/^android\b/i.test(parts[i])) {
        var m = (parts[i + 1] || "").replace(/\s+build\/.*$/i, "").trim();
        if (/^[a-z]{2}[-_][a-z]{2}$/i.test(m)) m = (parts[i + 2] || "").replace(/\s+build\/.*$/i, "").trim();
        return QUIET[m.toLowerCase()] ? "" : m;
      }
    }
    return "";
  }
  /* What to offer for a reported model. Samsung reports a model number
     (SM-A546B); Samsung's own shop pages pair the part after "SM-" with the
     phone's name (D.codes, sources on /methodology/). Pixels report their name. */
  function readModel(model) {
    var m = String(model || "").trim().replace(/^samsung[ -]/i, "").slice(0, 40);
    if (!m) return {kind: "none"};
    var sm = m.match(/^SM-([A-Z])(\d{3})/i);
    if (sm) {
      var stem = sm[1].toUpperCase() + sm[2], nm = D.codes[stem];
      return nm ? {kind: "match", code: m.toUpperCase(), name: nm, family: "samsung", via: "samsung"}
        : {kind: "unknown", code: m.toUpperCase(), family: "samsung"};
    }
    var r = match(m);
    if (r.line || r.brand) return {kind: "match", code: m, name: m, family: r.family, via: "name"};
    return {kind: "unknown", code: m, family: r.family};
  }
  function device(nav) {
    nav = nav || {};
    var ua = nav.userAgent || "", uad = nav.userAgentData;
    if (/\biPhone\b|\biPod\b/.test(ua)) return Promise.resolve({os: "ios"});
    var android = /\bAndroid\b/i.test(ua) || (uad && uad.platform === "Android");
    if (!android) return Promise.resolve({os: "other"});
    var fallback = {os: "android", model: uaModel(ua)};
    if (!uad || typeof uad.getHighEntropyValues !== "function") return Promise.resolve(fallback);
    return uad.getHighEntropyValues(["model"]).then(function (v) {
      var m = v && typeof v.model === "string" ? v.model.trim() : "";
      return m ? {os: "android", model: m} : fallback;
    }, function () { return fallback; });
  }

  if (typeof module === "object" && module.exports) {
    module.exports = {match: match, uaModel: uaModel, readModel: readModel, device: device, data: D};
    return;
  }

  /* ---- Page wiring ------------------------------------------------------- */
  var $ = function (id) { return document.getElementById(id); };
  var input = $("phone"), out = $("verdict"), steps = $("steps"), here = $("thisphone");
  if (!input || !out) return;
  var WORD = {yes: "Yes", maybe: "Check", no: "No"};
  var home = "other";  /* whose 30-second test to show before anything is typed */
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); }
  function stop(s) { s = String(s).trim(); return /[.?]$/.test(s) ? s : s + "."; }

  function render() {
    var q = input.value.trim();
    if (q.length < 2) {
      out.className = "sim idle"; out.removeAttribute("data-v");
      out.innerHTML = '<span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p>';
      steps.innerHTML = D.steps[home] || D.steps.other; return;
    }
    var m = match(q), html;
    if (m.line) {
      html = '<span class="word">' + WORD[m.verdict] + '</span><p class="line">Matched: ' +
        (m.code ? esc(m.codeName) + " (" + m.code + "…), " : "") + esc(m.model && m.model.verdict ? m.model.name : m.line.line) + '</p><p>' +
        (m.model && m.model.verdict ? D.reason["model_" + m.verdict] : m.line.reason ? esc(m.line.reason) : D.reason[m.verdict]) + '</p>';
      if (m.model && m.model.note) html += '<p class="mnote">' + esc(m.model.name) + ": " + esc(stop(m.model.note)) + "</p>";
      /* An exact model with its own page links that page; otherwise the line's page */
      if (m.model && m.model.url) html += '<p><a class="more" href="' + m.model.url + '">Full answer for ' + esc(m.model.name) + '</a></p>';
      else if (m.line.url) html += '<p><a class="more" href="' + m.line.url + '">Full answer for ' + esc(m.line.name) + '</a></p>';
    } else if (m.brand) {
      html = '<span class="word">Check</span><p class="line">' + esc(m.brand.name) + '</p><p>' + D.reason.brand + '</p>';
      if (m.brand.url) html += '<p><a class="more" href="' + m.brand.url + '">More on ' + esc(m.brand.name) + '</a></p>';
    } else if (m.family === "apple" && /\bse\b/.test(norm(q))) {
      html = '<span class="word">Check</span><p class="line">iPhone SE: which year?</p><p>' + D.reason.se + '</p>';
    } else {
      html = '<span class="word">Check</span><p class="line">Not on our list: “' + esc(q) + '”</p><p>' + D.reason.unknown + '</p>';
    }
    html += '<p class="meta">List checked ' + D.checked + '. <a href="/phones/">See every model</a></p>';
    out.className = "sim pop"; out.setAttribute("data-v", m.verdict); out.innerHTML = html;
    steps.innerHTML = D.steps[m.family] || D.steps.other;
  }
  var timer;
  input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(render, 120); });
  if (input.form) input.form.addEventListener("submit", function (ev) { ev.preventDefault(); clearTimeout(timer); render(); });
  document.querySelectorAll("[data-try]").forEach(function (b) {
    b.addEventListener("click", function () { input.value = b.getAttribute("data-try"); render(); input.focus(); });
  });
  var u = new URLSearchParams(location.search).get("phone");
  if (u) input.value = u.slice(0, 60);
  render();

  /* "Check this phone" panel, home page only */
  if (!here) return;
  function show(eyebrow, body, button) {
    here.innerHTML = '<div class="tp-t"><p class="tp-eye">' + eyebrow + '</p>' + body + '</div>' + (button || "");
    here.hidden = false;
  }
  var motion = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) ? "smooth" : "auto";
  function toTest() {
    var h = $("test");
    if (h && h.scrollIntoView) h.scrollIntoView({behavior: motion, block: "start"});
  }
  device(navigator).then(function (d) {
    if (d.os === "ios") {
      home = "apple";
      if (input.value.trim().length < 2) render();
      show("On an iPhone", '<p class="tp-txt">iPhones don’t tell websites which model they are, so the test below is the quickest way: <span class="path">Settings → General → About</span>, then look for <b>EID</b>.</p>',
        '<button type="button" class="tp-btn" data-tp="test">Show the iPhone test</button>');
    } else if (d.os === "android") {
      var r = readModel(d.model);
      if (r.family && r.family !== "other") home = r.family;
      if (input.value.trim().length < 2) render();
      if (r.kind === "match") {
        show("This phone", '<p class="tp-name">' + esc(r.name) + '</p><p class="tp-code">' +
          (r.via === "samsung" ? 'Model number <code>' + esc(r.code) + '</code> · <a href="' + D.how + '">how we read it</a>' : "As your browser reports it") + '</p>',
          '<button type="button" class="tp-btn" data-tp="check">Check this phone</button>');
      } else {
        show("On Android", '<p class="tp-txt">' + (r.kind === "unknown"
          ? 'Your browser reports model <code>' + esc(r.code) + '</code>, which isn’t on our list by that name. Type the phone’s name in the box below, or do the 30-second test.'
          : 'Your browser doesn’t share this phone’s model. Type its name in the box below, or do the 30-second test.') + '</p>',
          '<button type="button" class="tp-btn alt" data-tp="test">Show the 30-second test</button>');
      }
      var b = here.querySelector('[data-tp="check"]');
      if (b) b.addEventListener("click", function () { input.value = r.name; render(); if (out.scrollIntoView) out.scrollIntoView({behavior: motion, block: "nearest"}); });
    }
    var t = here.querySelector('[data-tp="test"]');
    if (t) t.addEventListener("click", toTest);
  });
})();
