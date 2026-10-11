"""Validate result arithmetic, manuscript tables and literal overlap with local examples."""
import json
import re
from pathlib import Path
try:
    from server.experiments.render_audit import build_tables
except ModuleNotFoundError:
    from render_audit import build_tables

import os
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("AUDIT_OUT_DIR", str(ROOT / 'server/experiments/results/audit')))

def main():
    chapter = ROOT/'docs/masters-thesis/part-4.md'
    text = chapter.read_text(encoding='utf-8')
    assert not any(x in text for x in ['@@','МIСЦЕ','МІСЦЕ','[НАЗВА','ХХ','—'])
    for x in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',text):
        assert (chapter.parent/x).exists(), x
    r=json.loads((OUT/'measurements.json').read_text(encoding='utf-8'))
    assert 'completed_utc' in r
    assert len(r['timings'])==6
    for d in r['datasets'].values():
        for method in d['methods'].values():
            for x in method['thresholds']:
                assert sum(x[k] for k in ['tp','fp','fn','tn'])==d['pairs']
                assert x['tp']+x['fn']==d['positives']
                assert x['tp']+x['fp']==x['candidates']
        for x in d['grid']:
            assert 0<=x['f1']<=1
    for x in r['timings']:
        for m in x['methods'].values():
            assert len(m['samples'])==5
    tables=build_tables(r)
    for name in ['datasets','M-prepared','cross_dataset','reference','alpha','tau','transfer','impact','grouping','timings']:
        assert tables[name] in text, f'Manuscript table differs: {name}'
    def tokens(s):
        return re.findall(r"[\w’']+",s.lower())
    words=tokens(text)
    target={tuple(words[i:i+12]) for i in range(len(words)-11)}
    matches=[]
    sources=list((ROOT/'docs/docs-examples-works').rglob('*4частина.md'))
    sources+=list((ROOT/'docs/existing-course-papers').glob('*.md'))
    for source in sources:
        words=tokens(source.read_text(encoding='utf-8-sig'))
        shared=target & {tuple(words[i:i+12]) for i in range(len(words)-11)}
        if shared:
            matches.append(dict(file=str(source.relative_to(ROOT)),windows=[' '.join(x) for x in sorted(shared)]))
    result=dict(metric_checks='passed',manuscript_tables='passed',figure_links='passed',
                example_files_checked=len(sources),exact_12_word_matches=matches,
                scope='Literal local overlap only; not an external plagiarism-service assessment.')
    (OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
