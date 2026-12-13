"""Task 0677: the picture table – kind, version taken, verdict (retake / check / keep) and why, grouped by the window
a retake is made in. Reads pictures.json (pictures.py) and compare.json (compare.py). Writes pictures.md."""
import json, re
d = json.load(open('tasks/0677/pictures.json')); cmp = json.load(open('tasks/0677/compare.json'))
def n(v): return int(v.split('.')[2])
WINDOW = re.compile(r'^(settings_|first_setup_|dialog_|form_|help_menu|quiet_|left_|usage_|hub_card|learning_list|'
                    r'learn_|setup_|search_window|measure_menu|lead_motions_|instructions_step|material_picker|make_strip|'
                    r'workspace_stars|use_new_looks|look_fresing_light|blender_switch|render_view_window|app_after_import|'
                    r'backups_window|gear_window|own_gear_window|xviews_window|lifting_plan_|maker_.*\.png|web3d_motions|'
                    r'window_import|panel_update|panel_top_workspace)')
rows = []
for r in d['rows']:
    name = r['pic'][4:]; v = n(r['version'])
    if name in cmp:
        kind = 'side panel'
        c = cmp[name]
        verdict = {'same': 'keep', 'small': 'keep'}.get(c['verdict'], 'retake')
        why = f"retaken now: {c['differ']:.0%} of pixels differ ({c['old']} -> {c['new']})"
    elif name.startswith(('panel_', 'sidebar_', 'step_bars', 'pick_row', 'lead_bars')):
        kind = 'side panel'
        if v < 440: verdict, why = 'retake', 'taken before 0.2.440: the side panel\'s look (0481a: bars, shaded rows, green line)'
        else: verdict, why = 'check', 'taken at 0.2.440 or later in another mode – not retaken here'
    elif WINDOW.match(name) or (name.startswith('view_') and name.endswith('.png')):
        kind = 'window' if not name.startswith('view_') else '3D view'
        if name.startswith('settings_') and v < 513:
            verdict, why = 'retake', 'tab strip says "Colours"; since 0.2.513 (0549b) it is "Look"'
        elif v < 440:
            verdict, why = 'retake', 'taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later)'
        elif kind == '3D view' and v < 481:
            verdict, why = 'check', 'before the header\'s level row (0.2.481, 0553b) – retake if the header shows'
        else:
            verdict, why = 'keep', 'taken after the look changes'
    else:
        kind = 'render'
        verdict, why = 'keep', 'a render: the UI look does not show; retake only when its feature\'s look changed'
    rows.append(dict(name=name, kind=kind, version=r['version'], verdict=verdict, why=why, where=r['where']))
json.dump(rows, open('tasks/0677/pictures_table.json', 'w'), indent=1)
import collections
c = collections.Counter((x['kind'], x['verdict']) for x in rows)
with open('tasks/0677/pictures.md', 'w') as f:
    f.write('# Task 0677 – every guide picture: retake / check / keep\n\nMade by `tasks/0677/table.py` (14 Dec 2026, app 0.2.523). '
            '"retaken now" = `tools/guide_screens.py` panels mode run on the 4-core web machine (Linux, xvfb, real Blender 5.2.3), '
            'compared pixel by pixel with `tasks/0677/compare.py`.\n\n')
    f.write('| kind | retake | check | keep |\n| --- | --- | --- | --- |\n')
    for k in ('side panel', 'window', '3D view', 'render'):
        f.write(f"| {k} | {c[(k,'retake')]} | {c[(k,'check')]} | {c[(k,'keep')]} |\n")
    for verdict in ('retake', 'check'):
        f.write(f'\n## {verdict}\n\n| picture | kind | taken at | used in | why |\n| --- | --- | --- | --- | --- |\n')
        for x in sorted(rows, key=lambda x: (x['kind'], x['name'])):
            if x['verdict'] == verdict:
                f.write(f"| {x['name']} | {x['kind']} | {x['version']} | {', '.join(w.replace('.md','') for w in x['where'])} | {x['why']} |\n")
    f.write('\n## keep\n\n' + ', '.join(f"{x['name']} ({x['version'].split('.')[2]})" for x in rows if x['verdict'] == 'keep') + '\n')
print(sorted(c.items()))
