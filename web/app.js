"use strict";
const $ = (id) => document.getElementById(id);

const UI = {
  en: {
    title1: "Got a strange message?", title2: "Check it first.",
    lead: "Paste an SMS, WhatsApp message or call script. See if it looks like a scam, why, and what to do next.",
    label: "Message to check", hint: "Paste the message here…",
    try: "Try:", kyc: "Fake KYC", arrest: "Digital arrest call", bank: "Real-style bank alert",
    go: "Check", busy: "Checking…", empty: "Paste a message first.",
    failed: "Could not check. Make sure the app is still running on this computer, then try again.",
    scam: "Scam", suspicious: "Suspicious", safe: "Safe", type: "Type: ", risk: "risk score",
    next: "What to do now", why: "Why", message: "Your message", flags: "Red flags found", noticed: "Things we noticed",
    flagHint: "The numbers match the highlighted words in your message. Tap one to jump to it.",
    strong: "Strong sign", medium: "Medium sign", small: "Small sign",
    real: "Can a real message have this?", check: "How to check", learn: "Could it be real? What to do", words: "Found:", seeAll: "See what all red flags mean",
    guideTitle: "What each red flag means", guideText: "One small sign does not prove a scam. Several signs together, or one strong sign, mean you should stop and check.",
    g_strong: "Strong signs", g_medium: "Medium signs", g_small: "Small signs",
    note: "Your message stays on this computer. It is not saved. This tool can make mistakes, so check with your bank or family when money is involved.",
    typesTitle: "Scam types it knows",
    t_kyc: "KYC", t_otp: "OTP / card", t_job: "Job", t_lottery: "Lottery", t_delivery: "Delivery", t_arrest: "Digital arrest", t_loan: "Loan", t_bill: "Bill",
    fact1: "It shows you why,", fact2: "right on this computer.",
    factText: "Clear red-flag rules and a small classifier we trained ourselves check each message together. When they disagree, it usually says Suspicious instead of guessing.",
    s1: "messages in our dataset, many of them synthetic", s2: "red flags it looks for", s3: "languages: English, Hindi and Hinglish", s4: "messages saved",
    foot: "Lost money to an online scam? Call 1930 or report it on cybercrime.gov.in.",
  },
  hi: {
    title1: "अजीब मैसेज आया?", title2: "पहले जाँचें।",
    lead: "SMS, WhatsApp मैसेज या कॉल की बातें पेस्ट करें। जानें कि यह ठगी लगती है या नहीं, क्यों, और अब क्या करें।",
    label: "जाँचने वाला मैसेज", hint: "मैसेज यहाँ पेस्ट करें…",
    try: "उदाहरण:", kyc: "नकली KYC", arrest: "डिजिटल अरेस्ट कॉल", bank: "असली जैसा बैंक अलर्ट",
    go: "जाँचें", busy: "जाँच हो रही है…", empty: "पहले कोई मैसेज पेस्ट करें।",
    failed: "जाँच नहीं हो पाई। देखें कि ऐप इस कंप्यूटर पर चल रहा है, फिर दोबारा कोशिश करें।",
    scam: "ठगी", suspicious: "संदिग्ध", safe: "सुरक्षित", type: "प्रकार: ", risk: "जोखिम स्कोर",
    next: "अभी क्या करें", why: "क्यों", message: "आपका मैसेज", flags: "मिले हुए खतरे के संकेत", noticed: "हमने क्या देखा",
    flagHint: "ये नंबर आपके मैसेज के रंगे हुए शब्दों से मिलते हैं। किसी नंबर को दबाकर उस पर जाएँ।",
    strong: "बड़ा संकेत", medium: "मध्यम संकेत", small: "छोटा संकेत",
    real: "क्या असली मैसेज में भी ऐसा होता है?", check: "कैसे जाँचें", learn: "क्या यह असली हो सकता है? क्या करें", words: "मिला:", seeAll: "सभी संकेतों का मतलब देखें",
    guideTitle: "हर संकेत का मतलब", guideText: "एक छोटे संकेत से ठगी साबित नहीं होती। कई संकेत साथ हों, या एक बड़ा संकेत हो, तो रुककर जाँचें।",
    g_strong: "बड़े संकेत", g_medium: "मध्यम संकेत", g_small: "छोटे संकेत",
    note: "आपका मैसेज इसी कंप्यूटर पर रहता है और सेव नहीं होता। इस टूल से गलती हो सकती है, इसलिए पैसों की बात हो तो बैंक या परिवार से पूछें।",
    typesTitle: "ठगी के प्रकार",
    t_kyc: "KYC", t_otp: "OTP / कार्ड", t_job: "नौकरी", t_lottery: "लॉटरी", t_delivery: "डिलीवरी", t_arrest: "डिजिटल अरेस्ट", t_loan: "लोन", t_bill: "बिल",
    fact1: "यह वजह भी बताता है,", fact2: "इसी कंप्यूटर पर।",
    factText: "खतरे के साफ़ नियम और हमारा खुद ट्रेन किया छोटा क्लासिफ़ायर मिलकर हर मैसेज जाँचते हैं। दोनों सहमत न हों तो यह अंदाज़ा लगाने की जगह अक्सर \"संदिग्ध\" बताता है।",
    s1: "मैसेज हमारे डेटा में, इनमें से कई बनावटी", s2: "खतरे के संकेत यह खोजता है", s3: "भाषाएँ: अंग्रेज़ी, हिंदी और हिंग्लिश", s4: "मैसेज सेव होते हैं",
    foot: "ऑनलाइन ठगी में पैसे गए? 1930 पर कॉल करें या cybercrime.gov.in पर शिकायत करें।",
  },
};

