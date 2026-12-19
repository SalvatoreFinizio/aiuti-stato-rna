"""Templating, number formatting and the HTML building blocks of the site.

Templates are plain HTML with two additions:
  <it>testo</it><en>text</en>   keep one language, drop the other
  {{ expression }}              a Python expression: numbers, figures, sections
Every figure on the site goes through the helpers below, so the markup that
site.css and charts.js expect is written in one place only.
"""
import html
import json
import re

NB = "\u00a0"                      # no-break space between a number and its unit


def esc(s):
    return html.escape(str(s), quote=True)


class Lang:
    """Text and numbers in one language: 1.234,5 in Italian, 1,234.5 in English."""

    def __init__(self, code):
        self.code, self.en = code, code == "en"

    def t(self, it, en):
        return en if self.en else it

    def num(self, x, d=0):
        s = f"{x:,.{d}f}"
        return s if self.en else s.translate(str.maketrans(",.", ".,"))

    def short(self, x, d=1):
        """One more decimal for values under 1, and <0,01 instead of 0,00."""
        if 0 < abs(x) < 0.005:
            return "<" + self.num(0.01, 2)
        return self.num(x, 2 if x and abs(x) < 1 else d)

    def mld(self, x, d=1):
        """€ billions, compact: 575,8 mld / €575.8bn."""
        return f"€{self.num(x, d)}bn" if self.en else f"{self.num(x, d)}{NB}mld"

    def bn(self, x, d=1):
        """€ billions in running text: 575,8 miliardi / €575.8 billion."""
        return f"€{self.num(x, d)}{NB}billion" if self.en else f"{self.num(x, d)}{NB}miliardi"

    def mln(self, x, d=1):
        """Plain millions (of things, not euro): 25,6 milioni / 25.6 million."""
        return f"{self.num(x, d)}{NB}" + ("million" if self.en else "milioni")

    def pct(self, x, d=0):
        return f"{self.num(x, d)}%"

    def il_pct(self, x, d=0, art="il"):
        """A share with the Italian article it needs: il 61%, l’11%, dell’84%, dello 0,5%. In English the share alone."""
        s = self.pct(x, d)
        if self.en:
            return s
        il, l, lo = {"il": ("il", "l’", "lo"), "del": ("del", "dell’", "dello")}[art.lower()]
        whole = s.rstrip("%").split(",")[0]
        out = f"{lo}{NB}{s}" if whole == "0" else l + s if whole in ("1", "11") or whole[0] == "8" else f"{il}{NB}{s}"
        return out[0].upper() + out[1:] if art[0].isupper() else out


