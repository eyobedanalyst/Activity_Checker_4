import re
import io
import pandas as pd
import streamlit as st

st.set_page_config(page_title="WWW Activity Evaluator", page_icon="🌐", layout="wide")

# ----------------------------------------------------------------------------
# MARKING SETUP
# Q[n] = (keywords, need, min_words, tip)
#   keywords  : regex stems. Each distinct one found = one idea covered.
#   need      : how many distinct ideas are needed for full credit
#   min_words : shorter answers lose half of that question's score
# Part 7 (the 6-step explanation) is marked separately.
# ----------------------------------------------------------------------------
Q = {
    # PART 1
    1: ([r"network", r"global|worldwide|world", r"connect", r"computers|devices", r"hardware|infrastructure|cables",
         r"internet is"], 2, 6, "Define the Internet (global network of connected computers/devices)"),
    2: ([r"web pages?|webpages?|websites?", r"information", r"hypertext|hyperlink|links?", r"access",
         r"internet", r"browser", r"documents|resources|files", r"service|system", r"berners"],
        2, 6, "Define the WWW (collection of web pages/information accessed through the Internet)"),
    3: ([r"infrastructure|hardware|network|cables", r"service|software|application|system",
         r"part of|subset|runs? on|built on|on top|uses? the internet", r"pages|websites|documents",
         r"protocol", r"browser", r"older|invented|1969|1989|1990"], 2, 10,
        "Give two differences between the Internet and the WWW"),
    4: ([r"not", r"\bno\b", r"differ", r"part of", r"subset", r"runs? on|built on|on top|uses? the internet",
         r"service", r"network"], 2, 8, "Say they are not the same and explain why"),
    # PART 2
    5: ([r"document", r"html", r"website", r"browser", r"text", r"images?|pictures?|videos?",
         r"display|shown|show", r"information|content", r"page"], 2, 5,
        "Explain what a web page is (HTML document with text/images displayed by a browser)"),
    6: ([r"open|opened", r"new page|another page|different page|other page", r"address|url",
         r"chang", r"navigat|moved|went|took|redirect|loaded"], 2, 5,
        "Explain what happened when the hyperlink was clicked"),
    7: ([r"link|connect", r"navigat|move|jump|go to|go from", r"pages", r"access|find|reach",
         r"related|other|another"], 2, 6, "Explain the purpose of hyperlinks"),
    8: ([r"uniform resource locator", r"address", r"web", r"locat", r"website|page|resource"], 2, 3,
        "Define a URL (Uniform Resource Locator / web address)"),
    9: ([r"https?://\S+|www\.\S+"], 1, 1, "Copy one URL visited (e.g. https://www.wikipedia.org/)"),
    10: ([r"[a-z0-9-]+\.(?:org|com|net|edu|gov|int|et|io)\b"], 1, 1,
         "Identify the domain name (e.g. wikipedia.org)"),
    11: ([r"different page|new page|another page|other page|different article", r"location|destination|address",
          r"link", r"points?|leads?|goes|directs?|takes", r"url", r"resource|article|page"], 2, 6,
         "Explain why the address changed (link leads to a different page/URL)"),
    # PART 3
    12: ([r"request", r"browser", r"computer|device|user", r"service|ask|asks", r"your computer", r"receive|use"],
         2, 5, "Define a client and identify 'Your computer' as the client"),
    13: ([r"stores?|hosts?|hosting", r"serves?|sends?|deliver|respond|provide", r"website|web page|files|content",
          r"computer", r"request", r"isp\.com"], 2, 5,
         "Define a web server and identify it in the simulation"),
    14: ([r"ip address|address", r"assigned|given|received|got|obtain|gets", r"dhcp", r"repl(?:y|ied)|response",
          r"request|packet|message", r"network"], 2, 6, "Describe the DHCP request/reply and the address received"),
    15: ([r"domain", r"ip", r"translat|convert|resolv|look\s?up|find|match|turn", r"name", r"address"],
         2, 5, "Explain DNS (turns the domain name into an IP address)"),
    16: ([r"request", r"dns|ip", r"server", r"web ?page|page", r"appear|display|load|shown|show",
          r"response|sent back|reply", r"html", r"200"], 2, 8, "Describe what happened after typing isp.com"),
    17: ([r"router", r"dns", r"isp", r"internet|network", r"server", r"packet", r"switch", r"computer|browser",
          r"request"], 3, 12, "Describe the journey (computer, router, ISP/Internet, DNS, web server)"),
    18: ([r"html", r"web ?page|page", r"response", r"content|files|data", r"200", r"css|images?|text"], 2, 4,
         "Say the server sent back the web page / HTML"),
    19: ([r"success|successful|\bok\b|found|worked|fine|correct", r"request", r"status", r"load|receive|return|sent",
          r"did not see|didn'?t see|not seen|did not load"], 2, 4,
         "Explain 'HTTP 200 OK' (request successful) or say it was not seen"),
    # PART 4
    20: ([r"ask|asks|sent|send|message", r"client|browser", r"server", r"resource|page|data|information|file",
          r"get", r"request"], 2, 6, "Define an HTTP request (client asks the server for a resource)"),
    21: ([r"server", r"send|sent|reply|return|respond|answer", r"client|browser",
          r"content|page|data|status|html|file", r"message"], 2, 6,
         "Define an HTTP response (server's reply to the client)"),
    22: ([r"browser|client"], 1, 1, "Browser/client sends the request"),
    23: ([r"server"], 1, 1, "Server sends the response"),
    24: ([r"retriev", r"fetch", r"request", r"ask", r"obtain", r"receive", r"read", r"get|give|download|open"],
         1, 3, "GET means asking/retrieving a resource from the server"),
    25: ([r"success|successful|\bok\b|found|worked|fine|good", r"request", r"page|content|data", r"status",
          r"receive|load|deliver|return|found"], 2, 5, "200 OK means the request succeeded"),
    # PART 5
    26: ([r"hyper\s?text markup language"], 1, 3, "HyperText Markup Language"),
    27: ([r"web ?pages?|page|website", r"structur", r"content|text", r"markup|display",
          r"create|build|design|layout|make", r"browser", r"headings?|paragraphs?|images?|links?"], 2, 5,
         "Explain HTML's use (structure and content of web pages)"),
    28: ([r"h1"], 1, 1, "Heading tags: <h1> and </h1>"),
    29: ([r"p>", r"p tag", r"<\s*p"], 1, 1, "Paragraph tags: <p> and </p>"),
    30: ([r"heading|appeared|displayed|changed|updated|show|shown|result|output|render|new",
          r"page|text|sentence|group name|paragraph"], 2, 5, "Explain the output after clicking Run"),
    31: ([r"html", r"document", r"browser", r"display|render|interpret|read|convert|show", r"code|tags?",
          r"text|file"], 2, 8, "Explain why a web page is an HTML document shown by a browser"),
    # PART 6
    32: ([r"hyper\s?text transfer protocol"], 1, 3, "HyperText Transfer Protocol"),
    33: ([r"hyper\s?text transfer protocol secure|http\s*secure|hypertext transfer protocol s"], 1, 3,
         "HyperText Transfer Protocol Secure"),
    34: ([r"encrypt", r"secure|safe|protect", r"privacy|private", r"hackers?|intercept|steal|eavesdrop",
          r"password|data|information", r"trust", r"ssl|tls|certificate"], 1, 5,
         "Give one reason HTTPS is important (encryption/security/privacy)"),
    35: ([r"padlock|lock", r"https", r"secure|certificate|connection"], 1, 1,
         "Padlock/lock icon or 'https' at the start of the address"),
}

