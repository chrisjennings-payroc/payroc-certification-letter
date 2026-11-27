#!/usr/bin/env python3
"""Fill the certification letter template from an answers file.

  python3 fill_letter.py answers.json [-o OUTPUT.html]

The template keeps all of its own behaviour. This script validates the answers against
catalogue.json, then injects one <script> block (between /*ANSWERS:START*/ and /*ANSWERS:END*/)
just before the template's final refresh() call. The block pre-fills fields, removes rows that
were not certified, and adds custom rows. Everything it writes goes through textContent, so
answers are never interpreted as HTML.

See answers.example.json for the full schema. Every key is optional; anything left out keeps
the template's amber placeholder so the engineer can finish it in the browser.
"""
import argparse, json, re, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL / "template.html"
CATALOGUE = SKILL / "catalogue.json"
START, END = "/*ANSWERS:START*/", "/*ANSWERS:END*/"
TAIL = "refresh();\n</script>"

APPROACHES = ["REST API", "SDK", "Hosted Fields", "Hosted Pages", "Payroc Cloud"]
BASES = {"Payroc", "Worldnet", "Both"}

APPLY_JS = r"""
(function(A){
  function $(s,r){return (r||document).querySelector(s);}
  function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
  function fill(el,t){ if(!el||t==null||t==='') return; el.textContent=t; el.classList.add('filled'); }
  function byPh(ph,t){ $$('.fill').forEach(function(f){ if(f.dataset.ph===ph) fill(f,t); }); }
  function cell(txt){ var td=document.createElement('td'); var sp=document.createElement('span');
    sp.className='fill filled'; sp.contentEditable='true'; sp.textContent=txt; td.appendChild(sp); return td; }
  function xcell(){ var td=document.createElement('td'); td.className='xc';
    td.innerHTML='<button class="x no-print" title="Remove">&times;</button>'; return td; }
  function row(cls,vals){ var tr=document.createElement('tr'); if(cls) tr.className=cls;
    vals.forEach(function(v){ tr.appendChild(cell(v)); }); tr.appendChild(xcell()); return tr; }
  function textCell(txt){ var td=document.createElement('td'); td.textContent=txt; return td; }

  /* header, intro, compliance */
  byPh('[DBA NAME]',A.dba);
  if(A.technical_contact){ byPh('[Name, Title]',A.technical_contact); byPh('[Technical Contact, Title]',A.technical_contact); }
  if(A.certification_date) fill($('#certDate'),A.certification_date);
  byPh('[Project / ticket ID]',A.reference);
  byPh('[SD document name / version]',A.solution_design);
  byPh('[Script name, date completed, # scenarios passed]',A.certification_script);
  if(A.signer){ byPh('[Your Name]',A.signer.name); byPh('[Your Title]',A.signer.title); }

  /* integration approach checkboxes */
  if(A.approach){ $$('#s-summary label').forEach(function(l){
    var on=A.approach.indexOf(l.textContent.trim())>-1, i=$('input',l); i.checked=on;
    on?i.setAttribute('checked',''):i.removeAttribute('checked'); }); }

  /* certified API methods: keep only listed keys / areas, drop the rest */
  if(A.certified||A.certified_areas){
    var keys=A.certified||[], areas=A.certified_areas||[];
    $$('tr.mrow').forEach(function(tr){
      var keep=keys.indexOf(tr.dataset.key)>-1 ||
        areas.indexOf($('h4',tr.closest('.subgroup')).textContent)>-1;
      if(!keep) tr.remove(); });
  }
  Object.keys(A.base_urls||{}).forEach(function(k){
    var tr=$('tr.mrow[data-key="'+k.replace(/"/g,'\\"')+'"]'); var sel=tr&&$('select.base',tr); if(!sel) return;
    $$('option',sel).forEach(function(o){ o.selected=(o.value===A.base_urls[k]);
      o.selected?o.setAttribute('selected',''):o.removeAttribute('selected'); }); });

  /* value-added features and payment methods: listed = certified, unlisted rows are removed */
  function listTable(id,items){
    if(!items) return; var t=document.getElementById(id), seen={};
    items.forEach(function(it){ seen[it.name]=it; });
    $$('tr.vaf-row',t).forEach(function(tr){
      var it=seen[tr.firstElementChild.textContent];
      if(!it){ tr.remove(); return; }
      fill($('.fill',tr),it.comment); delete seen[it.name]; });
    Object.keys(seen).forEach(function(n){ var tr=row('vaf-row',[n,seen[n].comment||'']);
      if(!seen[n].comment){ var f=$('.fill',tr); f.classList.remove('filled'); f.textContent=f.dataset.ph='[comment]'; }
      t.appendChild(tr); });
  }
  listTable('vafTable',A.features); listTable('pmTable',A.payment_methods);

  /* hardware: replace the sample row, or drop the whole block when none */
  if(A.hardware){
    var ht=document.getElementById('hwTable');
    $$('tr',ht).slice(1).forEach(function(tr){ tr.remove(); });
    A.hardware.forEach(function(h){ ht.appendChild(row('',[h.model||'',h.version||'',h.comment||''])); });
    if(!A.hardware.length){ var sec=$('#s-hw'); var h3=ht.previousElementSibling;
      [h3,ht,$('button[data-add="hw"]',sec)].forEach(function(e){ if(e) e.remove(); }); }
  }

  /* approved flows: rebuilt from the answers (plain text) */
  if(A.flows){
    var ft=document.getElementById('flowTable');
    $$('tr',ft).slice(1).forEach(function(tr){ tr.remove(); });
    A.flows.forEach(function(f){ var tr=document.createElement('tr');
      tr.appendChild(textCell(f.flow)); tr.appendChild(cell(f.config)); tr.appendChild(xcell()); ft.appendChild(tr); });
  }

  /* recommendations: remove by title; everything else stays */
  (A.recommendations_remove||[]).forEach(function(title){
    $$('#recGrid .rec').forEach(function(r){ if($('h4',r).textContent===title) r.remove(); }); });
})(/*ANSWERS:START*/{}/*ANSWERS:END*/);
"""


