import csv, io, json, hashlib, zipfile, textwrap
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill


def digest(b):
    return hashlib.sha256(b).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).encode()


def safe(v):
    s = str(v if v is not None else "")
    return (
        "'" + s
        if s.lstrip().startswith(("=", "+", "-", "@"))
        or s.startswith(("\t", "\r", "\n"))
        else s
    )


def report(d, fmt):
    b = io.BytesIO()
    if fmt == "zip":
        files = {k + ".json": encode(v) for k, v in d.items()}
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f, v in files.items():
                z.writestr(f, v)
            z.writestr(
                "manifest.json", encode({f: digest(v) for f, v in files.items()})
            )
    elif fmt == "pdf":
        p = Canvas(b, pagesize=A4)
        y = 0

        started = False

        def line(s, bold=False):
            nonlocal y, started
            for part in textwrap.wrap(str(s), 75 if bold else 92):
                if y < 54:
                    if started:
                        p.showPage()
                    p.setFillColorRGB(0.04, 0.12, 0.21)
                    p.rect(0, 770, 596, 72, fill=1, stroke=0)
                    p.setFillColorRGB(0.35, 0.92, 0.87)
                    p.setFont("Helvetica-Bold", 16)
                    p.drawString(36, 802, "AGAZHI AI    /    Investigation report")
                    p.setFont("Helvetica", 10)
                    p.drawString(
                        36,
                        782,
                        "Authorized test environment    |    Leads only    |    Page "
                        + str(p.getPageNumber()),
                    )
                    started = True
                    y = 744
                p.setFillColorRGB(0.02, 0.35, 0.39) if bold else p.setFillColorRGB(
                    0.08, 0.14, 0.23
                )
                p.setFont("Courier-Bold" if bold else "Courier", 11 if bold else 9)
                p.drawString(36, y, part)
                y -= 18 if bold else 13

        line(d["case"]["reference"] + " / " + d["case"]["scope"]["title"], True)
        line(
            f"{len(d['threads'])} conversations / {len(d['messages'])} messages / {len(d['findings'])} findings"
        )
        line(
            "Check original records and independently confirm each pending association."
        )

        def section(title, needed=85):
            nonlocal y, started
            if y < needed + 54:
                y = 0
            else:
                y -= 10
            line(title, True)

        line("Report " + d["export"]["id"] + " / " + d["export"]["created"])
        section("01    Approved scope")
        scope = d["case"]["scope"]
        for k in [
            "complaint",
            "category",
            "contact",
            "website",
            "background",
            "previous",
            "objective",
            "limit",
            "expiry",
            "escalation",
            "status",
        ]:
            if scope.get(k):
                line(k.title() + "   " + str(scope[k]))
        names = {t["id"]: t["platform"] + " / " + t["account"] for t in d["threads"]}
        refs = {m["id"]: f"M{i:03d}" for i, m in enumerate(d["messages"], 1)}
        section("02    Account summary")
        for t, profile in zip(d["threads"], d["profiles"]):
            line(
                f"{names[t['id']]}   |   {t['state']}   |   {len(profile['sources'])} messages   |   {profile['pending']} pending"
            )
        line(
            "Shared values do not establish identity. Check disputed claims with the test owner."
        )
        section("03    Original message timeline")
        for m in d["messages"]:
            section(
                f"{refs[m['id']]}    {names[m['thread']]}    /    {m['direction']}", 65
            )
            line(m["created"] + "   " + m["id"])
            if m.get("external"):
                line(m["external"])
            for part in m["body"].splitlines():
                line(part)
        for heading, items in [
            (
                "04    Relationships and conflicts",
                [f for f in d["findings"] if f["related"]],
            ),
            (
                "05    Indicators and behaviour",
                [f for f in d["findings"] if not f["related"]],
            ),
        ]:
            section(heading, 115)
            if not items:
                line("No records")
            for f in items:
                support = refs[f["source"]] + (
                    " + " + refs[f["related"]] if f["related"] else ""
                )
                section(support + "    " + f["kind"] + "    /    " + f["status"], 68)
                line(f["value"] + "   |   " + f["classification"])
                line(f["reason"])
                for e in d["events"]:
                    if e["details"].get("finding") == f["id"]:
                        line(e["actor"] + " / " + e["details"]["remark"])
        section("06    Intervention and export history")
        for e in d["events"]:
            if e["actor"] not in ("Rules", "Conversation"):
                line(e["created"] + "   " + e["actor"] + "   " + e["action"])
                if "url" in e["details"]:
                    line(e["details"]["url"])
        line(
            "See the separate evidence package for original payloads and the full audit trail."
        )
        p.save()
    else:
        fields = [
            "record",
            "case",
            "platform",
            "account",
            "thread",
            "id",
            "created",
            "direction",
            "body",
            "kind",
            "value",
            "normalized",
            "classification",
            "source",
            "related",
            "reason",
            "status",
        ]
        table = [fields]
        for key in ["messages", "findings"]:
            for item in d[key]:
                msg = next(
                    (m for m in d["messages"] if m["id"] == item.get("source")), item
                )
                t = next(t for t in d["threads"] if t["id"] == msg["thread"])
                row = {
                    **t,
                    **msg,
                    **item,
                    "record": key,
                    "case": d["case"]["reference"],
                }
                table.append([safe(row.get(k)) for k in fields])
        if fmt == "csv":
            out = io.StringIO(newline="")
            csv.writer(out, quoting=csv.QUOTE_ALL).writerows(table)
            return out.getvalue().encode("utf-8-sig")
        w = Workbook()
        s = w.active
        s.title = "Evidence"
        s.freeze_panes = "A2"
        for r in table:
            s.append(r)
        for cell in s[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="105260")
            s.column_dimensions[get_column_letter(cell.column)].width = (
                44
                if cell.value in ("body", "id", "source", "related", "reason")
                else 24
            )
        s.auto_filter.ref = s.dimensions
        w.save(b)
    return b.getvalue()


def verify(path):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("manifest.json"))
        return (
            bool(manifest)
            and sorted(z.namelist()) == sorted([*manifest, "manifest.json"])
            and all(digest(z.read(k)) == v for k, v in manifest.items())
        )


if __name__ == "__main__":
    import sys

    if not verify(sys.argv[1]):
        raise SystemExit("Checksum mismatch")
    print("Checksums match")
