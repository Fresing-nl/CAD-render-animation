import pickle,sys,re,collections
S='/tmp/claude-0/s/130333279597/scratchpad/'
def kind(m):
    run,z,state,br,what,sha,at,c,u=m; w=' '.join(what)
    if re.search(r'wind_speed_ten|drag_is_no_slower|menu_draws_fast|thinning_is_quick|2\.035893',w): return 'speed limit'
    if re.search(r'jobs_left_by_an_earlier|second_window_started_later',w): return 'calendar date'
    if z=='R:liftdrawing' and '12/13' in w or z=='R:switch' and '21/23' in w or z=='R:quiet' and '146/148' in w or z=='R:names' and '16/19' in w or z=='R:lessoni' and re.search('32/38|3[3-7]/38',w) or 'refusals_word_for_word' in w or (z.endswith('0585g.py') and sha=='e3e08699c'): return 'chance (same test green on the same code elsewhere)'
    if state=='green later': return 'chance (went green on a re-run)'
    return 'REAL'
if __name__=='__main__':
    for l in sys.argv[1:]:
        d=pickle.load(open(S+f'r3-{l}.pkl','rb')); 
        print('==',l,'missed',collections.Counter(map(kind,d['miss'])).most_common(),'| caught',collections.Counter(map(kind,d['caught'])).most_common(), '| runs with a real red caught',len({m[0] for m in d['caught'] if kind(m)=='REAL'}),'runs with a real miss',len({m[0] for m in d['miss'] if kind(m)=='REAL'}),'of which the run stayed red anyway',len({m[0] for m in d['miss'] if kind(m)=='REAL'}&{m[0] for m in d['caught'] if kind(m)=='REAL'}))
        for m in d['miss']:
            if kind(m)=='REAL': print('   ',m[1],m[5],m[3][:30],m[6][5:16],str(m[4])[:150])
