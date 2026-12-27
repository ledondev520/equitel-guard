"""Static checks for predictable regressions. Not an accessibility certification."""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from equitel.cards import NOTICE

WEB = Path(__file__).resolve().parents[1] / "web"
HTML = (WEB / "index.html").read_text(encoding="utf-8")
CSS = (WEB / "style.css").read_text(encoding="utf-8")
JS = (WEB / "app.js").read_text(encoding="utf-8")


class DOM(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.feed(HTML)

    def handle_starttag(self, tag, attrs):
        self.items.append((tag,dict(attrs)))

    def attrs(self,tag):
        return [a for t,a in self.items if t == tag]


def luminance(colour):
    values = (int(colour[i:i+2],16)/255 for i in (1,3,5))
    values = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(x*y for x,y in zip(values,(.2126,.7152,.0722)))


def ratio(one,two):
    lo,hi = sorted([luminance(one),luminance(two)])
    return (hi+.05)/(lo+.05)


def palettes():
    for selector in (":root",":root.contrast"):
        body = CSS.split(selector+"{",1)[1].split("}")[0]
        yield dict(re.findall(r"--([a-z]+):(#[a-f0-9]{6})",body))


class PageChecks(unittest.TestCase):
    dom = DOM()

    def test_landmarks_language_and_skip(self):
        self.assertEqual(self.dom.attrs("html")[0]["lang"],"en")
        self.assertEqual(len(self.dom.attrs("main")),1)
        self.assertIn('href="#lab"',HTML)
        self.assertIn(NOTICE,HTML)
        self.assertIn('id="lab" tabindex="-1"',HTML)
        self.assertEqual(len(self.dom.attrs("h1")),1)

    def test_ids_and_references(self):
        ids = [a["id"] for _,a in self.dom.items if "id" in a]
        self.assertEqual(len(ids),len(set(ids)))
        for _,a in self.dom.items:
            for key in ("for","aria-labelledby","aria-describedby"):
                for target in a.get(key,"").split():
                    self.assertIn(target,ids)

    def test_labels_and_toggle_state(self):
        for select in self.dom.attrs("select"):
            self.assertIn(select["id"],[a.get("for") for a in self.dom.attrs("label")])
        self.assertIn('make("label")',JS)
        self.assertIn("node.append(box,label)",JS)
        self.assertIn("fieldset",HTML)
        self.assertIn("<legend>",HTML)
        self.assertEqual(sum(a.get("aria-pressed")=="false" for a in self.dom.attrs("button")),3)
        self.assertIn('setAttribute("aria-pressed"',JS)
        for _,text in re.findall(r"<button([^>]*)>(.*?)</button>", HTML, re.S):
            self.assertTrue(re.sub("<[^>]+>","",text).strip())

    def test_live_status_and_error(self):
        self.assertTrue(any(a.get("role")=="status" and a.get("aria-live")=="polite"
                            and a.get("aria-atomic")=="true" for _,a in self.dom.items))
        self.assertIn('role="alert"',HTML)
        self.assertIn('setAttribute("aria-busy","false")',JS)

    def test_keyboard_and_target_size(self):
        self.assertNotRegex(HTML,r'tabindex="[1-9]')
        self.assertIn(":focus-visible",CSS)
        self.assertIn("outline:3px solid var(--focus)",CSS)
        self.assertIn("button,select,.choice,summary,.skip{min-height:46px;min-width:46px",CSS)
        self.assertIn("touch-action:manipulation",CSS)
        self.assertIn("font-size:max(1rem,16px)!important",CSS)
        self.assertNotIn("user-scalable",HTML)

    def test_no_animation_or_automatic_speech(self):
        self.assertIn("prefers-reduced-motion:reduce",CSS)
        self.assertNotIn("@keyframes",CSS)
        self.assertNotIn("setInterval(",JS)
        self.assertIn("v.localService",JS)
        self.assertIn("speechSynthesis.cancel()",JS)
        self.assertEqual(JS.count(".speak("),1)
        self.assertIn('$("read").onclick = speak',JS)

    def test_contrast_normal_and_high(self):
        for theme in palettes():
            for bg in ("paper","mint","canvas","cream"):
                for fg in ("ink","muted","green","rust"):
                    self.assertGreaterEqual(ratio(theme[fg],theme[bg]),4.5,(fg,bg))
                for fg in ("control","focus","teal"):
                    self.assertGreaterEqual(ratio(theme[fg],theme[bg]),3,(fg,bg))
            self.assertGreaterEqual(ratio(theme["on"],theme["green"]),4.5)

    def test_external_dependencies_absent(self):
        self.assertNotRegex(HTML,r'(src|href)="(https?:)?//')
        self.assertNotRegex(CSS,r'url\(|@import')
        self.assertNotIn("localStorage",JS)
        self.assertNotIn("navigator.sendBeacon",JS)

    def test_export_uses_text_nodes(self):
        self.assertIn('make("pre",data)',JS)
        self.assertIn("exported_at_utc",JS)
        self.assertNotIn(".innerHTML",JS)
        self.assertIn("URL.revokeObjectURL",JS)
