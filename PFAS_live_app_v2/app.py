from scenarios import SCENARIOS
import streamlit as st
import pandas as pd
import requests, secrets, hmac, hashlib, io, qrcode
from urllib.parse import urlencode
st.set_page_config(page_title='PFAS | You are the regulator',page_icon='💧',layout='wide')
try:
    base=st.secrets['SUPABASE_URL'].rstrip('/')+'/rest/v1/'
    key=st.secrets['SUPABASE_SERVICE_KEY']; public=st.secrets['PUBLIC_URL'].rstrip('/')
    password=st.secrets['PRESENTER_PASSWORD']
except Exception:
    st.error('Configure the four deployment secrets as described in README.md.'); st.stop()
headers={'apikey':key,'Authorization':'Bearer '+key,'Content-Type':'application/json'}
def db(method,table,params=None,data=None):
    r=requests.request(method,base+table,headers={**headers,'Prefer':'return=representation'},params=params,json=data,timeout=15)
    r.raise_for_status(); return r.json() if r.content else []
def token_hash(t): return hashlib.sha256(t.encode()).hexdigest()
def limit(twi,bw,water,allocation): return twi*bw*allocation/700/water
st.title('You are the regulator')
st.subheader('What PFAS limit would you set?')
st.caption('Scientific teaching exercise · PFAS-4 = PFOA + PFOS + PFHxS + PFNA')
mode=st.query_params.get('mode','participant'); sid=st.query_params.get('session','')
try:
    if mode=='presenter':
        entered=st.text_input('Presenter password',type='password')
        if not hmac.compare_digest(entered,password): st.stop()
        st.header('Presentation sessions')
        name=st.text_input('New session name','PFAS workshop')
        if st.button('Create session'):
            new=secrets.token_urlsafe(12); db('POST','sessions',data={'id':new,'name':name[:120]}); st.query_params['session']=new; st.rerun()
        sessions=db('GET','sessions',{'select':'id,name,active','order':'created_at.desc','limit':100})
        if not sessions: st.info('Create your first session.'); st.stop()
        ids=[s['id'] for s in sessions]; labels={s['id']:s['name']+' · '+s['id'][:6] for s in sessions}
        chosen=st.selectbox('Session',ids,index=ids.index(sid) if sid in ids else 0,format_func=lambda x:labels[x])
        if chosen!=sid: st.query_params['session']=chosen; st.rerun()
        session=next(s for s in sessions if s['id']==sid)
        link=public+'/?'+urlencode({'session':sid})
        a,b=st.columns([1,3]); buf=io.BytesIO(); qrcode.make(link).save(buf,format='PNG'); a.image(buf.getvalue(),width=220); a.download_button('Download QR code',buf.getvalue(),'pfas-qr.png','image/png'); b.markdown('### Join the activity'); b.code(link,language=None); b.link_button('Open participant view',link)
        if st.button('Close submissions' if session['active'] else 'Reopen submissions'):
            db('PATCH','sessions',{'id':'eq.'+sid},{'active':not session['active']}); st.rerun()
        st.caption('Open' if session['active'] else 'Closed')
        @st.fragment(run_every='3s')
        def dashboard():
            rows=[]; offset=0
            try:
                while True:
                    batch=db('GET','responses',{'session_id':'eq.'+sid,'select':'created_at,basis,twi,bw,water,allocation,result','order':'created_at.asc,id.asc','limit':500,'offset':offset}); rows.extend(batch)
                    if len(batch)<500: break
                    offset+=500
            except requests.RequestException: st.warning('Database unavailable; retrying automatically.'); return
            st.header('Live audience results')
            df=pd.DataFrame(rows,columns=['created_at','basis','twi','bw','water','allocation','result'])
            st.metric('Total responses',len(df))
            if df.empty: st.info('Waiting for submissions.'); return
            st.bar_chart(df['basis'].value_counts(),x_label='Selected toxicological basis',y_label='Responses')
            df['effective_tdi_ng_kg_day']=df['twi']/7
            st.caption('Results are separated by toxicological basis; mixture and individual compound concentrations are not pooled.')
            for basis, group in df.groupby('basis'):
                st.subheader(SCENARIOS[basis][0] if basis in SCENARIOS else basis)
                v=group['result'].astype(float)
                cols=st.columns(5)
                for col,label,value in zip(cols,['Responses','Mean','Median','Minimum','Maximum'],[len(v),v.mean(),v.median(),v.min(),v.max()]): col.metric(label,str(value) if label=='Responses' else f'{value:.2f} ng/L')
                st.bar_chart(v.value_counts(bins=5,sort=False).rename('Responses').set_axis([str(x) for x in v.value_counts(bins=5,sort=False).index]),x_label='Calculated concentration (ng/L)',y_label='Responses')
            st.dataframe(df,use_container_width=True,hide_index=True)
            st.download_button('Export CSV',df.to_csv(index=False),'pfas-results.csv','text/csv')
        dashboard()
    else:
        if not sid: st.info('Open the session link or scan the presenter’s QR code.'); st.stop()
        sessions=db('GET','sessions',{'id':'eq.'+sid,'select':'name,active'})
        if not sessions: st.error('Session not found.'); st.stop()
        st.caption(sessions[0]['name']); st.markdown('Choose hypothetical exposure assumptions, not your personal measurements.')
        basis=st.selectbox('Choose the toxicological basis',list(SCENARIOS),format_func=lambda x:SCENARIOS[x][0])
        label,tdi,effect,reference=SCENARIOS[basis]
        twi=tdi*7
        st.caption(effect)
        st.write(f'TWI: {twi:.4g} ng/kg/week' if basis=='EFSA' else f'Effective TDI: {tdi:.4g} ng/kg/day (after uncertainty factors)')
        bw=st.slider('Reference body weight (kg)',40,100,70)
        water=st.slider('Daily water consumption (L/day)',0.5,4.0,2.0,0.1)
        allocation=st.slider('Allocation to drinking water (%)',0,100,20 if basis=='EFSA' else 10,key='allocation_'+basis)
        result=limit(twi,bw,water,allocation)
        st.metric('Calculated '+('PFAS-4' if basis=='EFSA' else basis)+' concentration',f'{result:.2f} ng/L')
        st.bar_chart(pd.Series({'Your scenario':result,**({'Denmark':2.0,'Sweden':4.0} if basis=='EFSA' else {'Australia':float(reference)})},name='ng/L'))
        st.latex(r'C_{DW}=\frac{TWI\times BW\times AF}{7\times IR}' if basis=='EFSA' else r'C_{DW}=\frac{TDI\times BW\times AF}{IR}')
        st.caption('AF is a fraction in the equation. Australian values apply to individual compounds, not PFAS-4. This is an illustrative calculation, not a safety determination.')
        st.markdown('[EFSA scientific assessment (2020)](https://doi.org/10.2903/j.efsa.2020.6223)')
        st.markdown('[NHMRC Australian guidelines (2025)](https://guidelines.nhmrc.gov.au/australian-drinking-water-guidelines/part-5/physical-chemical-characteristics/cas-numbers-1763-23-1-pfos-335-67-1-pfoa-355-46-4-pfhxs)')
        if 'anonymous_token' not in st.session_state: st.session_state.anonymous_token=secrets.token_urlsafe(32)
        if st.button('Submit / update my scenario',disabled=not sessions[0]['active']):
            # Database trigger enforces session status and calculates result independently.
            r=requests.post(base+'responses',headers={**headers,'Prefer':'resolution=merge-duplicates,return=minimal'},params={'on_conflict':'session_id,participant_hash'},json={'session_id':sid,'participant_hash':token_hash(st.session_state.anonymous_token),'basis':basis,'twi':twi,'bw':bw,'water':water,'allocation':allocation},timeout=15)
            r.raise_for_status(); st.success('Scenario submitted. Submitting again replaces your response in this browser session.')
except requests.RequestException:
    st.error('Could not complete the database request. Check configuration or try again. A session may have been closed.')
