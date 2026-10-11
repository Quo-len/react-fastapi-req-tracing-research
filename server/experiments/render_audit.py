"""Render measured tables and thesis figures without predetermined conclusions."""
import json
import csv
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("AUDIT_OUT_DIR", str(ROOT / 'server/experiments/results/audit')))
FIG = ROOT / 'docs/masters-thesis/figures'
NAMES = {'baseline_tfidf':'TF-IDF', 'baseline_bert':'BERT', 'struct_aoc':'AOC',
         'struct_rae':'RAE', 'hybrid_bert_aoc':'BERT + AOC'}

def table(headers, rows):
    return '\n'.join(['| '+' | '.join(headers)+' |', '| '+' | '.join(['---']*len(headers))+' |'] +
                     ['| '+' | '.join(str(v) for v in row)+' |' for row in rows])

def build_tables(r):
    ds = r['datasets']
    t = {}
    t['datasets'] = table(['Набір / режим','Кількість вимог','Архітектурних компонентів','Кількість можливих пар','Еталонних зв’язків'],
        [[name,d['n'],len(d['components']),d['pairs'],d['positives']] for name,d in ds.items()])
    for name in ['M-prepared','M-auto','Eng-auto']:
        rows=[]
        for m,x in ds[name]['methods'].items():
            b=x['best']
            rows.append([NAMES[m],f"{b['tau']:.2f}",b['tp'],b['fp'],b['fn'],
                         f"{b['precision']:.3f}",f"{b['recall']:.3f}",f"{b['f1']:.3f}",f"{100*b['fdr']:.1f}"])
        t[name] = table(['Метод','τ*','TP','FP','FN','P','R','F₁','FDR, %'],rows)
    t['cross_dataset'] = table(['Набір']+list(NAMES.values()),
        [[name]+[f"{d['methods'][m]['best']['f1']:.3f}" for m in NAMES] for name,d in ds.items()])
    t['reference'] = table(['Набір','AOC, формула (2.1)','Гібрид, формула (2.3)','Компонентний гібрид'],
        [[name,f"{d['equation_2_1']['f1']:.3f}",f"{d['equation_2_3']['f1']:.3f}",
          f"{d['methods']['hybrid_bert_aoc']['best']['f1']:.3f}"] for name,d in ds.items()])
    t['alpha'] = table(['α','τ*, M-prepared','F₁, M-prepared','τ*, M-auto','F₁, M-auto'],[
        [f'{a:.1f}']+[v for name in ['M-prepared','M-auto'] for b in
         [max((x for x in ds[name]['grid'] if x['alpha']==a), key=lambda x:x['f1'])]
         for v in [f"{b['tau']:.2f}",f"{b['f1']:.3f}"]] for a in r['alpha_grid']])
    t['tau'] = table(['τ','Кандидатів','TP','FP','P','R','F₁'],[
        [f"{x['tau']:.2f}",x['candidates'],x['tp'],x['fp'],f"{x['precision']:.3f}",
         f"{x['recall']:.3f}",f"{x['f1']:.3f}"]
        for x in ds['M-prepared']['methods']['hybrid_bert_aoc']['thresholds']])
    t['transfer'] = table(['Метод','τ з M-auto','F₁, Eng-auto','F₁, Rent-auto'],[
        [NAMES[m],f"{ds['M-auto']['methods'][m]['best']['tau']:.2f}",
         f"{ds['Eng-auto']['transfer_from_M_auto'][m]['f1']:.3f}",
         f"{ds['Rent-auto']['transfer_from_M_auto'][m]['f1']:.3f}"] for m in NAMES])
    t['impact'] = table(['Набір','Метод','Кандидатів','TP','FP','FN','IDA, %','P','SSR, %'],[
        [name,NAMES[m],x['predicted_count'],x['tp'],x['fp'],x['fn'],f"{x['ida']*100:.1f}",
         f"{x['precision']:.3f}",f"{x['search_reduction_percent']:.1f}"]
        for name,d in r['impact'].items() for m,x in d['methods'].items()])
    t['grouping'] = table(['Набір','ARI','Однорідність','Збіг компонентів, %','Наскрізних кандидатів'],[
        [name,f"{d['grouping']['ari']:.3f}",f"{d['grouping']['homogeneity']:.3f}",
         f"{100*d['grouping']['accuracy']:.1f}",len(d['grouping']['cross_candidates'])]
        for name,d in ds.items()])
    t['timings'] = table(['N','Пар','TF-IDF, с','BERT, с','BERT + AOC, с'],[
        [x['n'],x['pairs']]+[f"{d['mean']:.3f} ± {d['sd']:.3f}" for d in x['methods'].values()]
        for x in r['timings']])
    return t