PARTS = {
    "1": ("Internet and World Wide Web", [1, 2, 3, 4], 1.0),
    "2": ("Web pages, hyperlinks and URLs", [5, 6, 7, 8, 9, 10, 11], 1.5),
    "3": ("Simulating how a web page travels", [12, 13, 14, 15, 16, 17, 18, 19], 2.0),
    "4": ("HTTP request and response", [20, 21, 22, 23, 24, 25], 1.5),
    "5": ("Change HTML and see the page change", [26, 27, 28, 29, 30, 31], 2.0),
    "6": ("HTTP and HTTPS", [32, 33, 34, 35], 1.0),
    "7": ("Explain how the WWW works", [], 1.0),
}

PART7_WORDS = [("URL", r"\burl\b"), ("browser", r"browser"), ("client", r"client"), ("DNS", r"\bdns\b"),
               ("request", r"request"), ("Internet", r"internet"), ("web server", r"web\s?server"),
               ("response", r"response"), ("HTML", r"\bhtml\b"), ("web page", r"web\s?page")]

# ----------------------------------------------------------------------------
# AI-USE DETECTION (heuristic)
# ----------------------------------------------------------------------------
AI_STRONG = [
    "as an ai", "language model", "chatgpt", "gpt-4", "gpt4", "openai", "copilot", "gemini",
    "claude", "bard", "i hope this helps", "i cannot", "i can't browse", "i don't have access",
    "i do not have access", "here is a", "here's a", "certainly!", "sure!", "great question",
    "as of my last", "knowledge cutoff", "generated by", "ai-generated",
]
AI_SOFT = [
    "delve", "tapestry", "furthermore", "moreover", "in conclusion", "it is important to note",
    "it's important to note", "plays a crucial role", "plays a pivotal role", "ever-evolving",
    "seamless", "robust", "leverage", "paramount", "multifaceted", "underscore",
    "in today's digital age", "digital landscape", "foster", "pivotal", "comprehensive overview",
    "in summary", "ensuring that", "crucial", "intricate", "testament", "navigate the",
    "realm of", "cornerstone", "bolster", "safeguard", "empower", "revolutioniz",
]