WORDS = {"it": "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split(),
         "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()}


def word(n, code, cap=False):
    """Small numbers in words, for running text: 9 -> nove / nine."""
    w = WORDS[code][n] if 0 <= n <= 20 else str(n)
    return w[:1].upper() + w[1:] if cap else w


FALSE = []                         # sentences that the current data contradict


def claim(true, text):
    """Guards a sentence that states a fact in words ("oltre due terzi"). If new data make it false,
    the build writes nothing and lists the sentences to rewrite. Prints nothing on the page."""
    if not true and text not in FALSE:
        FALSE.append(text)
    return ""


def abbr(k, full):
    return f'<abbr title="{esc(full)}">{k}</abbr>'


# ── building blocks ──────────────────────────────────────────────────────────
class Blocks:
    """HTML helpers bound to a language. Colours are CSS variables from site.css."""

    def __init__(self, L):
        self.L = L

    def key(self, items):
        """Legend: [(colour, label) or (colour, label, bold value)]."""
        out = []
        for it in items:
            v = f"<b>{it[2]}</b> " if len(it) > 2 else ""
            out.append(f'<span><i style="background:{it[0]}"></i>{v}{esc(it[1])}</span>')
        return f'<div class="key">{"".join(out)}</div>'

    def ruler(self, total, parts, rest=None):
        """The whole register on one scale, with the page's theme marked on it.
        parts: [(colour, label, value)]; what is left stays empty track."""
        L = self.L
        ticks = "".join(
            f'<span class="{"odd" if (t // 100) % 2 else ""}" style="left:{t / total * 100:.3f}%">{t}</span>'
            for t in range(0, int(total * 0.94), 100))
        ticks += f'<span class="end">{L.mld(total)}</span>'
        segs = "".join(f'<i style="width:{v / total * 100:.3f}%;background:{c}"></i>' for c, _, v in parts)
        items = [(c, lab, L.mld(v)) for c, lab, v in parts]
        if rest:
            left = total - sum(v for _, _, v in parts)
            items.append(("var(--rest)", rest, L.mld(left)))
        alt = ", ".join(f"{lab} {L.mld(v)}" for _, lab, v in parts)
        return (f'<div class="ruler"><div class="ruler-ticks" aria-hidden="true">{ticks}</div>'
                f'<div class="bar" role="img" aria-label="{esc(alt)} {L.t("su", "of")} {L.mld(total)}">{segs}</div>'
                f'{self.key(items)}</div>')

    def rulers(self, total, parts):
        """Like ruler, with one track per theme: for themes that can overlap."""
        first = self.ruler(total, parts[:1])
        more = "".join(f'<div class="bar" style="margin-top:16px" role="img" aria-label="{esc(lab)} {self.L.mld(v)}"><i style="width:{v / total * 100:.3f}%;background:{c}"></i></div>'
                       f'{self.key([(c, lab, self.L.mld(v))])}' for c, lab, v in parts[1:])
        return first[:-6] + more + "</div>"

    def facts(self, rows):
        """Key numbers beside the text: [(label, value, small note)]."""
        out = []
        for r in rows:
            small = f"<small>{r[2]}</small>" if len(r) > 2 and r[2] else ""
            out.append(f"<div><dt>{r[0]}{small}</dt><dd>{r[1]}</dd></div>")
        return f'<dl class="facts">{"".join(out)}</dl>'

    def table(self, name, head, rows, cls=""):
        """Data table. Numbers are right-aligned and keep their full value in data-v for the CSV."""
        L = self.L

        def cell(v, d):
            if v is None:
                return '<td class="num"></td>'
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                s = L.num(v, 0 if isinstance(v, int) else d)
                raw = f"{v:.6g}" if isinstance(v, float) else v
                return f'<td class="num" data-v="{raw}">{s}</td>'
            return f"<td>{esc(v)}</td>"
        dec = [h[1] if isinstance(h, tuple) else 3 for h in head]
        names = [h[0] if isinstance(h, tuple) else h for h in head]
        numeric = [any(isinstance(r[i], (int, float)) for r in rows) for i in range(len(head))]
        th = "".join(f'<th{" class=num" if n else ""} scope=col>{esc(h)}</th>' for h, n in zip(names, numeric))
        tr = "".join("<tr>" + "".join(cell(v, d) for v, d in zip(r, dec)) + "</tr>" for r in rows)
        c = f' class="{cls}"' if cls else ""
        return f'<table{c} data-name="{esc(name)}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'

    def figure(self, id, title, body, sub="", key=None, note="", table=None, src="", wide=False, csv=None):
        """Title, chart, and a footer with the numbers behind it (table + CSV)."""
        L = self.L
        foot = ""
        if note:
            foot += f'<p class="note">{note}</p>'
        if table:
            foot += (f'<details class="data"><summary>{L.t("Dati", "Data")}</summary><div class="scroll">{self.table(csv or id, *table)}</div></details>'
                     f'<button class="csv" type="button">{L.t("Scarica CSV", "Download CSV")}</button>')
        if src:
            foot += f"<span>{src}</span>"
        head = f"<h3>{title}</h3>" + (f"<p>{sub}</p>" if sub else "") + (self.key(key) if key else "")
        foot = f'<div class="fig-foot">{foot}</div>' if foot else ""
        cls = "fig wide" if wide else "fig"
        return f'<figure class="{cls}" id="{id}"><div class="fig-head">{head}</div>{body}{foot}</figure>'

    def chart(self, kind, spec, h=None, hm=None, label="", cls="plot"):
        """Placeholder that charts.js turns into a chart of the given kind."""
        js = json.dumps(spec, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        style = f' style="--h:{h}px' + (f";--hm:{hm}px" if hm else "") + '"' if h else ""
        aria = f' role="img" aria-label="{esc(label)}"' if label else ""
        return f'<div class="{cls}" data-chart="{kind}"{style}{aria}><script type="application/json">{js}</script></div>'

    def ranked(self, rows, dec=1, unit="", series=None, share=None, lw=None, vw=None, head=None, head2=None):
        """Ruled list with a bar column. rows: dicts with l (name), v (value) and optionally
        c (bar colour), small (after the name), parts (stacked bar), tip (extra tooltip lines),
        n (a second number, shown in its own column; title it with head2).
        share=total adds a column with each row's share of that total."""
        L = self.L
        tot = share if isinstance(share, (int, float)) else None

        def fixed(v):                       # one number format down the whole column
            least = 10 ** -dec
            return "<" + L.num(least, dec) if 0 < v < least / 2 else L.num(v, dec)
        li = []
        for r in rows:
            small = f'<small>{esc(r["small"])}</small>' if r.get("small") else ""
            p = f'<span class="p">{L.pct(r["v"] / tot * 100) if r["v"] / tot >= .005 else "<1%"}</span>' if tot else f'<span class="p">{r["n"] if isinstance(r["n"], str) else L.num(r["n"])}</span>' if "n" in r else ""
            li.append(f'<li><span class="l" title="{esc(r["l"])}">{esc(r["l"])}{small}</span><span class="v">{fixed(r["v"])}</span>{p}</li>')
        spec = {"rows": [{k: r[k] for k in ("l", "v", "c", "parts", "tip") if r.get(k) is not None} for r in rows], "unit": unit, "dec": dec}
        if series:
            spec["series"] = [{"label": a, "c": c} for a, c in series]
        st = f"--rows:{len(rows)}" + (f";--lw:{lw}px" if lw else "") + (f";--vw:{vw}px" if vw else "")
        hd, two = "", bool(tot) or "n" in rows[0]
        if head:
            hd = f'<div class="rank-head"><span style="grid-column:3">{head}</span>' + (f"<span>{head2 or L.t('quota', 'share')}</span>" if two else "") + "</div>"
        return f'<div class="rank{" two" if two else ""}" style="{st}">{hd}<ol>{"".join(li)}</ol>{self.chart("ranked", spec, cls="rank-bars")}</div>'

    def strips(self, years, rows, dec=1, total=None, own=False, all=False):
        """Small multiples by year. rows: [(label, [values], colour?)]. all=True prints every visible value.
        Static fallback: names and totals."""
        L = self.L
        total = total or L.t("Totale", "Total")
        spec = {"years": years, "rows": [{"l": r[0], "v": [round(x, 4) for x in r[1]], **({"c": r[2]} if len(r) > 2 else {})} for r in rows], "dec": dec, "total": total, "own": own, "all": all}
        static = "".join(f'<div><span class="l">{esc(r[0])}</span><span class="s"></span><span class="v">{L.short(sum(r[1]), dec)}</span></div>' for r in rows)
        box = self.chart("strips", spec, cls="strips")
        return box[:-6] + f'<div class="strips-head"><span class="l"></span><span></span><span class="v">{total}</span></div>{static}</div>'


# ── templates ────────────────────────────────────────────────────────────────
def render(src, ns, L):
    keep, drop = ("en", "it") if L.en else ("it", "en")
    src = re.sub(rf"<{drop}>.*?</{drop}>", "", src, flags=re.S)
    src = re.sub(rf"</?{keep}>", "", src)

    # one scope, not globals plus locals: generator expressions only see globals
    scope = {**ns, "__builtins__": {"round": round, "sum": sum, "len": len, "int": int, "max": max, "min": min, "abs": abs, "sorted": sorted, "any": any, "all": all}}

    def ev(m):
        try:
            return str(eval(m.group(1), scope))
        except Exception as e:
            raise SystemExit(f"template error in {{{{ {m.group(1).strip()[:90]} }}}}: {type(e).__name__}: {e}")
    return re.sub(r"\{\{(.+?)\}\}", ev, src, flags=re.S)
