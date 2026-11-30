"""Semantic DOM analyzer inspecting labels, lang, tab order, target sizes, and computed CSS contrast."""

from config import Confidence, Config, Severity
from models.finding import Finding
from vision.color_analyzer import ColorAnalyzer


class DOMAnalyzer:
    """Extracts verified usability & accessibility findings directly from browser DOM & CSS."""

    @staticmethod
    def _parse_rgb(css_color: str) -> tuple[int, int, int] | None:
        if not css_color or not css_color.startswith("rgb"):
            return None
        nums = css_color[css_color.index("(") + 1 : css_color.index(")")].split(",")
        vals = [int(float(n.strip())) for n in nums[:3]]
        alpha = float(nums[3].strip()) if len(nums) == 4 else 1.0
        if alpha == 0.0:
            return None
        return (vals[0], vals[1], vals[2])

    async def analyze(self, page) -> list[Finding]:
        cfg = Config()
        findings: list[Finding] = []
        dom = await page.evaluate(
            """() => {
            const inputs = [...document.querySelectorAll('input, select, textarea')];
            const unlabelled = inputs.filter(i => {
                const hasFor = i.id && !!document.querySelector(`label[for="${i.id}"]`);
                const wrapped = !!i.closest('label');
                const aria = !!i.getAttribute('aria-label') || !!i.getAttribute('aria-labelledby');
                return !hasFor && !wrapped && !aria;
            }).map(i => {
                const r = i.getBoundingClientRect();
                return {
                    type: i.type || i.tagName.toLowerCase(),
                    name: i.name || i.id || i.placeholder || 'unnamed',
                    bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}
                };
            });

            const smallTargets = [...document.querySelectorAll('button, a, input[type="radio"], input[type="checkbox"], select')]
                .map(el => {
                    const r = el.getBoundingClientRect();
                    return {
                        tag: el.tagName.toLowerCase(),
                        type: el.type || '',
                        text: (el.innerText || el.name || el.value || '').replace(/\\s+/g, ' ').trim().slice(0, 30),
                        w: Math.round(r.width),
                        h: Math.round(r.height),
                        x: Math.round(r.x),
                        y: Math.round(r.y),
                    };
                })
                .filter(t => t.w > 0 && t.h > 0 && (t.w < 44 || t.h < 44));

            const getEffectiveBg = (el) => {
                let cur = el;
                while (cur) {
                    const bg = getComputedStyle(cur).backgroundColor;
                    if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') return bg;
                    cur = cur.parentElement;
                }
                return 'rgb(255, 255, 255)';
            };

            const textStyles = [...document.querySelectorAll('label, button, a, select, p, h1, h2, td')]
                .map(el => {
                    const cs = getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    const cleanText = (el.innerText || el.tagName).replace(/\\s+/g, ' ').trim().slice(0, 35);
                    return {
                        text: cleanText,
                        color: cs.color,
                        bg: getEffectiveBg(el),
                        fontSize: parseFloat(cs.fontSize),
                        bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
                    };
                })
                .filter(s => s.text.length > 0 && s.bbox.w > 0 && s.bbox.h > 0);

            return {
                missing_lang: !document.documentElement.lang,
                inputs_without_labels: unlabelled,
                tab_indices: inputs.map(i => ({name: i.name || i.id || i.type, tabIndex: i.tabIndex})),
                small_targets: smallTargets,
                text_styles: textStyles,
            };
        }"""
        )

        if dom["missing_lang"]:
            findings.append(
                Finding(
                    id="INT-DOM-LANG",
                    claim="HTML document is missing a lang attribute",
                    evidence="DOM check: <html> has empty lang attribute.",
                    severity=Severity.MEDIUM,
                    recommendation="Set lang='en' (or document language) on <html> for screen readers.",
                    confidence=Confidence.VERIFIED,
                    category="missing_lang",
                    agent_source="interaction",
                )
            )

        for idx, inp in enumerate(dom["inputs_without_labels"]):
            findings.append(
                Finding(
                    id=f"INT-DOM-LABEL-{idx + 1}",
                    claim=f"Form control '{inp['name']}' has no programmatic <label> or aria-label",
                    evidence=f"DOM check: <input type='{inp['type']}'> relies on placeholder/visual context only.",
                    evidence_region=inp["bbox"],
                    severity=Severity.HIGH,
                    recommendation="Associate a <label for='...'> element or aria-label with the input.",
                    confidence=Confidence.VERIFIED,
                    category="missing_label",
                    heuristic="H6: Recognition rather than recall",
                    agent_source="interaction",
                )
            )

        positive_tabs = [t for t in dom["tab_indices"] if t["tabIndex"] > 0]
        if positive_tabs:
            findings.append(
                Finding(
                    id="INT-DOM-TABORDER",
                    claim="Explicit positive tabindex disrupts natural keyboard navigation order",
                    evidence=f"Found positive tabindex values: {positive_tabs}",
                    severity=Severity.HIGH,
                    recommendation="Remove positive tabindex attributes and follow natural DOM focus order.",
                    confidence=Confidence.VERIFIED,
                    category="broken_tab_order",
                    agent_source="interaction",
                )
            )

        for idx, tgt in enumerate(dom["small_targets"][:5]):
            findings.append(
                Finding(
                    id=f"INT-DOM-TARGET-{idx + 1}",
                    claim=f"Interactive control '{tgt['text'] or tgt['tag']}' is below {cfg.min_target_size}px target size",
                    evidence=f"Computed DOM size: {tgt['w']}x{tgt['h']}px.",
                    evidence_region={"x": tgt["x"], "y": tgt["y"], "w": tgt["w"], "h": tgt["h"]},
                    severity=Severity.HIGH if (tgt["w"] < 24 or tgt["h"] < 24) else Severity.MEDIUM,
                    recommendation=f"Expand clickable target area to at least {cfg.min_target_size}x{cfg.min_target_size}px.",
                    confidence=Confidence.VERIFIED,
                    category="small_target",
                    agent_source="interaction",
                )
            )

        for idx, st in enumerate(dom["text_styles"]):
            if st["fontSize"] < cfg.min_font_size_px:
                findings.append(
                    Finding(
                        id=f"INT-DOM-FONT-{idx + 1}",
                        claim=f"Control/text '{st['text']}' uses tiny {st['fontSize']:.0f}px computed font size",
                        evidence=f"Computed CSS font-size is {st['fontSize']}px (< {cfg.min_font_size_px}px).",
                        evidence_region=st["bbox"],
                        severity=Severity.LOW,
                        recommendation="Increase font-size to at least 12–14px.",
                        confidence=Confidence.VERIFIED,
                        category="small_text",
                        agent_source="interaction",
                    )
                )
            fg = self._parse_rgb(st["color"])
            bg = self._parse_rgb(st["bg"])
            if fg and bg:
                ratio = ColorAnalyzer.contrast_ratio(fg, bg)
                if ratio < cfg.contrast_ratio_aa_normal:
                    findings.append(
                        Finding(
                            id=f"INT-DOM-CONTRAST-{idx + 1}",
                            claim=f"Low computed contrast ({ratio:.2f}:1) on '{st['text']}'",
                            evidence=f"Computed CSS color {fg} on background {bg} gives {ratio:.2f}:1 (< 4.5:1).",
                            evidence_region=st["bbox"],
                            severity=Severity.HIGH if ratio < 3.0 else Severity.MEDIUM,
                            recommendation="Increase CSS color contrast to at least 4.5:1.",
                            confidence=Confidence.VERIFIED,
                            category="low_contrast",
                            agent_source="interaction",
                        )
                    )
        return findings
