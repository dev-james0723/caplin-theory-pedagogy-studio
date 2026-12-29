#!/bin/sh
# Offline rich-text renderer. Python's standard library is the only dependency.
set -eu
if [ -n "${CODEX_PRIMARY_RUNTIME_PYTHON:-}" ]; then
    kynlo_script_python=$CODEX_PRIMARY_RUNTIME_PYTHON
elif [ -n "${KYNLO_SCRIPT_PYTHON:-}" ]; then
    kynlo_script_python=$KYNLO_SCRIPT_PYTHON
else
    kynlo_script_python=python3
fi
exec "$kynlo_script_python" - "$@" <<'PY'
import argparse
import html
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import zipfile

COLORS = {
    "speech": "202124", "filler": "0057B8", "emphasis": "6B21A8",
    "audience": "006B57", "cue": "5B6472",
}
LABELS = {
    "speech": "Spoken text", "filler": "Filler", "emphasis": "Emphasis",
    "audience": "Audience / question", "cue": "[Cue: not spoken]",
}
BARE_FILLER = re.compile(r"(?<!\w)(?:um|uh)(?!\w)", re.IGNORECASE)
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
ET.register_namespace("w", W)


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def obj(value, required, optional, where):
    require(type(value) is dict, where + " must be an object")
    missing = set(required) - set(value)
    extra = set(value) - set(required) - set(optional)
    require(not missing, where + " is missing: " + ", ".join(sorted(missing)))
    require(not extra, where + " has unknown fields: " + ", ".join(sorted(extra)))


def string(value, where, nonempty=True):
    require(type(value) is str, where + " must be a string")
    require(not nonempty or bool(value.strip()), where + " must not be empty")
    # XML 1.0 text: reject unsupported characters instead of silently changing them.
    require(all(c in "\n\t" or 0x20 <= ord(c) <= 0xD7FF or
                0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF
                for c in value), where + " contains an unsupported control or surrogate; use LF for line breaks")
    return value


def array(value, where, nonempty=False):
    require(type(value) is list, where + " must be an array")
    require(not nonempty or bool(value), where + " must not be empty")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + repr(key))
        result[key] = value
    return result


def no_constant(value):
    raise Invalid("invalid JSON constant: " + value)


def check_fillers(segments, where):
    # Check the concatenated spoken paragraph too, so splitting u + m cannot hide a token.
    text, approved = "", []
    for i, seg in enumerate(segments):
        allowed = seg["role"] == "filler" or seg.get("quoted", False)
        if seg["role"] == "cue":
            require(allowed or not BARE_FILLER.search(seg["text"]),
                    where + ".segments[" + str(i) + "]: literal um/uh in a cue needs quoted: true")
            continue
        text += seg["text"]
        approved.extend([allowed] * len(seg["text"]))
    for match in BARE_FILLER.finditer(text):
        require(all(approved[match.start():match.end()]),
                where + ": bare " + repr(match.group()) +
                " must be entirely in a filler segment, or explicitly quoted")


