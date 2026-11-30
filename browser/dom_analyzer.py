"""Semantic DOM analyzer inspecting labels, lang, tab order, targets, placeholders, toggles, buttons, and CSS contrast."""

from config import Confidence, Config, Severity
from models.finding import Finding
from vision.color_analyzer import ColorAnalyzer

DESTRUCTIVE_VERBS = ("delete", "remove", "destroy", "erase", "wipe", "terminate", "revoke", "reset all")
SAFE_VERBS = ("save", "submit", "confirm", "update", "continue", "apply", "create")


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

    @staticmethod
    def _rgb_dist(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
        return ((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2) ** 0.5

    async def analyze(self, page) -> list[Finding]:
        cfg = Config()
        findings: list[Finding] = []
        dom = await page.evaluate(
            """() => {
            const getEffectiveBg = (el) => {
                let cur = el;
                while (cur) {
                    const bg = getComputedStyle(cur).backgroundColor;
                    if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') return bg;
                    cur = cur.parentElement;
                }
                return 'rgb(255, 255, 255)';
            };

            const inputs = [...document.querySelectorAll('input, select, textarea')];
            const unlabelled = inputs.filter(i => {
                const hasFor = i.id && !!document.querySelector(`label[for="${i.id}"]`);
                const wrapped = !!i.closest('label');
                const aria = !!i.getAttribute('aria-label') || !!i.getAttribute('aria-labelledby');
                const container = i.closest('.field, .form-group, fieldset');
                const containerLabel = container && !!container.querySelector('label');
                return !hasFor && !wrapped && !aria && !containerLabel;
            }).map(i => {
                const r = i.getBoundingClientRect();
                return {
                    type: i.type || i.tagName.toLowerCase(),
                    name: i.name || i.id || i.placeholder || 'unnamed',
                    bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}
                };
            });

            // Check ::placeholder computed color contrast on inputs with placeholder text
            const placeholders = inputs
                .filter(i => i.placeholder && i.placeholder.trim().length > 0)
                .map(i => {
                    const ph = getComputedStyle(i, '::placeholder');
                    const r = i.getBoundingClientRect();
                    return {
                        placeholder: i.placeholder.trim().slice(0, 30),
                        color: ph.color,
                        bg: getEffectiveBg(i),
                        bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
                    };
                })
                .filter(p => p.bbox.w > 0 && p.bbox.h > 0);

            const smallTargets = [...document.querySelectorAll('button, a, input[type="radio"], input[type="checkbox"], select')]
                .filter(el => !(el.tagName.toLowerCase() === 'a' && el.closest('nav, p, li')))
                .map(el => {
                    const r = el.getBoundingClientRect();
                    const text = (el.innerText || el.name || el.value || '').replace(/\\s+/g, ' ').trim().slice(0, 30);
                    return {
                        tag: el.tagName.toLowerCase(),
                        type: el.type || '',
                        text,
                        ariaLabel: el.getAttribute('aria-label') || el.getAttribute('title') || '',
                        w: Math.round(r.width),
                        h: Math.round(r.height),
                        x: Math.round(r.x),
                        y: Math.round(r.y),
                    };
                })
                .filter(t => t.w > 0 && t.h > 0 && (t.w < 24 || (t.h < 24 && t.tag !== 'a')));

            // Detect icon-only buttons without accessible labels (e.g. ♡, ×, +, or empty text without aria-label/title)
            const iconButtons = [...document.querySelectorAll('button, [role="button"]')]
                .map(el => {
                    const r = el.getBoundingClientRect();
                    const rawText = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                    const hasWordChar = /[A-Za-z0-9]/.test(rawText);
                    const hasAria = !!(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title'));
                    return {
                        text: rawText.slice(0, 20),
                        isIconOnly: !hasWordChar,
                        hasAria,
                        w: Math.round(r.width),
                        h: Math.round(r.height),
                        bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
                    };
                })
                .filter(b => b.bbox.w > 0 && b.isIconOnly && !b.hasAria);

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

            const buttonStyles = [...document.querySelectorAll('button, input[type="submit"], input[type="button"]')]
                .map(b => {
                    const cs = getComputedStyle(b);
                    const r = b.getBoundingClientRect();
                    const text = (b.innerText || b.value || '').replace(/\\s+/g, ' ').trim().slice(0, 30);
                    return {
                        text,
                        bg: getEffectiveBg(b),
                        rawBg: cs.backgroundColor,
                        radius: cs.borderRadius,
                        h: Math.round(r.height),
                        w: Math.round(r.width),
                        bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
                    };
                })
                .filter(b => b.bbox.w > 0 && b.bbox.h > 0);

            // Detect toggle switches (explicit role=switch OR compact pill-shaped elements with no text)
            const toggles = [...document.querySelectorAll('[role="switch"], input[type="checkbox"], div, span')]
                .filter(el => {
                    if (el.getAttribute('role') === 'switch') return true;
                    const cs = getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    const rad = parseFloat(cs.borderRadius) || 0;
                    const txt = (el.innerText || '').trim();
                    return (
                        txt.length === 0 &&
                        r.width >= 32 && r.width <= 72 &&
                        r.height >= 16 && r.height <= 36 &&
                        rad >= 8 &&
                        cs.backgroundColor !== 'rgba(0, 0, 0, 0)' &&
                        cs.backgroundColor !== 'transparent'
                    );
                })
                .map(el => {
                    const cs = getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    return {
                        text: (el.innerText || '').trim(),
                        bg: cs.backgroundColor,
                        bbox: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
                    };
                });

            return {
                missing_lang: !document.documentElement.lang,
                inputs_without_labels: unlabelled,
                placeholders,
                tab_indices: inputs.map(i => ({name: i.name || i.id || i.type, tabIndex: i.tabIndex})),
                small_targets: smallTargets,
                icon_buttons: iconButtons,
                text_styles: textStyles,
                button_styles: buttonStyles,
                toggles,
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

        # Placeholder contrast check (deduplicate identical color pairs to keep report clean)
        seen_ph_colors: set[tuple[str, str]] = set()
        for idx, ph in enumerate(dom.get("placeholders", [])):
            fg = self._parse_rgb(ph["color"])
            bg = self._parse_rgb(ph["bg"])
            if fg and bg:
                ratio = ColorAnalyzer.contrast_ratio(fg, bg)
                if ratio < cfg.contrast_ratio_aa_normal:
                    color_pair = (ph["color"], ph["bg"])
                    if color_pair in seen_ph_colors:
                        continue
                    seen_ph_colors.add(color_pair)
                    findings.append(
                        Finding(
                            id=f"INT-DOM-PH-CONTRAST-{idx + 1}",
                            claim=f"Placeholder text ('{ph['placeholder']}') has very low contrast ({ratio:.2f}:1)",
                            evidence=f"Computed ::placeholder color {fg} on background {bg} gives {ratio:.2f}:1 (< 4.5:1 WCAG AA).",
                            evidence_region=ph["bbox"],
                            severity=Severity.HIGH if ratio < 3.0 else Severity.MEDIUM,
                            recommendation="Darken placeholder text to at least #6b7280 (>= 4.5:1 contrast on white).",
                            confidence=Confidence.VERIFIED,
                            category="low_contrast",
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

        # Group repeated identical small targets (e.g. multiple product cards with 20px '♡' buttons)
        small_groups: dict[tuple[str, str, int, int], list[dict]] = {}
        for tgt in dom["small_targets"]:
            key = (tgt["tag"], tgt["text"], tgt["w"], tgt["h"])
            small_groups.setdefault(key, []).append(tgt)
        for idx, ((tag, text, w, h), items) in enumerate(small_groups.items()):
            first = items[0]
            label = text or tag
            count_note = f" ({len(items)} instances)" if len(items) > 1 else ""
            findings.append(
                Finding(
                    id=f"INT-DOM-TARGET-{idx + 1}",
                    claim=f"Interactive control '{label}'{count_note} is below {cfg.min_target_size}px target size",
                    evidence=f"Computed DOM size: {w}x{h}px (< {cfg.min_target_size}x{cfg.min_target_size}px minimum).",
                    evidence_region={"x": first["x"], "y": first["y"], "w": first["w"], "h": first["h"]},
                    severity=Severity.HIGH if (w < 24 or h < 24) else Severity.MEDIUM,
                    recommendation=f"Expand clickable target area to at least {cfg.min_target_size}x{cfg.min_target_size}px (44x44px for touch).",
                    confidence=Confidence.VERIFIED,
                    category="small_target",
                    agent_source="interaction",
                )
            )

        # Icon-only buttons without accessible labels
        icon_groups: dict[str, list[dict]] = {}
        for ib in dom.get("icon_buttons", []):
            icon_groups.setdefault(ib["text"] or "icon", []).append(ib)
        for idx, (icon_txt, items) in enumerate(icon_groups.items()):
            first = items[0]
            count_note = f" ({len(items)} instances)" if len(items) > 1 else ""
            findings.append(
                Finding(
                    id=f"INT-DOM-ICON-LABEL-{idx + 1}",
                    claim=f"Icon-only button '{icon_txt}'{count_note} has no accessible label or text",
                    evidence=f"Button renders symbol '{icon_txt}' ({first['w']}x{first['h']}px) with no aria-label or title.",
                    evidence_region=first["bbox"],
                    severity=Severity.MEDIUM,
                    recommendation="Add a descriptive aria-label (e.g., aria-label='Add to favorites') and enlarge hit area.",
                    confidence=Confidence.VERIFIED,
                    category="missing_label",
                    heuristic="H6: Recognition rather than recall",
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

        # Button style consistency & destructive action differentiation
        buttons = dom.get("button_styles", [])
        solid_buttons = [b for b in buttons if b["rawBg"] not in ("rgba(0, 0, 0, 0)", "transparent") and any(ch.isalnum() for ch in b["text"])]
        if len(solid_buttons) >= 2:
            radii = {b["radius"] for b in solid_buttons}
            valid_colors = [c for c in (self._parse_rgb(b["bg"]) for b in solid_buttons) if c is not None]
            max_dist = 0.0
            for i in range(len(valid_colors)):
                for j in range(i + 1, len(valid_colors)):
                    max_dist = max(max_dist, self._rgb_dist(valid_colors[i], valid_colors[j]))
            if len(radii) > 1 or max_dist > 65:
                x1 = min(b["bbox"]["x"] for b in solid_buttons)
                y1 = min(b["bbox"]["y"] for b in solid_buttons)
                x2 = max(b["bbox"]["x"] + b["bbox"]["w"] for b in solid_buttons)
                y2 = max(b["bbox"]["y"] + b["bbox"]["h"] for b in solid_buttons)
                findings.append(
                    Finding(
                        id="INT-DOM-BTN-STYLE",
                        claim="Action buttons have inconsistent shapes and/or colors",
                        evidence=(
                            f"DOM computed button styles differ across '{', '.join(b['text'] for b in solid_buttons[:4])}': "
                            f"border-radius={sorted(radii)}, background colors={[b['bg'] for b in solid_buttons[:4]]}."
                        ),
                        evidence_region={"x": x1, "y": y1, "w": x2 - x1, "h": y2 - y1},
                        severity=Severity.MEDIUM,
                        recommendation="Use consistent button border-radius and meaningful primary/secondary hierarchy.",
                        confidence=Confidence.VERIFIED,
                        category="inconsistent_buttons",
                        heuristic="H4: Consistency and standards",
                        agent_source="interaction",
                    )
                )

            # Check destructive buttons styled identically to safe primary buttons
            destructive = [b for b in solid_buttons if any(v in b["text"].lower() for v in DESTRUCTIVE_VERBS)]
            safe = [b for b in solid_buttons if any(v in b["text"].lower() for v in SAFE_VERBS)]
            for db in destructive:
                db_rgb = self._parse_rgb(db["bg"])
                if not db_rgb:
                    continue
                is_red_danger = db_rgb[0] > db_rgb[1] + 50 and db_rgb[0] > db_rgb[2] + 50
                matches_safe_style = any(
                    self._parse_rgb(sb["bg"]) == db_rgb and sb["radius"] == db["radius"]
                    for sb in safe
                )
                if not is_red_danger and matches_safe_style:
                    findings.append(
                        Finding(
                            id="INT-DOM-DESTRUCTIVE",
                            claim=f"Destructive action '{db['text']}' looks identical to primary safe action",
                            evidence=(
                                f"Button '{db['text']}' shares primary style (bg={db['bg']}, radius={db['radius']}) "
                                f"directly alongside safe action(s) {[s['text'] for s in safe]}."
                            ),
                            evidence_region=db["bbox"],
                            severity=Severity.HIGH,
                            recommendation=(
                                f"Distinguish '{db['text']}' with danger styling (e.g. red fill/outline), "
                                "visual separation, and a confirmation dialog."
                            ),
                            confidence=Confidence.VERIFIED,
                            category="destructive_button_unmarked",
                            heuristic="H5: Error prevention",
                            agent_source="interaction",
                        )
                    )

        # Toggle switch state differentiation check
        toggles = dom.get("toggles", [])
        if len(toggles) >= 2:
            toggle_colors = [c for c in (self._parse_rgb(t["bg"]) for t in toggles) if c is not None]
            has_text_state = any(t["text"] for t in toggles)
            if len(toggle_colors) >= 2 and not has_text_state:
                max_t_dist = 0.0
                for i in range(len(toggle_colors)):
                    for j in range(i + 1, len(toggle_colors)):
                        max_t_dist = max(max_t_dist, self._rgb_dist(toggle_colors[i], toggle_colors[j]))
                if max_t_dist < 45.0:
                    x1 = min(t["bbox"]["x"] for t in toggles)
                    y1 = min(t["bbox"]["y"] for t in toggles)
                    x2 = max(t["bbox"]["x"] + t["bbox"]["w"] for t in toggles)
                    y2 = max(t["bbox"]["y"] + t["bbox"]["h"] for t in toggles)
                    findings.append(
                        Finding(
                            id="INT-DOM-TOGGLE-STATE",
                            claim="Toggle switch ON and OFF colors are almost identical with no text state",
                            evidence=(
                                f"Detected {len(toggles)} switch controls with no ON/OFF labels and "
                                f"max track RGB distance {max_t_dist:.1f} across colors {[t['bg'] for t in toggles]}."
                            ),
                            evidence_region={"x": x1, "y": y1, "w": x2 - x1, "h": y2 - y1},
                            severity=Severity.HIGH,
                            recommendation="Use high-contrast ON vs OFF colors (>= 3:1 difference) and add explicit ON/OFF text or icons.",
                            confidence=Confidence.VERIFIED,
                            category="unclear_toggle_state",
                            heuristic="H1: Visibility of system status",
                            agent_source="interaction",
                        )
                    )

        return findings