def detect_ai(text: str):
    low = text.lower()
    evidence = []
    strong = [p for p in AI_STRONG if p in low]
    soft = [p for p in AI_SOFT if p in low]
    md = len(re.findall(r"(?m)^\s*(?:#{1,6}\s|---+\s*$|\d+\.\s\*\*)", text)) + len(re.findall(r"\*\*[^*]+\*\*", text))
    dashes = text.count("—")
    emoji = len(re.findall(r"[✅❌🔒🌐🔥🚀💡📌]", text))

    if strong:
        evidence.append(f"Direct AI-related phrases found: {', '.join(strong)}")
    if len(soft) >= 4:
        evidence.append(f"Many AI-typical words/phrases ({len(soft)}): {', '.join(soft[:10])}")
    if md >= 4:
        evidence.append(f"Chatbot-style Markdown formatting (headings/bold) used {md} times")
    if dashes >= 4:
        evidence.append(f"Frequent em dashes ({dashes}) typical of AI text")
    if emoji >= 3:
        evidence.append("Chatbot-style emoji bullets/symbols")
    flagged = bool(strong) or len(evidence) >= 2 or len(soft) >= 6
    if flagged and not evidence:
        evidence.append(f"AI-typical vocabulary: {', '.join(soft[:10])}")
    return flagged, evidence


# ----------------------------------------------------------------------------
# PARSING + MARKING
# ----------------------------------------------------------------------------
NUM = re.compile(r"(?m)^[ \t]*(?:q(?:uestion)?\.?\s*)?(\d{1,2})\s*[\.\):\-]\s*")
LAST_Q = 35


def decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse(text: str):
    """Returns header, answers {n: text}, part7_text, found_numbers(bool)."""
    part7, main = "", text
    h = re.search(r"(?im)^[ \t#*=\-]*part\s*7\b.*$", text)
    if h:
        main, part7 = text[: h.start()], text[h.end():]
    else:  # numbering restarts at 1 after question 30+ => Part 7 steps
        cur = 0
        for m in NUM.finditer(text):
            n = int(m.group(1))
            if n == 1 and cur >= 30:
                main, part7 = text[: m.start()], text[m.start():]
                break
            if cur < n <= LAST_Q and n - cur <= 3:
                cur = n

    marks, cur = [], 0
    for m in NUM.finditer(main):
        n = int(m.group(1))
        if cur < n <= LAST_Q and n - cur <= 3:
            marks.append((n, m.start(), m.end()))
            cur = n
    answers = {}
    header = main[: marks[0][1]] if marks else ""
    for i, (n, _, end) in enumerate(marks):
        stop = marks[i + 1][1] if i + 1 < len(marks) else len(main)
        answers[n] = answers.get(n, "") + main[end:stop]
    return header, answers, part7, bool(marks)


def grade_question(n, ans):
    words = len(ans.split())
    if words == 0:
        return 0.0, [], "No answer found."
    keys, need, min_words, tip = Q[n]
    low = ans.lower()
    hits = [k for k in keys if re.search(r"\b" + k, low)]
    score = min(len(hits) / need, 1)
    note = ""
    if words < min_words:
        score *= 0.5
        note = f" The answer is too short ({words} words, at least {min_words} expected), so the score is halved."
    reason = f"{min(len(hits), need)} of {need} expected ideas found. Expected: {tip}.{note}"
    return round(score, 2), hits, reason


def grade_part7(part7: str, whole_text: str):
    if not part7.strip():
        return 0.0, "No Part 7 explanation found (no 'Part 7' heading or restarted numbering 1-6)."
    low = part7.lower()
    steps = len(re.findall(r"(?m)^\s*\d+\s*[\.\):\-]\s*\S", part7))
    found = [name for name, p in PART7_WORDS if re.search(p, low)]
    missing = [name for name, p in PART7_WORDS if not re.search(p, low)]
    score = 0.5 * min(steps / 6, 1) + 0.5 * (len(found) / len(PART7_WORDS))
    reason = (f"{steps} numbered steps found (6 required). {len(found)} of 10 required words used."
              + (f" Missing words: {', '.join(missing)}." if missing else ""))
    return round(score, 2), reason


def evaluate(text):
    header, answers, part7, found = parse(text)
    whole = not found
    qres = {}
    for n in Q:
        ans = text if whole else answers.get(n, "")
        qres[n] = grade_question(n, ans)
    p7_score, p7_reason = grade_part7(part7, text)

    parts = []
    for key, (title, qs, max_m) in PARTS.items():
        if key == "7":
            avg, mark = p7_score, round(p7_score * max_m * 4) / 4
        else:
            avg = sum(qres[n][0] for n in qs) / len(qs)
            mark = round(avg * max_m * 4) / 4
        parts.append({"key": key, "title": title, "qs": qs, "max": max_m, "mark": mark, "avg": avg})
    names_ok = len(header.split()) >= 3 if found else None
    return parts, qres, p7_reason, names_ok, whole


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
st.title("🌐 Grade 11 Web Design & Development")
st.subheader("Practical Lab Activity: Introduction to the World Wide Web — Auto Evaluator")

with st.expander("📋 Marking rules", expanded=False):
    st.markdown(
        """
- Total: **10 marks** → Part 1 (1), Part 2 (1.5), Part 3 (2), Part 4 (1.5), Part 5 (2), Part 6 (1), Part 7 (1).
- Each part's mark is the average of its questions' scores, scaled to the part's marks.
- **Part 7** is marked on having **6+ numbered steps** and using all 10 required words
  (URL, browser, client, DNS, request, Internet, web server, response, HTML, web page).
- If **AI-related content** is detected, **2 marks are deducted** from the total (minimum 0).
- This activity has no image questions. Simulator observations cannot be verified by the app, so the teacher
  may ask a group member to explain what they observed.
- Students should number answers `1.` to `35.` and put Part 7 under a heading `PART 7` (steps `1.`–`6.`).
        """
    )