def validate(data):
    obj(data, {"title", "sections"}, {"version", "language", "sources"}, "document")
    if "version" in data:
        require(type(data["version"]) is int and data["version"] == 1, "version must be 1")
    string(data["title"], "title")
    language = data.get("language", "en-US")
    string(language, "language")
    require(bool(re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", language)),
            "language must be a language tag, for example en-US")
    sources = data.get("sources", [])
    array(sources, "sources")
    source_ids = set()
    for i, source in enumerate(sources):
        where = "sources[" + str(i) + "]"
        obj(source, {"id", "label"}, {"url", "locator"}, where)
        for key, value in source.items():
            string(value, where + "." + key)
        require(bool(re.fullmatch(r"[A-Za-z0-9_-]+", source["id"])), where + ".id uses letters, numbers, _ or -")
        require(source["id"] not in source_ids, where + ".id is duplicated")
        source_ids.add(source["id"])
        if "url" in source:
            url = source["url"]
            parsed = urlsplit(url)
            require(parsed.scheme in ("https", "http") and bool(parsed.netloc) and
                    parsed.username is None and parsed.password is None and
                    not any(c.isspace() for c in url), where + ".url must be an absolute HTTP(S) URL without credentials")
    array(data["sections"], "sections", nonempty=True)
    has_speech = False
    for si, section in enumerate(data["sections"]):
        where = "sections[" + str(si) + "]"
        obj(section, {"paragraphs"}, {"label", "timing"}, where)
        for key in ("label", "timing"):
            if key in section:
                string(section[key], where + "." + key)
        array(section["paragraphs"], where + ".paragraphs", nonempty=True)
        for pi, paragraph in enumerate(section["paragraphs"]):
            pw = where + ".paragraphs[" + str(pi) + "]"
            obj(paragraph, {"segments"}, {"sources"}, pw)
            array(paragraph["segments"], pw + ".segments", nonempty=True)
            for gi, seg in enumerate(paragraph["segments"]):
                sw = pw + ".segments[" + str(gi) + "]"
                obj(seg, {"role", "text"}, {"quoted"}, sw)
                require(type(seg["role"]) is str and seg["role"] in COLORS,
                        sw + ".role must be speech, filler, emphasis, audience, or cue")
                string(seg["text"], sw + ".text", nonempty=False)
                require(bool(seg["text"]), sw + ".text must not be empty; omit empty segments")
                if "quoted" in seg:
                    require(type(seg["quoted"]) is bool, sw + ".quoted must be true or false")
                has_speech = has_speech or (seg["role"] != "cue" and bool(seg["text"].strip()))
            check_fillers(paragraph["segments"], pw)
            refs = paragraph.get("sources", [])
            array(refs, pw + ".sources")
            for ref in refs:
                require(type(ref) is str and ref in source_ids, pw + ".sources contains an unknown source ID")
            require(len(refs) == len(set(refs)), pw + ".sources contains duplicate IDs")
    require(has_speech, "document must contain some spoken text")


def displayed(seg):
    return "[" + seg["text"] + "]" if seg["role"] == "cue" else seg["text"]


def spoken(paragraph):
    return "".join(seg["text"] for seg in paragraph["segments"] if seg["role"] != "cue")


def has_tall_music_symbols(paragraph):
    return any(0x1D100 <= ord(c) <= 0x1D1FF
               for seg in paragraph["segments"] for c in seg["text"])


def html_span(role, text):
    return '<span class="' + role + '" data-role="' + role + '">' + html.escape(text) + '</span>'


def html_shell(title, content, language):
    css = """html{color-scheme:light;background:#fff}body{max-width:46rem;margin:2.5rem auto;padding:0 1.25rem;background:#fff;color:#202124;font:12pt/1.3 'Times New Roman',serif}h1{font-size:18pt;line-height:1.15;color:#000}h2{font-size:15pt;line-height:1.2;margin:1.25em 0 .4em;color:#000}p{margin:0 0 .7em;white-space:pre-wrap;overflow-wrap:anywhere}.legend{font-size:10pt;line-height:1.35;margin-bottom:1.2rem}.legend span{white-space:nowrap}.speech{color:#202124}.filler{color:#0057B8}.emphasis{color:#6B21A8;font-weight:bold}.audience{color:#006B57}.cue,.note,.source,.source a{color:#5B6472}.cue{font-style:italic}.note{font-size:10pt}.guide{color:#5B6472}.source{margin-bottom:.5em}a{overflow-wrap:anywhere}@media print{body{max-width:none;margin:0;padding:0}@page{size:letter;margin:1in}h1,h2,.legend{break-after:avoid}p{orphans:2;widows:2}a{text-decoration:none}}"""
    css += ".music-symbols{line-height:2.5}"
    return ('<!doctype html>\n<html lang="' + html.escape(language, quote=True) + '">\n<head>\n'
            '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">\n'
            '<title>' + html.escape(title) + '</title>\n<style>' + css + '</style>\n</head>\n<body>\n' + content + '\n</body>\n</html>\n')


def script_html(data):
    parts = ['<main>', '<h1>' + html.escape(data["title"]) + '</h1>',
             '<p class="legend">' + '; '.join(html_span(role, LABELS[role]) for role in COLORS) +
             '<br><span class="note">Headings and bracketed cues are not spoken.</span></p>']
    for si, section in enumerate(data["sections"]):
        parts.append('<section>')
        if "label" in section:
            parts.append('<h2>' + html.escape(section["label"]) + '</h2>')
        for pi, paragraph in enumerate(section["paragraphs"]):
            extra = ' class="music-symbols"' if has_tall_music_symbols(paragraph) else ''
            parts.append('<p data-script-paragraph="' + str(si) + ':' + str(pi) + '"' + extra + '>' +
                         ''.join(html_span(seg["role"], displayed(seg)) for seg in paragraph["segments"]) + '</p>')
        parts.append('</section>')
    parts.append('</main>')
    return html_shell(data["title"], '\n'.join(parts), data.get("language", "en-US"))


def guide(data):
    title = data["title"] + " — presenter guide"
    parts = ['<main class="guide">', '<h1>' + html.escape(title) + '</h1>',
             '<p>Presenter reference only. Do not read this guide aloud.</p>']
    lines = [title, "Presenter reference only. Do not read this guide aloud.", ""]
    lookup = {s["id"]: s for s in data.get("sources", [])}
    any_details = False
    for section in data["sections"]:
        mappings = [(pi, p) for pi, p in enumerate(section["paragraphs"]) if p.get("sources")]
        if "timing" not in section and not mappings:
            continue
        any_details = True
        label = section.get("label", "Unlabelled section")
        parts.append('<h2>' + html.escape(label) + '</h2>')
        lines.append(label)
        if "timing" in section:
            value = "Timing: " + section["timing"]
            parts.append('<p>' + html.escape(value) + '</p>')
            lines.append(value)
        for pi, paragraph in mappings:
            value = "Paragraph " + str(pi + 1) + " sources: " + "; ".join(lookup[r]["label"] for r in paragraph["sources"])
            parts.append('<p>' + html.escape(value) + '</p>')
            lines.append(value)
        lines.append("")
    if data.get("sources"):
        any_details = True
        parts.append('<h2>Sources</h2>')
        lines.append("Sources")
        for source in data["sources"]:
            label = html.escape(source["label"])
            if "url" in source:
                label = '<a href="' + html.escape(source["url"], quote=True) + '" rel="noreferrer">' + label + '</a>'
            suffix = " — " + source["locator"] if "locator" in source else ""
            parts.append('<p class="source">' + label + html.escape(suffix) + '</p>')
            lines.append(source["label"] + suffix)
            if "url" in source:
                lines.append(source["url"])
    if not any_details:
        value = "No timing or source notes supplied."
        parts.append('<p>' + value + '</p>')
        lines.append(value)
    parts.append('</main>')
    return html_shell(title, '\n'.join(parts), data.get("language", "en-US")), '\n'.join(lines) + '\n'


def we(parent, name, attrs=None, text=None):
    element = ET.SubElement(parent, '{' + W + '}' + name,
                            {'{' + W + '}' + k: str(v) for k, v in (attrs or {}).items()})
    element.text = text
    return element


def xml_bytes(element):
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def run(paragraph, text, role=None, color=None):
    r = we(paragraph, "r")
    props = we(r, "rPr")
    if role:
        we(props, "rStyle", {"val": "Role" + role.title()})
    we(props, "color", {"val": color or COLORS.get(role, COLORS["speech"])})
    if role == "emphasis":
        we(props, "b")
    if role == "cue":
        we(props, "i")
    for part in re.split(r"([\n\t])", text):
        if part == "\n":
            we(r, "br")
        elif part == "\t":
            we(r, "tab")
        elif part:
            t = we(r, "t", text=part)
            t.set(XML_SPACE, "preserve")


def paragraph(body, style="Normal"):
    p = we(body, "p")
    we(we(p, "pPr"), "pStyle", {"val": style})
    return p


def styles_xml(language):
    root = ET.Element('{' + W + '}styles')
    defaults = we(root, "docDefaults")
    rp = we(we(defaults, "rPrDefault"), "rPr")
    we(rp, "rFonts", {"ascii": "Times New Roman", "hAnsi": "Times New Roman", "eastAsia": "Times New Roman", "cs": "Times New Roman"})
    we(rp, "sz", {"val": 24})
    we(rp, "szCs", {"val": 24})
    we(rp, "color", {"val": COLORS["speech"]})
    we(rp, "lang", {"val": language})
    pp = we(we(defaults, "pPrDefault"), "pPr")
    we(pp, "spacing", {"before": 0, "after": 120, "line": 264, "lineRule": "auto"})
    for style_id, size, bold, keep in [("Normal", 24, False, False), ("Title", 36, False, True),
                                        ("Heading1", 30, True, True), ("Legend", 20, False, True)]:
        attrs = {"type": "paragraph", "styleId": style_id}
        if style_id == "Normal":
            attrs["default"] = 1
        s = we(root, "style", attrs)
        we(s, "name", {"val": "heading 1" if style_id == "Heading1" else style_id})
        if style_id != "Normal":
            we(s, "basedOn", {"val": "Normal"})
            we(s, "next", {"val": "Normal"})
        we(s, "qFormat")
        p = we(s, "pPr")
        if keep:
            we(p, "keepNext")
        if style_id == "Heading1":
            we(p, "spacing", {"before": 240, "after": 120})
            we(p, "outlineLvl", {"val": 0})
        r = we(s, "rPr")
        if bold:
            we(r, "b")
        we(r, "sz", {"val": size})
        we(r, "szCs", {"val": size})
        we(r, "color", {"val": "000000" if style_id in ("Title", "Heading1") else COLORS["speech"]})
    for role, color in COLORS.items():
        s = we(root, "style", {"type": "character", "styleId": "Role" + role.title()})
        we(s, "name", {"val": "Script " + role})
        rp = we(s, "rPr")
        we(rp, "color", {"val": color})
        if role == "emphasis":
            we(rp, "b")
        if role == "cue":
            we(rp, "i")
    return xml_bytes(root)


def relationships(items):
    root = ET.Element("Relationships", {"xmlns": REL})
    for rid, kind, target in items:
        ET.SubElement(root, "Relationship", {"Id": rid, "Type": kind, "Target": target})
    return xml_bytes(root)


def docx_bytes(data):
    root = ET.Element('{' + W + '}document')
    body = we(root, "body")
    run(paragraph(body, "Title"), data["title"], color="000000")
    legend = paragraph(body, "Legend")
    for i, role in enumerate(COLORS):
        if i:
            run(legend, "; ", color=COLORS["cue"])
        run(legend, LABELS[role], role)
    run(legend, "\nHeadings and bracketed cues are not spoken.", color=COLORS["cue"])
    for section in data["sections"]:
        if "label" in section:
            run(paragraph(body, "Heading1"), section["label"], color="000000")
        for item in section["paragraphs"]:
            p = paragraph(body)
            if has_tall_music_symbols(item):
                # Supplementary music glyphs can exceed ordinary text-font metrics.
                # Give only the affected paragraph a 30 pt minimum line height.
                we(p.find('{' + W + '}pPr'), "spacing", {"line": 600, "lineRule": "atLeast"})
            for seg in item["segments"]:
                run(p, displayed(seg), seg["role"])
    sec = we(body, "sectPr")
    we(sec, "pgSz", {"w": 12240, "h": 15840})
    we(sec, "pgMar", {"top": 1440, "right": 1440, "bottom": 1440, "left": 1440, "header": 720, "footer": 720, "gutter": 0})
    ct = ET.Element("Types", {"xmlns": "http://schemas.openxmlformats.org/package/2006/content-types"})
    for ext, content in [("rels", "application/vnd.openxmlformats-package.relationships+xml"), ("xml", "application/xml")]:
        ET.SubElement(ct, "Default", {"Extension": ext, "ContentType": content})
    for name, content in [("/word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"),
                          ("/word/styles.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"),
                          ("/word/settings.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"),
                          ("/docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml")]:
        ET.SubElement(ct, "Override", {"PartName": name, "ContentType": content})
    core = ET.Element("{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}coreProperties")
    ET.SubElement(core, "{http://purl.org/dc/elements/1.1/}title").text = data["title"]
    settings = ET.Element('{' + W + '}settings')
    we(settings, "defaultTabStop", {"val": 720})
    office_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    files = {
        "[Content_Types].xml": xml_bytes(ct),
        "_rels/.rels": relationships([("rId1", office_rel + "officeDocument", "word/document.xml"),
                                      ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml")]),
        "word/document.xml": xml_bytes(root),
        "word/styles.xml": styles_xml(data.get("language", "en-US")),
        "word/settings.xml": xml_bytes(settings),
        "word/_rels/document.xml.rels": relationships([("rId1", office_rel + "styles", "styles.xml"),
                                                       ("rId2", office_rel + "settings", "settings.xml")]),
        "docProps/core.xml": xml_bytes(core),
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, content)
    return out.getvalue()


def save_outputs(outputs, force):
    for path in outputs:
        require(not path.is_dir(), "output is a directory: " + str(path))
        require(force or not os.path.lexists(path), "output already exists (use --force to replace): " + str(path))
    parent = next(iter(outputs)).parent
    parent.mkdir(parents=True, exist_ok=True)
    created = []
    with tempfile.TemporaryDirectory(prefix=".spoken-script-", dir=str(parent)) as staging:
        staged = []
        for i, (path, content) in enumerate(outputs.items()):
            temp = Path(staging) / str(i)
            temp.write_bytes(content)
            staged.append((temp, path))
        try:
            for temp, path in staged:
                if force:
                    os.replace(temp, path)
                else:
                    os.link(temp, path)
                    created.append(path)
        except OSError:
            if not force:
                for path in created:
                    path.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(prog="render-script.sh", description="Render strict script JSON into offline colored HTML and editable DOCX, spoken text, and a separate presenter guide.")
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--output-prefix", type=Path, help="output path without an extension")
    parser.add_argument("--validate-only", action="store_true", help="check the input without writing output")
    parser.add_argument("--force", action="store_true", help="replace existing output files")
    args = parser.parse_args()
    if not args.validate_only and args.output_prefix is None:
        parser.error("--output-prefix is required unless --validate-only is used")
    try:
        input_path = args.input.expanduser()
        data = json.loads(input_path.read_text(encoding="utf-8"), object_pairs_hook=unique_object, parse_constant=no_constant)
        validate(data)
        if args.validate_only:
            print("Valid spoken-script JSON.")
            return 0
        prefix = args.output_prefix.expanduser().absolute()
        guide_html, guide_text = guide(data)
        text = '\n\n'.join(spoken(p) for s in data["sections"] for p in s["paragraphs"] if spoken(p)) + '\n'
        contents = {
            ".html": script_html(data).encode("utf-8"),
            ".docx": docx_bytes(data),
            ".txt": text.encode("utf-8"),
            ".presenter-guide.html": guide_html.encode("utf-8"),
            ".presenter-guide.txt": guide_text.encode("utf-8"),
        }
        outputs = {Path(str(prefix) + suffix): content for suffix, content in contents.items()}
        require(all(path.resolve() != input_path.resolve() for path in outputs), "an output would replace the input")
        save_outputs(outputs, args.force)
        for path in outputs:
            print(path)
        return 0
    except (Invalid, ValueError, UnicodeError, RecursionError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
PY