// Written for this demo. None of these is a real person's message.
const EXAMPLES = {
  kyc: "Dear customer, your SBI account will be blocked today. Update your KYC immediately: http://sbi-kyc-update.xyz/login",
  arrest: "नमस्ते, मैं सीबीआई से बोल रहा हूँ। आपके आधार पर मनी लॉन्ड्रिंग का केस दर्ज है। आप डिजिटल अरेस्ट में हैं। वीडियो कॉल पर बने रहिए और किसी को मत बताइए। जांच के लिए तुरंत ₹50,000 ट्रांसफर करें।",
  bank: "Rs 2,500.00 debited from A/c XX4821 on 21-12-26 to BIG BAZAAR via UPI. Not you? Call the number on your card. Never share your OTP or PIN.",
};

let lang = "en";
let guide = []; // meaning of every red flag, loaded once from this computer
let last = null; // { text, card }: kept in this tab only, gone on reload

function draw() {
  const t = UI[lang];
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = t[e.dataset.t]; });
  document.querySelectorAll("[data-example]").forEach((e) => { e.textContent = t[e.dataset.example]; });
  document.querySelectorAll("[data-lang]").forEach((e) => e.setAttribute("aria-pressed", String(e.dataset.lang === lang)));
  if (!$("go").disabled) $("gotext").textContent = t.go;
  $("text").placeholder = t.hint;
  $("error").hidden = true;
  drawGuide();
  if (last) drawCard(last.text, last.card);
}

function make(tag, className, ...inside) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  e.append(...inside);
  return e;
}

// Three bars and a word, so the strength never depends on colour alone.
function strength(level) {
  const bars = make("i", "", make("b"), make("b"), make("b"));
  bars.setAttribute("aria-hidden", "true");
  return make("span", "level", bars, UI[lang][level]);
}

function facts(id) {
  const t = UI[lang], g = guide.find((x) => x.id === id);
  return g ? [make("p", "", make("b", "", t.real), g.real[lang]), make("p", "", make("b", "", t.check), g.check[lang])] : [];
}

function drawGuide() {
  const open = new Set([...document.querySelectorAll("#guidelist details[open]")].map((d) => d.dataset.id));
  $("guide").hidden = !guide.length;
  $("guidelist").replaceChildren(...["strong", "medium", "small"].map((level) => {
    const items = guide.filter((g) => g.level === level).map((g) => {
      const d = make("details", "", make("summary", "", g.label[lang]), make("div", "facts-text", make("p", "", g.why[lang]), ...facts(g.id)));
      d.dataset.id = g.id;
      d.open = open.has(g.id);
      return d;
    });
    const head = make("h3", "", strength(level));
    head.querySelector(".level").lastChild.textContent = UI[lang]["g_" + level];
    const box = make("div", "group", head, make("div", "grid", make("div", "", ...items.slice(0, Math.ceil(items.length / 2))), make("div", "", ...items.slice(Math.ceil(items.length / 2)))));
    box.dataset.level = level;
    return box;
  }));
}

function jump(target) {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  target.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "center" });
  target.focus({ preventScroll: true });
  target.classList.remove("flash");
  void target.offsetWidth; // restart the flash
  target.classList.add("flash");
}