def load_catalogue():
    cat = json.loads(CATALOGUE.read_text())
    keys, areas = {}, set()
    for g in cat["groups"]:
        for s in g["sub"]:
            areas.add(s["name"])
            for i in s["items"]:
                keys[i["key"]] = s["name"]
    return cat, keys, areas


def template_lists(html):
    """Feature / payment-method / recommendation names as defined in the template."""
    def arr(name):
        m = re.search(r"var %s = (\[.*?\]);\n" % name, html, re.S)
        return m.group(1) if m else ""
    vaf = re.findall(r'\["([^"]+)",', arr("VAF"))
    pm = re.findall(r'"([^"]+)"', arr("PM"))
    recs = re.findall(r'\["(?:Recommended|If integrated)","([^"]+)"', arr("RECS"))
    return set(vaf), set(pm), set(re.sub(r"&amp;", "&", r) for r in recs)


def validate(a, html):
    _, keys, areas = load_catalogue()
    vaf, pm, recs = template_lists(html)
    warn, err = [], []
    for k in a.get("certified", []):
        if k not in keys:
            err.append(f"certified: unknown operation key {k!r} (keys look like 'POST /payments')")
    for s in a.get("certified_areas", []):
        if s not in areas:
            err.append(f"certified_areas: unknown area {s!r}")
    allowed = set(a.get("certified", [])) | set(a.get("certified_areas", []))
    for k, v in a.get("base_urls", {}).items():
        if k not in keys:
            err.append(f"base_urls: unknown operation key {k!r}")
        if v not in BASES:
            err.append(f"base_urls[{k!r}]: {v!r} must be one of {sorted(BASES)}")
    for ap in a.get("approach", []):
        if ap not in APPROACHES:
            err.append(f"approach: {ap!r} must be one of {APPROACHES}")
    for it in a.get("features", []):
        if it.get("name") not in vaf:
            warn.append(f"features: {it.get('name')!r} is not a template feature; it will be added as a custom row")
    for it in a.get("payment_methods", []):
        if it.get("name") not in pm:
            warn.append(f"payment_methods: {it.get('name')!r} is not a template method; it will be added as a custom row")
    for r in a.get("recommendations_remove", []):
        if r not in recs:
            err.append(f"recommendations_remove: no recommendation titled {r!r}")
    if not (allowed):
        warn.append("no 'certified' or 'certified_areas': every API method stays listed as certified")
    return warn, err


def render(a, html):
    if TAIL not in html:
        sys.exit("template.html no longer ends with the expected refresh() call; update TAIL in fill_letter.py")
    blob = json.dumps(a, ensure_ascii=False).replace("</", "<\\/")
    block = APPLY_JS.replace(START + "{}" + END, START + blob + END)
    return html.replace(TAIL, block + "\n" + TAIL)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("answers", help="path to the answers JSON")
    ap.add_argument("-o", "--output", help="output .html (default: Payroc-Integration-Certification-Letter-<dba>.html in the current directory)")
    args = ap.parse_args()
    a = json.loads(Path(args.answers).read_text())
    html = TEMPLATE.read_text()
    warn, err = validate(a, html)
    for w in warn:
        print("WARN ", w)
    for e in err:
        print("ERROR", e)
    if err:
        sys.exit(1)
    out = Path(args.output) if args.output else Path.cwd() / (
        "Payroc-Integration-Certification-Letter-" + re.sub(r"[^A-Za-z0-9]+", "-", a.get("dba", "Partner")).strip("-") + ".html")
    out.write_text(render(a, html))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
