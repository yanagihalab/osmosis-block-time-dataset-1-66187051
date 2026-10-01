#!/usr/bin/env python3
"""Export numeric companions to manuscript Tables 1-8 from release aggregates."""
import csv
from pathlib import Path
from statistics import median
from verify import rows, check_checksums

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/tables'


def write(name, records):
    with (OUT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader(); writer.writerows(records)


def main():
    check_checksums()
    OUT.mkdir(parents=True,exist_ok=True)
    write('table1_timeout_stages.tsv',rows('data/history/core_timeout_change_stages.tsv'))
    multi=rows('data/archive/multiscale_windows.tsv')
    units=[dict(unit='full_retained_blocks',count=66187051,unit_definition='blocks'),
           dict(unit='all_adjacent_intervals',count=66187050,unit_definition='adjacent intervals'),
           dict(unit='observed_utc_days',count=len(rows('data/archive/daily_intervals.tsv')),unit_definition='nonempty UTC days')]
    summary=[]
    for width in (10000,100000,1000000):
        group=[r for r in multi if int(r['window_blocks'])==width]
        units.append(dict(unit=f'windows_{width}',count=len(group),unit_definition='windows of intervals; last may be shorter'))
        summary.append(dict(window_intervals=width,windows=len(group),
            median_window_median=median(float(r['median_seconds']) for r in group),
            maximum_window_median=max(float(r['median_seconds']) for r in group),
            median_window_p99=median(float(r['p99_seconds']) for r in group),
            maximum_window_p99=max(float(r['p99_seconds']) for r in group),
            maximum_modal_relative_percentage=max(float(r['ge2mode_percent']) for r in group)))
    for family in rows('data/proposer/family_results.tsv'):
        units.append(dict(unit=family['family'],count=int(family['windows']),unit_definition='targeted proposer windows'))
    units.append(dict(unit='validator_transition_sides',count=12,unit_definition='two transitions, three widths, two sides'))
    write('table2_analysis_units.tsv',units)
    write('table3_multiscale_summary.tsv',summary)
    regimes=rows('data/validators/active_count_regimes.tsv')
    settings=rows('data/validators/maxvalidators_reconstructed_regimes.tsv')
    boundaries=[]
    for previous,current in zip(settings,settings[1:]):
        h=int(current['start_height'])
        n=int(current['max_validators'])
        active=next(r for r in regimes if int(r['start_height'])>=h and int(r['active_validator_count'])==n)
        boundaries.append(dict(old_limit=previous['max_validators'],new_limit=n,
            last_reported_old_setting_height=h-1,first_reported_new_setting_height=h,
            first_new_active_count_height=active['start_height'],
            observed_height_offset=int(active['start_height'])-h))
    write('table4_reported_setting_boundaries.tsv',boundaries)
    write('table5_transition_window_metrics.tsv',rows('data/validators/transition_window_metrics.tsv'))
    write('table6_proposer_families.tsv',rows('data/proposer/family_results.tsv'))
    selected=rows('data/proposer/selected_windows.tsv')[:4]
    windows={r['window_id']:r for r in rows('data/proposer/window_summary.tsv')}
    write('table7_illustrative_120_validator_windows.tsv',[windows[r['source_window_id']] for r in selected])
    mode={(r['event_id'],r['side']):r for r in rows('data/timeout/mode_exceedance.tsv')}
    stats={(r['event_id'],r['side']):r for r in rows('data/timeout/window_statistics.tsv')}
    records=[]
    for row in rows('data/timeout/primary_comparison.tsv'):
        event=row['event_id']
        record={k:row[k] for k in ('event_id','release_time_utc','changes_seconds','buffer_hours_each_side','window_blocks_each_side')}
        for side in ('before','after'):
            s,m=stats[event,side],mode[event,side]
            for k in ('start_height','end_height','interval_count','active_validator_counts','stddev_population_seconds','variance_seconds_squared'):
                record[f'{side}_{k}']=s[k]
            record[f'{side}_ge2mode_percent']=m['ge2mode_percent']
        record['after_variance_increased']=float(stats[event,'after']['variance_seconds_squared'])>float(stats[event,'before']['variance_seconds_squared'])
        record['after_modal_rate_increased']=float(mode[event,'after']['ge2mode_percent'])>float(mode[event,'before']['ge2mode_percent'])
        records.append(record)
    write('table8_filtered_timeout_comparison.tsv',records)
    print(f'Eight table companions written to {OUT}')


if __name__=='__main__':
    main()