function drawCard(text, card) {
  const t = UI[lang];
  $("card").dataset.verdict = card.verdict;
  $("verdict").textContent = { scam: "✕ ", suspicious: "! ", safe: "✓ " }[card.verdict] + t[card.verdict];
  $("type").textContent = card.scam_type_label ? t.type + card.scam_type_label[lang] : "";
  $("score").textContent = card.score;
  $("fill").style.width = card.score + "%";
  $("step").textContent = card.next_step[lang];
  $("help").textContent = card.help ? card.help[lang] : "";
  $("reason").textContent = card.reason[lang];

  // Positions count whole characters, so split the text the same way (emoji = 1).
  const chars = Array.from(text);
  const lit = new Array(chars.length).fill(-1);
  // Flags come strongest first. Fill backwards, so the strongest one wins where two overlap.
  for (let n = card.flags.length - 1; n >= 0; n--) card.flags[n].spans.forEach(([a, b]) => lit.fill(n, a, b));
  $("shown").replaceChildren();
  for (let i = 0; i < chars.length;) {
    let j = i;
    while (j < chars.length && lit[j] === lit[i]) j++;
    const part = chars.slice(i, j).join("");
    if (lit[i] >= 0) {
      const n = lit[i], m = make("mark", "", part);
      m.dataset.level = card.flags[n].level;
      m.dataset.n = n + 1;
      m.tabIndex = 0;
      m.setAttribute("role", "button");
      m.setAttribute("aria-label", `${part} (${n + 1}: ${card.flags[n].label[lang]})`);
      const go = () => { const li = $("flags").children[n]; li.querySelector("details").open = true; jump(li); };
      m.addEventListener("click", go);
      m.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
      $("shown").append(m);
    } else $("shown").append(part);
    i = j;
  }

  $("flagbox").hidden = !card.flags.length;
  $("flagtitle").textContent = `${card.verdict === "safe" ? t.noticed : t.flags} (${card.flags.length})`;
  $("flags").replaceChildren(...card.flags.map((f, n) => {
    const found = [...new Set(f.spans.map(([a, b]) => chars.slice(a, b).join("").replace(/\s+/g, " ")))].slice(0, 3)
      .map((w) => make("q", "", Array.from(w).length > 60 ? Array.from(w).slice(0, 60).join("") + "…" : w));
    const num = make("button", "num", String(n + 1));
    num.type = "button";
    num.setAttribute("aria-label", `${t.message}: ${n + 1}`);
    num.addEventListener("click", () => {
      const m = document.querySelector(`#shown mark[data-n="${n + 1}"]`);
      if (m) jump(m);
    });
    const more = make("details", "", make("summary", "", t.learn), make("div", "facts-text", ...facts(f.id)));
    more.open = n === 0;
    const li = make("li", "", num, make("div", "", make("div", "head", make("h4", "", f.label[lang]), strength(f.level)),
      make("p", "found", t.words + " ", ...found), make("p", "", f.why[lang]), ...(facts(f.id).length ? [more] : [])));
    li.dataset.level = f.level;
    li.tabIndex = -1;
    return li;
  }));
  $("card").hidden = false;
}

function fail(key) {
  $("card").hidden = true;
  last = null;
  $("error").textContent = UI[lang][key];
  $("error").hidden = false;
}

async function check() {
  const text = $("text").value;
  if ($("go").disabled) return;
  if (!text.trim()) { fail("empty"); $("text").focus(); return; }
  $("error").hidden = true;
  $("go").disabled = true;
  $("gotext").textContent = UI[lang].busy;
  try {
    const r = await fetch("/check", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }),
    });
    if (!r.ok) throw new Error("bad status");
    last = { text, card: await r.json() };
    drawCard(last.text, last.card);
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("card").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  } catch { fail("failed"); }
  $("go").disabled = false;
  $("gotext").textContent = UI[lang].go;
}

$("form").addEventListener("submit", (e) => { e.preventDefault(); check(); });
document.querySelectorAll("[data-example]").forEach((b) => b.addEventListener("click", () => {
  $("text").value = EXAMPLES[b.dataset.example];
  check();
}));
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; draw(); }));
$("text").value = "";
draw();
fetch("/flags").then((r) => (r.ok ? r.json() : [])).then((g) => { guide = g; draw(); }).catch(() => {});
