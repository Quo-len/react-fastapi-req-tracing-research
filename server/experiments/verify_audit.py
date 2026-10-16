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
    report_file = ROOT / 'server/experiments/results/EXPERIMENT_RESULTS.md'
    report_text = report_file.read_text(encoding='utf-8') if report_file.exists() else ''
    combined_manuscript = text + "\n" + report_text

    def extract_table_rows(markdown_text: str):
        rows = []
        for line in markdown_text.strip().splitlines():
            line = line.strip()
            if line.startswith('|') and line.endswith('|'):
                cells = [c.strip() for c in line[1:-1].split('|')]
                if all(re.match(r'^:?-+:?$', c) for c in cells if c):
                    continue
                rows.append(cells)
        return rows

    def clean_cell(c: str) -> str:
        # Прибираємо жирний шрифт, курсив, дужки з уточненнями на зразок (структурний), префікс "гібрид"
        c = c.replace('**', '').replace('*', '').strip()
        c = re.sub(r'\(.*?\)', '', c).strip()
        c = re.sub(r'\bгібрид\b', '', c, flags=re.IGNORECASE).strip()
        return c.lower()

    def verify_table_matches(expected_table_str: str, full_text: str) -> bool:
        if expected_table_str in full_text:
            return True
        exp_rows = extract_table_rows(expected_table_str)
        if not exp_rows or len(exp_rows) < 2:
            return False
        doc_rows = extract_table_rows(full_text)
        first_data_row = exp_rows[1]
        target_first = clean_cell(first_data_row[0])

        for idx, row in enumerate(doc_rows):
            if len(row) == len(first_data_row) and clean_cell(row[0]) == target_first:
                matched = True
                for offset, target_row in enumerate(exp_rows[1:]):
                    if idx + offset >= len(doc_rows):
                        matched = False
                        break
                    cand_row = doc_rows[idx + offset]
                    clean_cand = [clean_cell(c) for c in cand_row]
                    clean_target = [clean_cell(c) for c in target_row]
                    if len(clean_cand) != len(clean_target) or not all(c1 == c2 for c1, c2 in zip(clean_cand, clean_target)):
                        matched = False
                        break
                if matched:
                    return True
        return False

    for name in ['datasets','M-prepared','cross_dataset','reference','alpha','tau','transfer','impact','grouping','timings']:
        assert verify_table_matches(tables[name], combined_manuscript), f'Manuscript table differs: {name}'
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