def main():
    r=json.loads((OUT/'measurements.json').read_text(encoding='utf-8'))
    assert 'completed_utc' in r, 'Wait until measurements finish'
    t=build_tables(r)
    (OUT/'tables.json').write_text(json.dumps(t,ensure_ascii=False,indent=2),encoding='utf-8')
    report=['# Перевірені результати експериментів',
            'Джерело: `audit/measurements.json`. Усі оптимуми обмежені дослідженою сіткою. '
            'Пороги у порівняльних таблицях підібрано на тих самих наборах; '
            'окремо наведено перенесення порогів без налаштування на цільовій розмітці. '
            'SSR характеризує скорочення кількості кандидатів, а не виміряний час роботи людини.',
            'Середовище: '+json.dumps(r['environment'],ensure_ascii=False)]
    for name,s in t.items():
        report.extend(['## '+name,s])
    (OUT.parent/'EXPERIMENT_RESULTS.md').write_text('\n\n'.join(report)+'\n',encoding='utf-8')
    with (OUT/'factor_grid.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['dataset']+list(r['datasets']['M-prepared']['grid'][0]))
        w.writeheader()
        for name,d in r['datasets'].items():
            w.writerows(dict(dataset=name,**x) for x in d['grid'])
    os.environ.setdefault('MPLCONFIGDIR', str(OUT / '.matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    fig,ax=plt.subplots(figsize=(8,4.6))
    for name,label in [('M-prepared','Готові поля'),('M-auto','Автоматичні поля')]:
        rows=r['datasets'][name]['methods']['hybrid_bert_aoc']['thresholds']
        ax.plot([x['tau'] for x in rows],[x['f1'] for x in rows],marker='o',label=label)
    ax.set(xlabel='Поріг τ',ylabel='F₁',ylim=(0,.55)); ax.grid(alpha=.25); ax.legend()
    fig.tight_layout(); fig.savefig(FIG/'4-1-threshold.png',dpi=220); fig.savefig(FIG/'4-1-threshold.svg'); plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.4),layout='constrained')
    for ax,name,title in zip(axes,['M-prepared','M-auto'],['Готові поля','Автоматичні поля']):
        z=np.array([[next(x['f1'] for x in r['datasets'][name]['grid'] if x['alpha']==a and x['tau']==tau)
                     for tau in r['tau_grid']] for a in r['alpha_grid']])
        im=ax.imshow(z,origin='lower',aspect='auto',vmin=0,vmax=.5,cmap='viridis')
        ax.set_xticks(range(0,len(r['tau_grid']),2),[f'{v:.1f}' for v in r['tau_grid'][::2]])
        ax.set_yticks(range(len(r['alpha_grid'])),[f'{v:.1f}' for v in r['alpha_grid']])
        ax.set(xlabel='Поріг τ',ylabel='Вага α',title=title)
    fig.colorbar(im,ax=axes,label='F₁',shrink=.85)
    fig.savefig(FIG/'4-2-factor-grid.png',dpi=220); fig.savefig(FIG/'4-2-factor-grid.svg'); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.6))
    for m in ['baseline_tfidf','baseline_bert','hybrid_bert_aoc']:
        ax.errorbar([x['n'] for x in r['timings']],[x['methods'][m]['mean'] for x in r['timings']],
                    yerr=[x['methods'][m]['sd'] for x in r['timings']],marker='o',capsize=3,label=NAMES[m])
    ax.set(xlabel='Кількість вимог N',ylabel='Час ядра, с'); ax.grid(alpha=.25); ax.legend()
    fig.tight_layout(); fig.savefig(FIG/'4-3-runtime.png',dpi=220); fig.savefig(FIG/'4-3-runtime.svg'); plt.close(fig)
    print('Rendered report, tables, factor CSV and three PNG/SVG figures')

if __name__=='__main__':
    main()
