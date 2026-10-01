#!/usr/bin/env python3
"""Render current manuscript figures from public aggregates, without RPC access."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator
import numpy as np
import plot_helpers as plot
from verify import check_checksums

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    with (ROOT/'data'/name).open(newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def save(fig, out, name):
    plot.validate_layout(fig)
    fig.savefig(out/f'{name}.pdf',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(out/f'{name}.png',dpi=300)
    plt.close(fig)


def proposer_atlas(out, all_windows):
    manifest = {r['source_window_id']:r for r in read('proposer/histogram_manifest.tsv')}
    selection = read('proposer/selected_windows.tsv')
    ids = ([r['source_window_id'] for r in sorted(manifest.values(),key=lambda r:int(r['interval_start_height']))]
           if all_windows else [r['source_window_id'] for r in selection])
    groups = defaultdict(list)
    for row in read('proposer/histogram_bins.tsv'):
        groups[row['window_id'],row['group']].append(row)
    stem = 'all_63_proposer_windows' if all_windows else 'figure3_selected_proposer_atlas'
    index = []
    with PdfPages(out/f'{stem}.pdf',metadata={'CreationDate':None,'ModDate':None}) as atlas:
        for page, wid in enumerate(ids,1):
            row = manifest[wid]
            fig,ax = plt.subplots(figsize=(8,6))
            fig.subplots_adjust(left=.19,right=.97,bottom=.17,top=.97)
            for group,label,color,hatch,line,fill in (
                ('different','Different proposer','0.4','..','-','0.92'),
                ('consecutive','Consecutive proposer','black','//','--','none')):
                bins=sorted(groups[wid,group],key=lambda r:float(r['bin_start_seconds']))
                counts=np.array([int(r['count']) for r in bins])
                total=int(counts.sum())
                ax.stairs(np.where(counts[:-1]>0,counts[:-1],np.nan),np.arange(61)*.25,
                          baseline=.7,fill=True,facecolor=fill,edgecolor=color,hatch=hatch,
                          linestyle=line,linewidth=2,label=f'{label} (n={total:,})')
            ax.set_yscale('log')
            ax.set(xlim=(0,15),ylim=(.7,1e6),xlabel='Block interval [s]',ylabel='Count (log scale)')
            ax.set_xticks(np.arange(0,16,3))
            ax.set_yticks(10.0**np.arange(7))
            ax.yaxis.set_minor_locator(NullLocator())
            ax.legend(loc='upper right',frameon=False,fontsize=16,labelspacing=.35)
            plot.format_axes(fig)
            plot.validate_layout(fig)
            atlas.savefig(fig)
            if not all_windows:
                fig.savefig(out/f'figure3_{page:02d}.png',dpi=300)
            plt.close(fig)
            index.append(dict(page=page,window_id=wid,start_height=row['interval_start_height'],
                              end_height=row['interval_end_height']))
    with (out/f'{stem}_pages.tsv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(index[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader(); writer.writerows(index)


def timeout_figure(out):
    stats=read('timeout/window_statistics.tsv')
    bins=read('timeout/histogram_bins.tsv')
    modes={(r['event_id'],r['side']):r for r in read('timeout/mode_exceedance.tsv')}
    selected=('v14.0.0','v21.1.4')
    data={}
    for event in selected:
        data[event]={}
        for side in ('before','after'):
            summary=next(r for r in stats if (r['event_id'],r['side'])==(event,side))
            group=sorted([r for r in bins if (r['event_id'],r['side'])==(event,side)],
                         key=lambda r:float(r['bin_start_seconds']))
            edges,frequency,_=plot.validate_pair(summary,group)
            mode=modes[event,side]
            data[event][side]=dict(summary=summary,edges=edges,frequency=frequency,
                                   tail=float(mode['ge2mode_percent']),mode_rate=mode)
    fig=plt.figure(figsize=(16,12))
    fig.legend(handles=[Line2D([0],[0],color=plot.COLORS[s],linestyle=plot.STYLES[s],
                              linewidth=2.3,label=s.capitalize()) for s in plot.SIDES],
               loc='upper center',bbox_to_anchor=(.5,.995),ncol=2,frameon=False,fontsize=24)
    for i,event in enumerate(selected):
        plot.draw_panel(fig,[.085,.68 if i==0 else .22,.83,.22],data[event],chr(97+i))
    plot.format_axes(fig,full_width=True)
    for ax in fig.axes[1::2]:
        ax.xaxis.label.set_fontsize(18); ax.tick_params(labelsize=18)
    ymax=max(ax.get_ylim()[1] for ax in fig.axes[::2])
    for ax in fig.axes[::2]: ax.set_ylim(0,ymax)
    save(fig,out,'figure4_timeout_comparison')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'outputs/figures')
    parser.add_argument('--all-windows',action='store_true',help='Also render a 63-page proposer atlas')
    args=parser.parse_args()
    check_checksums()
    args.out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':20,'axes.linewidth':1.2,
                         'axes.grid':False,'pdf.fonttype':42,'ps.fonttype':42,'hatch.linewidth':.7})
    fig=plot.build_full_history_multiscale(ROOT/'data/archive/multiscale_windows.tsv')
    plot.format_axes(fig,full_width=True)
    save(fig,args.out,'figure1_multiscale')
    save(plot.timeline(),args.out,'figure2_validator_timeline')
    proposer_atlas(args.out,False)
    timeout_figure(args.out)
    if args.all_windows: proposer_atlas(args.out,True)
    print(f'Figures written to {args.out}')


if __name__ == '__main__':
    main()