col1, col2 = st.columns([1, 2])
with col1:
    group = st.text_input("Group name (optional)")
with col2:
    files = st.file_uploader("Upload work as .txt file(s)", type=["txt"], accept_multiple_files=True)

if files:
    summary = []
    for f in files:
        text = decode(f.read())
        st.markdown("---")
        st.header(f"📄 {f.name}" + (f"  —  {group}" if group and len(files) == 1 else ""))

        if len(text.split()) < 50:
            st.error("The file is almost empty. Nothing to evaluate. Please upload the full answers.")
            summary.append({"File": f.name, "Group": group, "Total before deduction /10": 0,
                            "AI flagged": "No", "AI deduction": 0, "Final /10": 0, "Note": "File too short"})
            continue

        parts, qres, p7_reason, names_ok, whole = evaluate(text)
        raw_total = sum(p["mark"] for p in parts)
        flagged, evidence = detect_ai(text)
        deduction = 2 if flagged else 0
        final = max(0.0, raw_total - deduction)

        c1, c2, c3 = st.columns(3)
        c1.metric("Marks before deduction", f"{raw_total:.2f} / 10")
        c2.metric("AI deduction", f"-{deduction}")
        c3.metric("Final mark", f"{final:.2f} / 10")

        if flagged:
            st.error("⚠️ AI-related content detected: 2 marks deducted.")
            for e in evidence:
                st.write(f"- {e}")
            st.caption("This is a heuristic check, not proof. The teacher should review before confirming.")
        else:
            st.success("✅ No AI-related content detected.")

        if whole:
            st.warning("No numbered answers (1., 2., 3. ...) were found, so the whole file was searched for every "
                       "question. Marks may be less accurate.")
        if names_ok is False:
            st.warning("Group name, class and members' names were not found at the top of the file "
                       "(teacher to confirm).")

        st.subheader("Evaluation per part (with reasons)")
        row = {"File": f.name, "Group": group}
        for p in parts:
            ratio = p["mark"] / p["max"]
            icon = "🟢" if ratio >= 0.85 else ("🟡" if p["mark"] > 0 else "🔴")
            with st.expander(f"{icon} Part {p['key']}: {p['title']}  —  {p['mark']:.2f} / {p['max']}",
                             expanded=True):
                if p["key"] == "7":
                    st.write(p_reason := p7_reason)
                else:
                    for n in p["qs"]:
                        score, hits, reason = qres[n]
                        q_icon = "✅" if score >= 0.99 else ("🟡" if score > 0 else "❌")
                        shown = f" (found: {', '.join(h[:25] for h in hits[:5])})" if hits else ""
                        st.write(f"{q_icon} **Q{n}** — {score * 100:.0f}%. {reason}{shown}")
                st.info(f"Reason: this part scored {p['avg'] * 100:.0f}%, so the mark is "
                        f"{p['mark']:.2f}/{p['max']}.")
            row[f"Part {p['key']}"] = p["mark"]

        row.update({
            "Total before deduction /10": raw_total,
            "AI flagged": "Yes" if flagged else "No",
            "AI deduction": deduction,
            "Final /10": final,
            "AI evidence": " | ".join(evidence),
        })
        summary.append(row)

    if summary:
        st.markdown("---")
        st.header("📊 Summary")
        df = pd.DataFrame(summary)
        st.dataframe(df, use_container_width=True)
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        st.download_button("⬇️ Download results (CSV)", buf.getvalue(),
                           file_name="evaluation_results.csv", mime="text/csv")
else:
    st.info("Upload one or more .txt files to start the evaluation.")