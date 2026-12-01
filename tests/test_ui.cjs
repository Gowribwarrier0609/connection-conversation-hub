// AI-authored DOM contract tests. No real browser or computer interaction.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

module.exports = async function runUIContracts() {
  class Element {
    constructor(tag) { this.tagName=tag;this.children=[];this.value='';this.listeners={};this.checked=false;this.textContent='';this.dataset={}; }
    append(...items) { for(const item of items){this.children.push(item);if(this.tagName==='select'&&this.children.length===1)this.value=item.value;} }
    replaceChildren(...items){this.children=[];if(this.tagName==='select')this.value='';this.append(...items);}
    get options(){return this.children;}
    addEventListener(name,fn){(this.listeners[name] ||= []).push(fn);}
    setAttribute(){} scrollIntoView(){}
    async fire(name){for(const fn of this.listeners[name]||[])await fn({preventDefault(){}});}
  }
  const elements=new Map();
  const get=id=>{if(!elements.has(id))elements.set(id,new Element(id.includes('contact')||id==='filter-company'||id==='filter-status'?'select':'div'));return elements.get(id);};
  get('deadline-window').value='14';get('stale-window').value='30';get('use-history').checked=true;
  const fixture={version:2,token:'local-test-only',today:'2026-11-02',ai_ready:true,model:'fixture',pending_drafts:[],notes:[],
    companies:[{id:'n',name:'Northstar',priority:1,context:'',deadline:null,reasons:[]},{id:'c',name:'Cedar',priority:2,context:'',deadline:null,reasons:[]}],
    contacts:[{id:'maya',company_id:'n',name:'Maya',context:'Maya context',role:'Lead'},{id:'samira',company_id:'c',name:'Samira',context:'Samira context',role:'Manager'}],
    actions:[{id:1,text:'Send outline',company_id:'n',company_name:'Northstar',target_contact_id:'maya',target_name:'Maya',source_contact_name:'Maya',status:'open',due_date:null,evidence:'Agreed',source_note:'Agreed',source_date:'2026-11-02',actor:'user',time_window:'next month',uncertainty:'No exact day was agreed.'},
      {id:2,text:'Await query response',company_id:'c',company_name:'Cedar',target_contact_id:'samira',target_name:'Samira',source_contact_name:'Samira',status:'waiting',due_date:null,evidence:'Asked',source_note:'Asked',source_date:'2026-11-02'}]};
  let suggestionResolve, confirmResult=true;
  const fetch=async(url,options)=>{
    if(url.startsWith('/api/state'))return {ok:true,json:async()=>structuredClone(fixture)};
    if(url==='/api/suggest')return await new Promise(resolve=>suggestionResolve=resolve);
    if(url==='/api/action-status')return {ok:true,json:async()=>({updated:true})};
    throw Error('Unexpected mocked request '+url);
  };
  const context=vm.createContext({document:{getElementById:get,createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text})},window:{addEventListener(){}},fetch,structuredClone,confirm:()=>confirmResult,console});
  new vm.Script(fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf8')).runInContext(context);
  await new Promise(resolve=>setImmediate(resolve));
  const passed=[];
  assert.match(get('tracker-count').textContent,/Showing 2 of 2.*no filters/);passed.push('all actions visible by default');
  const textOf=el=>[el.textContent,...(el.children||[]).map(textOf)].join(' ');
  const tracker=textOf(get('approved'));assert.match(tracker,/Timing as written: next month/);assert.match(tracker,/No exact day was agreed\./);assert.doesNotMatch(tracker,/Who acts/);assert.equal(tracker.split('No exact day was agreed.').length-1,1);passed.push('tracker shows timing under Due, the uncertainty note once, and no actor line');
  get('filter-company').value='c';await get('filter-company').fire('change');assert.match(get('tracker-count').textContent,/Showing 1 of 2/);passed.push('company filter');
  get('contact').value='maya';await get('contact').fire('change');assert.equal(get('filter-company').value,'c');assert.match(get('tracker-count').textContent,/Showing 1 of 2/);passed.push('capture contact does not change tracker filters');
  await get('clear-filters').fire('click');assert.match(get('tracker-count').textContent,/Showing 2 of 2/);passed.push('clear filters restores all');
  get('filter-status').value='waiting';await get('filter-status').fire('change');assert.match(get('tracker-count').textContent,/Showing 1 of 2/);passed.push('waiting-status filter');
  await get('clear-filters').fire('click');get('filter-contact').value='samira';await get('filter-contact').fire('change');assert.match(get('tracker-count').textContent,/Showing 1 of 2/);passed.push('connection filter');
  await get('clear-filters').fire('click');get('filter-search').value='outline';await get('filter-search').fire('input');assert.match(get('tracker-count').textContent,/Showing 1 of 2/);passed.push('text filter');
  get('contact').value='samira';await get('contact').fire('change');await get('load-example').fire('click');assert.match(get('note-text').value,/Samira/);assert.doesNotMatch(get('note-text').value,/Maya/);passed.push('sample matches selected contact');
  const pending=get('suggest').fire('click');await new Promise(resolve=>setImmediate(resolve));
  get('contact').value='maya';await get('contact').fire('change');
  suggestionResolve({ok:true,json:async()=>({items:[{question:'Old Samira question?',rationale:'Old context',source_id:'contact:samira',quote:'Samira context'}],sources:[],model:'fixture',seconds:0,attempts:1})});
  await pending;assert.match(get('status').textContent,/Previous results were not displayed/);passed.push('stale async results suppressed');
  fixture.notes=[{id:'saved-note',contact_id:'maya',date:'2026-11-01',text:'Saved synthetic conversation.'}];
  const savedDraft={id:'review-maya',contact_id:'maya',input:{date:'2026-11-01',text:'Saved synthetic conversation.'},result:{items:[],model:'fixture'},review:[
    {index:null,text:'Edited proposal',selected:true,company_id:'c',target_contact_id:'samira',target_name:'Samira',status:'open',time_window:'next month',uncertainty:'Only if confirmed'},
    {index:null,text:'Excluded proposal',selected:false,company_id:'n',target_contact_id:'maya',status:'waiting'}]};
  fixture.pending_drafts=[savedDraft,{...structuredClone(savedDraft),id:'review-samira',contact_id:'samira'}];
  await vm.runInContext('refresh()',context);
  assert.match(textOf(get('pending')),/Saved reviews for Maya/);
  assert.doesNotMatch(textOf(get('pending')),/Resume: Samira/);
  assert.match(textOf(get('pending')),/1 saved review\(s\) for other contacts/);
  passed.push('saved reviews grouped by capture contact');
  const noteCard=get('history').children[0];
  await noteCard.children.find(x=>x.textContent==='Open note').fire('click');
  assert.equal(get('contact').value,'maya');assert.equal(get('note-date').value,'2026-11-01');
  assert.equal(get('note-text').value,'Saved synthetic conversation.');
  passed.push('saved note reopens original date text and source contact');
  get('note-text').value='Unsaved new note';await get('note-text').fire('input');
  confirmResult=false;
  await noteCard.children.find(x=>x.textContent==='Open note').fire('click');
  assert.equal(get('note-text').value,'Unsaved new note');
  await noteCard.children.find(x=>x.textContent==='Resume saved review').fire('click');
  assert.equal(get('note-text').value,'Unsaved new note');
  passed.push('cancelling note replacement preserves unsaved capture');
  confirmResult=true;
  await noteCard.children.find(x=>x.textContent==='Resume saved review').fire('click');
  assert.equal(vm.runInContext('reviewRows[0].text',context),'Edited proposal');
  assert.equal(vm.runInContext('reviewRows[0].target_contact_id',context),'samira');
  assert.equal(vm.runInContext('reviewRows[1].selected',context),false);
  assert.equal(get('filter-search').value,'outline');
  passed.push('note-linked review restores edits and selection without changing tracker filters');
  get('note-text').value='Active review note';
  await noteCard.children.find(x=>x.textContent==='Open note').fire('click');
  assert.equal(get('note-text').value,'Active review note');
  assert.match(get('status').textContent,/Save and close/);
  passed.push('opening another note cannot overwrite an active review');
  return {passed:passed.length,checks:passed,scope:'Isolated mocked DOM contracts, not browser rendering or live inference.'};
};

if(require.main===module)module.exports().then(result=>console.log(JSON.stringify(result,null,2))).catch(error=>{console.error(error);process.exitCode=1;});
