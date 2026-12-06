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
  let suggestionResolve, failStatus=false, confirmResult=true, failExtraction=false, failSave=false;
  const captureRequests=[];const avoidRequests=[];const suggestBodies=[];
  const ratings=[];let failRating=false;
  let holdExtract=null,planFail=false,planReply={long:true,sections:['a','b'],seconds_limit:180};const planRequests=[];
  const dateRequests=[];const timers=[];let suggestDateReply=async()=>({suggestion:null});
  const peopleCalls=[];let peopleReply=async()=>({});
  const fetch=async(url,options)=>{
    if(url==='/api/topic-feedback'){if(failRating)return {ok:false,json:async()=>({error:'Synthetic rating failure'})};ratings.push(JSON.parse(options.body));return {ok:true,json:async()=>({saved:true})};}
    if(url.startsWith('/api/contact/')||url.startsWith('/api/company/')){const body=JSON.parse(options.body);peopleCalls.push({url,body});const out=await peopleReply(url,body);return out.__error?{ok:false,json:async()=>({error:out.__error})}:{ok:true,json:async()=>out};}
    if(url==='/api/suggest-date'){const body=JSON.parse(options.body);dateRequests.push(body);return {ok:true,json:async()=>await suggestDateReply(body)};}
    if(url.startsWith('/api/state'))return {ok:true,json:async()=>structuredClone(fixture)};
    if(url==='/api/suggest'){suggestBodies.push(JSON.parse(options.body));return await new Promise(resolve=>suggestionResolve=resolve);}
    if(url==='/api/action-status'){
      if(failStatus)return {ok:false,json:async()=>({error:'Synthetic save failure'})};
      const body=JSON.parse(options.body);
      fixture.actions.find(a=>a.id===body.id).status=body.status;
      return {ok:true,json:async()=>({updated:true})};
    }
    if(['/api/save-note','/api/extract','/api/manual-draft','/api/approve'].includes(url)){
      const body=JSON.parse(options.body);captureRequests.push({url,body});
      if(url==='/api/extract'&&holdExtract)await holdExtract;
      if(url==='/api/save-note'){
        if(failSave)return {ok:false,json:async()=>({error:'Synthetic note save failure'})};
        const exists=fixture.notes.some(n=>n.contact_id===body.contact_id&&n.date===body.date&&n.text===body.text.trim());
        if(!exists)fixture.notes.push({...body,text:body.text.trim(),id:'capture-note'});
        return {ok:true,json:async()=>({reused:exists})};
      }
      if(url==='/api/extract'&&failExtraction)return {ok:false,json:async()=>({error:'AI unavailable for this test'})};
      if(url==='/api/approve'){
        fixture.actions.push(...body.items.map((item,i)=>({...item,id:100+i,source_contact_name:'Maya',company_name:'Northstar'})));
        fixture.pending_drafts=[];
        return {ok:true,json:async()=>({saved:body.items.length,note_reused:true})};
      }
      const manual=url==='/api/manual-draft';
      const draft={id:'capture-review',contact_id:body.contact_id,input:body,result:{items:[],complete:true,mode:manual?'manual':'fixture'},review:manual?[]:[
        {index:null,text:'First proposal',selected:true,company_id:'n',target_contact_id:'maya',target_name:'Maya',status:'open'},
        {index:null,text:'Second proposal',selected:true,company_id:'n',target_contact_id:null,target_name:'',status:'waiting'}]};
      fixture.pending_drafts=[structuredClone(draft)];
      return {ok:true,json:async()=>({draft})};
    }
    if(url==='/api/avoid-topic'){
      const body=JSON.parse(options.body);avoidRequests.push({url,body});
      if(body.topic==='boom')return {ok:false,json:async()=>({error:'Synthetic topic failure'})};
      fixture.avoid_topics=fixture.avoid_topics||[];
      const known=fixture.avoid_topics.find(x=>x.contact_id===body.contact_id&&x.topic.toLowerCase()===body.topic.toLowerCase());
      if(!known)fixture.avoid_topics.push({id:50+fixture.avoid_topics.length,contact_id:body.contact_id,topic:body.topic});
      return {ok:true,json:async()=>({id:1,topic:known?known.topic:body.topic,added:!known})};
    }
    if(url==='/api/avoid-topic/remove'){
      const body=JSON.parse(options.body);avoidRequests.push({url,body});
      fixture.avoid_topics=fixture.avoid_topics.filter(x=>x.id!==body.id);
      return {ok:true,json:async()=>({removed:true})};
    }
    if(url==='/api/note-plan'){planRequests.push(JSON.parse(options.body));if(planFail)return {ok:false,json:async()=>({error:'Synthetic plan failure'})};return {ok:true,json:async()=>planReply};}
    throw Error('Unexpected mocked request '+url);
  };
  const makeContext=()=>vm.createContext({document:{getElementById:get,createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text})},window:{addEventListener(){}},setTimeout:fn=>{timers.push(fn);return timers.length;},clearTimeout:id=>{if(id)timers[id-1]=null;},fetch,structuredClone,confirm:()=>confirmResult,console});
  const context=makeContext();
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
  const runSuggest=async(sources,items,warnings,extra={})=>{const click=get('suggest').fire('click');await new Promise(resolve=>setImmediate(resolve));suggestionResolve({ok:true,json:async()=>({items,warnings,sources,model:'fixture',seconds:0,attempts:1,...extra})});await click;return textOf(get('suggestions'));};
  const detailSources=[{id:'contact:maya',text:'Maya; Lead; Maya context'},{id:'company:n',text:'Northstar; context'}];
  const oneQuestion=[{question:'What does evidence-based pilot evaluation look like for your team?',rationale:'Her details list it as an interest.',source_id:'contact:maya',quote:'Maya context'}];
  get('contact').value='maya';await get('contact').fire('change');
  let shown=await runSuggest(detailSources,oneQuestion,['Check this question: it mentions a past hire.']);
  assert.match(shown,/No conversation history is recorded for this contact\. Using contact and company details only\./);assert.match(shown,/Contact details/);assert.match(shown,/Company details/);assert.match(shown,/Contact details · used by a question/);assert.match(shown,/Company details · not cited/);assert.match(shown,/Check this question/);passed.push('suggestions label their context and say when there is no history');
  get('use-history').checked=false;shown=await runSuggest(detailSources,oneQuestion,[]);assert.match(shown,/History is off\. Using contact and company details only\./);get('use-history').checked=true;passed.push('suggestions say when history is off');
  shown=await runSuggest([...detailSources,{id:'note:maya-2',date:'2026-11-26',text:'Maya said headcount is uncertain.'}],[{question:'Once headcount is clearer, what would the process look like?',rationale:'Follows the note.',source_id:'note:maya-2',quote:'headcount is uncertain'}],[]);assert.doesNotMatch(shown,/No conversation history|History is off/);assert.match(shown,/Conversation note · 2026-11-26 · used by a question/);passed.push('suggestions with notes show the note as cited context');
  const actionSources=[...detailSources,{id:'action:7',status:'waiting',date:'2026-11-11',text:'Waiting for response: Wait for Maya to review my outline.'},{id:'action:8',status:'open',text:'To do: Send Maya an example.'}];
  const actionQuestion=[{question:'Would you still be open to reviewing the outline, as you offered?',rationale:'A waiting thread records the offer.',source_id:'action:7',quote:'Wait for Maya to review my outline.'}];
  shown=await runSuggest(actionSources,actionQuestion,[]);
  for(const expected of ['No conversation notes are recorded for this contact. Using contact and company details and your tracker actions.','Including 2 open or waiting actions from your tracker.','Waiting for response · tracker action · from note 2026-11-11 · used by a question','To do · tracker action · not cited'])assert.ok(shown.includes(expected),expected);
  assert.ok(!shown.includes('Using contact and company details only.'));passed.push('suggestions label tracker actions by status and say how many were used');
  shown=await runSuggest([...detailSources,actionSources[2]],oneQuestion,[]);assert.ok(shown.includes('Including 1 open or waiting action from your tracker.'));passed.push('a single action is counted in the singular');
  const olderSources=[...detailSources,{id:'note:p-9',date:'2026-11-24',text:'Priya said the vendor decision moved to next quarter.'},{id:'note:p-2',date:'2026-07-27',text:'Priya said she would introduce me to her analytics lead after the summer.',reason:'Source of your waiting action: "Wait for Priya to introduce me to her analytics lead"'}];
  shown=await runSuggest(olderSources,[{question:'Would now be a good time for the introduction?',rationale:'An older note records the offer.',source_id:'note:p-2',quote:'she would introduce me to her analytics lead after the summer'}],[]);
  assert.ok(shown.includes('Why this older note was included: Source of your waiting action: "Wait for Priya to introduce me to her analytics lead"'));
  assert.equal(shown.split('Why this older note was included').length-1,1);passed.push('an older note shows why it was included and recent notes show no reason');
  // Issue #6, part C: topics not to raise.
  get('contact').value='maya';await get('contact').fire('change');
  assert.match(textOf(get('avoid-list')),/No topics marked for Maya\./);
  get('avoid-input').value='   ';await get('avoid-add').fire('click');assert.equal(avoidRequests.length,0);assert.match(get('status').textContent,/Type a topic first\./);assert.match(textOf(get('avoid-status')),/Type a topic first\./);assert.match(get('avoid-status').className,/error-text/);
  get('avoid-input').value='the reorg';await get('avoid-add').fire('click');
  assert.deepEqual(avoidRequests[0],{url:'/api/avoid-topic',body:{contact_id:'maya',topic:'the reorg'}});
  assert.equal(get('avoid-input').value,'');assert.match(textOf(get('avoid-status')),/Added "the reorg"\. The AI provider will be told not to raise it, and any question that still uses its words is left out\./);assert.doesNotMatch(get('avoid-status').className,/error-text/);assert.match(textOf(get('avoid-list')),/the reorg/);assert.match(textOf(get('avoid-list')),/Remove/);
  get('avoid-input').value='The Reorg';await get('avoid-add').fire('click');assert.match(get('status').textContent,/already on the list/);assert.match(textOf(get('avoid-status')),/"the reorg" is already on the list\./);assert.equal(fixture.avoid_topics.length,1);
  get('contact').value='samira';await get('contact').fire('change');assert.equal(get('avoid-status').textContent,'','the message belongs to the contact it was about');assert.match(textOf(get('avoid-list')),/No topics marked for Samira\./);assert.doesNotMatch(textOf(get('avoid-list')),/the reorg/);
  get('contact').value='maya';await get('contact').fire('change');
  shown=await runSuggest(detailSources,oneQuestion,['1 question was left out because it mentions a topic you marked do not raise: the reorg.'],{avoided_topics:['the reorg']});
  assert.match(shown,/Avoiding 1 topic you marked do not raise: the reorg\./);assert.match(shown,/1 question was left out because it mentions a topic you marked do not raise: the reorg\./);
  shown=await runSuggest(detailSources,oneQuestion,[],{avoided_topics:[]});assert.doesNotMatch(shown,/Avoiding/);
  const removeButton=get('avoid-list').children[0].children[1];await removeButton.fire('click');
  assert.deepEqual(avoidRequests.at(-1).body,{id:50});assert.match(textOf(get('avoid-list')),/No topics marked for Maya\./);assert.match(textOf(get('avoid-status')),/Removed "the reorg"\./);
  get('avoid-input').value='boom';await get('avoid-add').fire('click');assert.match(textOf(get('avoid-status')),/Synthetic topic failure/);assert.match(get('avoid-status').className,/error-text/);
  passed.push('topics not to raise can be added, listed per contact, de-duplicated and removed; suggestions say what was avoided and when a question was left out');
  assert.ok(fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8').includes('Topics not to raise with this contact'));
  // Issue #6, part D: optional conversation purpose.
  const pageHtml=fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8');
  for(const label of ['No specific purpose','Get to know them','Follow up on something we discussed','Ask about a role or application'])assert.ok(pageHtml.includes('>'+label+'</option>'),label);
  assert.equal((pageHtml.match(/<option value="(get_to_know|follow_up|role)"/g)||[]).length,3);
  get('purpose').value='';suggestBodies.length=0;
  shown=await runSuggest(detailSources,oneQuestion,[]);assert.ok(!('purpose' in suggestBodies[0]),'no purpose is sent by default');assert.doesNotMatch(shown,/Purpose:/);
  get('purpose').value='follow_up';
  shown=await runSuggest(detailSources,[],['No saved conversation to follow up on.'],{purpose:'follow_up',purpose_label:'Follow up on something we discussed'});
  assert.equal(suggestBodies.at(-1).purpose,'follow_up');assert.match(shown,/Purpose: Follow up on something we discussed\./);assert.match(shown,/No saved conversation to follow up on\./);assert.match(shown,/Not enough saved context/);
  get('purpose').value='role';
  shown=await runSuggest(detailSources,oneQuestion,[],{purpose:'role',purpose_label:'Ask about a role or application',avoided_topics:['the reorg']});
  assert.equal(suggestBodies.at(-1).purpose,'role');assert.match(shown,/Purpose: Ask about a role or application\./);assert.match(shown,/Avoiding 1 topic/);
  get('purpose').value='';passed.push('the optional purpose is sent only when chosen and shown above the questions, with the follow-up notice');
  // Issue #6, part E: question kinds and the same-kind note.
  const kindQuestions=[{question:'Q one?',kind:'follow_up',rationale:'R.',source_id:'contact:maya',quote:'Maya context'},{question:'Q two?',kind:'clarify',rationale:'R.',source_id:'contact:maya',quote:'Maya context'},{question:'Q three?',kind:'perspective',rationale:'R.',source_id:'contact:maya',quote:'Maya context'},{question:'Q four?',kind:'next_step',rationale:'R.',source_id:'contact:maya',quote:'Maya context'}];
  shown=await runSuggest(detailSources,kindQuestions,[]);
  for(const label of ['Follow up','Clarify','Their view','Next step'])assert.ok(shown.includes(label),label);
  shown=await runSuggest(detailSources,[{...kindQuestions[0],kind:undefined},{...kindQuestions[1],kind:'unknown_kind'}],[]);
  assert.doesNotMatch(shown,/Follow up|Clarify|Their view|Next step/);
  shown=await runSuggest(detailSources,oneQuestion,[]);assert.doesNotMatch(shown,/Follow up|Clarify|Their view|Next step/,'an older reply without kinds shows no tag');
  shown=await runSuggest(detailSources,kindQuestions.slice(0,1).concat(kindQuestions.slice(0,1),kindQuestions.slice(0,1)),['All three questions are the same kind (follow up). Check whether another angle is worth asking.']);
  assert.match(shown,/All three questions are the same kind \(follow up\)\. Check whether another angle is worth asking\./);
  passed.push('question kinds show as small tags (unknown or missing kinds show none) and the same-kind note is displayed');
  {
  const boxHtml=fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8');
  for(const needed of ['this list is sent to the AI provider with the request','The model is told not to raise these topics',"any question that still uses a topic's words is left out",'placeholder="For example: the reorg"','Use the word your notes use'])assert.ok(boxHtml.includes(needed),needed);
  for(const gone of ['kept on this computer','will not raise','a sensitive project'])assert.ok(!boxHtml.includes(gone),gone);
  passed.push('the topics box says the list goes to the AI provider, what the model is told and what happens to a question that still uses a topic, with a one-keyword example');
  }
  const sentWarning='Check this question: it says something was sent, shared or received that its source does not state. Would you still be open to reviewing the one-page pilot evaluation outline I sent?';
  shown=await runSuggest(actionSources,[{...actionQuestion[0],question:'Would you still be open to reviewing the one-page pilot evaluation outline I sent?'}],[sentWarning]);
  assert.ok(shown.includes(sentWarning));assert.ok(shown.includes('outline I sent?'),'the flagged question is still shown');passed.push('a sent, shared or received claim is shown as a review warning and the question is kept');
  assert.ok(fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8').includes('Include prior conversation history and open actions'));passed.push('the history checkbox mentions open actions');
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
  // Issue #5: different source and target, plus an unlinked name matching a real contact.
  fixture.actions[1].source_contact_name='Maya';
  fixture.actions.push({id:3,text:'Ask unconfirmed colleague',company_id:'n',company_name:'Northstar',
    target_contact_id:null,target_name:'Samira',source_contact_name:'Maya',status:'open',due_date:null,
    evidence:'An unconfirmed colleague',source_note:'An unconfirmed colleague',source_date:'2026-11-02'});
  await get('clear-filters').fire('click');await vm.runInContext('refresh()',context);
  assert.match(get('tracker-count').textContent,/Showing 3 of 3.*no filters/);
  get('contact').value='samira';await get('contact').fire('change');
  assert.match(get('tracker-count').textContent,/Showing 3 of 3.*no filters/);
  passed.push('all approved items across companies remain visible when capture contact changes');
  const rows=()=>get('approved').children[0].children[1].children;
  const actionRow=text=>rows().find(r=>textOf(r.children[0]).includes(text));
  const cross=actionRow('Await query response');
  assert.match(textOf(cross.children[1]),/Cedar.*Your priority: 2/);
  assert.match(textOf(cross.children[2]),/Samira/);
  assert.match(textOf(cross.children[5]),/Source: Maya.*2026-11-02/);
  assert.match(textOf(actionRow('Ask unconfirmed').children[2]),/Unlinked mention/);
  passed.push('company priority, distinct target/source, and unlinked identity are explicit');
  get('filter-contact').value='name:Samira';await get('filter-contact').fire('change');
  assert.match(get('tracker-count').textContent,/Showing 1 of 3/);
  assert.match(textOf(get('approved')),/Ask unconfirmed colleague/);
  assert.doesNotMatch(textOf(get('approved')),/Await query response/);
  passed.push('unlinked target filter excludes a linked contact with the same name');
  get('filter-company').value='n';get('filter-status').value='open';await get('filter-status').fire('change');
  assert.match(get('tracker-count').textContent,/Showing 1 of 3/);
  get('filter-company').value='c';await get('filter-company').fire('change');
  assert.match(get('tracker-count').textContent,/Showing 0 of 3/);
  assert.match(textOf(get('approved')),/No items match/);
  await get('clear-filters').fire('click');
  get('filter-company').value='c';get('filter-contact').value='samira';get('filter-status').value='waiting';
  await get('filter-status').fire('change');assert.match(get('tracker-count').textContent,/Showing 1 of 3/);
  await get('clear-filters').fire('click');assert.match(get('tracker-count').textContent,/Showing 3 of 3.*no filters/);
  passed.push('combined company target and status filters intersect and clear restores all');
  get('filter-search').value='maya';await get('filter-search').fire('input');
  assert.match(get('tracker-count').textContent,/Showing 3 of 3/);
  await get('clear-filters').fire('click');
  passed.push('search finds source contacts as well as targets');
  const priorityBefore=fixture.companies.map(c=>c.priority);
  let select=actionRow('Send outline').children[3].children[0];
  select.value='waiting';const saving=select.fire('change');
  assert.equal(select.disabled,true);await saving;
  assert.equal(fixture.actions[0].status,'waiting');
  get('filter-status').value='waiting';await get('filter-status').fire('change');
  select=actionRow('Send outline').children[3].children[0];select.value='done';await select.fire('change');
  assert.doesNotMatch(textOf(get('approved')),/Send outline/);
  assert.match(get('tracker-status').textContent,/no longer matches the status filter/);
  await get('clear-filters').fire('click');await vm.runInContext('refresh()',context);
  assert.equal(actionRow('Send outline').children[3].children[0].value,'done');
  assert.deepEqual(fixture.companies.map(c=>c.priority),priorityBefore);
  passed.push('status changes persist on state reload with priority unchanged and filtered-out notice');
  failStatus=true;select=actionRow('Send outline').children[3].children[0];
  select.value='open';await select.fire('change');
  assert.equal(actionRow('Send outline').children[3].children[0].value,'done');
  assert.equal(actionRow('Send outline').children[3].children[0].disabled,false);
  assert.match(get('tracker-status').textContent,/Status was not saved/);
  passed.push('failed status update restores saved value and shows an error beside tracker');
  // A new JS context models page reload, with a fresh DOM and persisted server state.
  elements.clear();get('deadline-window').value='14';get('stale-window').value='30';get('use-history').checked=true;
  const reloaded=makeContext();
  new vm.Script(fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf8')).runInContext(reloaded);
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(get('tracker-count').textContent,/Showing 3 of 3.*no filters/);
  assert.equal(actionRow('Send outline').children[3].children[0].value,'done');
  assert.match(textOf(actionRow('Await query response').children[1]),/Your priority: 2/);
  passed.push('fresh page context starts with all items and retains saved status and priority');
  vm.runInContext('showReview(state.pending_drafts[0])',reloaded);
  const reviewCard=()=>get('review').children.find(el=>el.className==='item');
  const field=label=>reviewCard().children.find(el=>el.textContent===label).children[0];
  const targetLabel='Target connection (different from source if needed)';
  let targetSelect=field(targetLabel);
  targetSelect.value='samira';await targetSelect.fire('change');
  assert.equal(vm.runInContext('reviewRows[0].target_name',reloaded),'Samira');
  targetSelect=field(targetLabel);targetSelect.value='';await targetSelect.fire('change');
  assert.equal(vm.runInContext('reviewRows[0].target_contact_id',reloaded),null);
  assert.equal(vm.runInContext('reviewRows[0].target_name',reloaded),'');
  assert.equal(field('Connection name / mention (optional)').value,'');
  assert.equal(vm.runInContext('reviewRows[0].create_contact',reloaded),false);
  assert.equal(vm.runInContext('reviewDirty',reloaded),true);
  passed.push('switching a linked target to company-level clears its name and contact consent');
  const mention=field('Connection name / mention (optional)');
  mention.value='Unconfirmed colleague';await mention.fire('input');
  assert.equal(vm.runInContext('reviewRows[0].target_name',reloaded),'Unconfirmed colleague');
  assert.equal(vm.runInContext('reviewRows[0].target_contact_id',reloaded),null);
  vm.runInContext('renderReview()',reloaded);
  assert.equal(field('Connection name / mention (optional)').value,'Unconfirmed colleague');
  passed.push('an explicitly typed unlinked name is preserved on rerender');
  const emptyDraft=structuredClone(savedDraft);emptyDraft.review=[];emptyDraft.result={items:[],complete:true,model:'fixture'};
  reloaded.emptyDraft=emptyDraft;
  vm.runInContext('showReview(emptyDraft)',reloaded);
  assert.match(textOf(get('review')),/No follow-ups found/);
  emptyDraft.result.complete=false;vm.runInContext('showReview(emptyDraft)',reloaded);
  assert.match(textOf(get('review')),/Extraction is incomplete/);
  assert.doesNotMatch(textOf(get('review')),/No follow-ups found/);
  passed.push('empty extraction has clear guidance without claiming incomplete output is complete');
  const html=fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8');
  assert.match(html,/id="tracker-status"[^>]*role="status"/);
  passed.push('tracker save feedback element exists in the real HTML');
  fixture.pending_drafts=[];
  vm.runInContext('draft=null;reviewDirty=false;noteDirty=false;renderReview()',reloaded);
  get('contact').value='maya';get('note-date').value='2026-12-01';get('note-text').value='New synthetic note for the two-step flow.';
  await get('note-text').fire('input');
  assert.equal(get('saved-note-next').hidden,true);assert.equal(get('extract').disabled,true);
  const requestsBefore=captureRequests.length;
  await get('extract').fire('click');assert.equal(captureRequests.length,requestsBefore);
  assert.match(get('status').textContent,/Save this note/);
  const actionsBefore=fixture.actions.length;
  failSave=true;await get('save-note').fire('click');
  assert.match(get('status').textContent,/Synthetic note save failure/);
  assert.equal(get('saved-note-next').hidden,true);assert.equal(get('save-note').disabled,false);
  assert.equal(get('note-text').value,'New synthetic note for the two-step flow.');
  passed.push('failed note save preserves input and does not enable AI');
  failSave=false;
  await get('save-note').fire('click');
  assert.equal(captureRequests.at(-1).url,'/api/save-note');
  assert.equal(captureRequests.filter(r=>r.url==='/api/extract').length,0);
  assert.equal(get('saved-note-next').hidden,false);assert.equal(get('extract').disabled,false);
  assert.equal(fixture.actions.length,actionsBefore);
  passed.push('save note makes no AI call and enables the explicit next step without creating actions');
  get('note-date').value='2026-12-02';await get('note-date').fire('input');
  assert.equal(get('extract').disabled,true);
  get('note-date').value='2026-12-01';await get('note-date').fire('input');
  get('contact').value='samira';await get('contact').fire('change');assert.equal(get('extract').disabled,true);
  get('contact').value='maya';await get('contact').fire('change');assert.equal(get('extract').disabled,false);
  get('note-text').value+=' Edited.';await get('note-text').fire('input');assert.equal(get('extract').disabled,true);
  await get('save-note').fire('click');
  passed.push('changing note date text or source requires saving that version before AI');
  failExtraction=true;await get('extract').fire('click');
  assert.match(get('status').textContent,/AI unavailable/);
  assert.equal(get('saved-note-next').hidden,false);assert.equal(get('manual-review').disabled,false);
  assert.equal(fixture.actions.length,actionsBefore);
  passed.push('AI failure keeps the saved note and manual workflow available');
  failExtraction=false;await get('extract').fire('click');
  assert.equal(get('save-note').disabled,true);assert.equal(get('manual-review').disabled,true);
  assert.equal(fixture.actions.length,actionsBefore);
  const cards=get('review').children.filter(el=>el.className==='item');
  const selection=cards[1].children[0].children[0];selection.checked=false;await selection.fire('change');
  const approveButton=()=>get('review').children.find(el=>el.className==='button-row').children.find(el=>el.textContent==='Approve selected & save');
  await approveButton().fire('click');
  assert.equal(captureRequests.at(-1).url,'/api/approve');
  assert.equal(captureRequests.at(-1).body.items.length,1);
  assert.equal(captureRequests.at(-1).body.items[0].text,'First proposal');
  assert.equal(fixture.actions.length,actionsBefore+1);
  passed.push('two-step capture creates no action until selected proposals are explicitly approved');
  const aiCalls=captureRequests.filter(r=>r.url==='/api/extract').length;
  get('note-text').value='';await get('note-text').fire('input');
  await get('manual-review').fire('click');
  const manualCard=get('review').children.find(el=>el.className==='item');
  const manualText=manualCard.children.find(el=>el.textContent==='Action / waiting thread').children[0];
  manualText.value='Manually entered follow-up';await manualText.fire('input');
  await approveButton().fire('click');
  assert.equal(captureRequests.filter(r=>r.url==='/api/extract').length,aiCalls);
  assert.equal(captureRequests.at(-1).body.items[0].text,'Manually entered follow-up');
  assert.equal(fixture.actions.length,actionsBefore+2);
  passed.push('secondary manual entry still requires approval and never calls AI');
  assert.match(html,/>Save note<\/button>/);assert.match(html,/>Suggest follow-ups with AI<\/button>/);
  assert.match(html,/>Add an action manually<\/button>/);assert.match(html,/id="load-example"[^>]*>Try an example/);
  assert.doesNotMatch(html,/Extract follow-up actions|Load synthetic example|Save note without AI/);
  passed.push('real HTML has agreed capture labels and no overlapping legacy labels');
  {
  // Issue #20, PR #37 review: a date suggestion about an earlier timing phrase can never be accepted.
  const suggestion=(date,phrase)=>({date,rule:'next_month',phrase,explanation:'next month = one month after the conversation date (2026-11-02)'});
  context.suggestionDraft={id:'suggestion-review',contact_id:'maya',input:{date:'2026-11-02',text:'I will send it next month.'},result:{items:[],complete:true,mode:'fixture'},review:[
    {index:null,text:'Send outline',selected:true,company_id:'n',target_contact_id:'maya',target_name:'Maya',status:'open',due_date:null,time_window:'next month',suggestion:suggestion('2026-12-02','next month')}]};
  vm.runInContext('showReview(suggestionDraft)',context);
  const suggestCard=()=>get('review').children.find(el=>el.className==='item');
  const field=label=>suggestCard().children.find(el=>el.textContent===label).children[0];
  const timingField=()=>field('Timing as written (optional; keep the date blank if no exact day was agreed)');
  const dueField=()=>field('Due / follow-up date (optional, user reviewed)');
  const suggestionBox=()=>suggestCard().children.find(el=>el.className==='suggestion small');
  const useButton=()=>(suggestionBox().children||[]).find(el=>el.textContent==='Use this date');
  const editTiming=async text=>{timingField().value=text;await timingField().fire('input');};
  const dueDate=()=>vm.runInContext('reviewRows[0].due_date',context);
  assert.equal(suggestionBox().hidden,false);assert.match(textOf(suggestionBox()),/2026-12-02/);assert.ok(useButton());assert.equal(dueDate(),null);
  passed.push('date suggestion is shown but the due date stays empty until accepted');
  const oldButton=useButton();
  await editTiming('sometime');
  assert.equal(suggestionBox().hidden,true);assert.equal(useButton(),undefined);
  await oldButton.fire('click');
  assert.equal(dueDate(),null);assert.equal(dueField().value,'');
  passed.push('editing the timing withdraws the old suggestion at once and a stale button does nothing');
  await timers.filter(Boolean).at(-1)();
  assert.equal(suggestionBox().hidden,true);assert.equal(dueDate(),null);
  passed.push('a no-rule phrase leaves no suggestion and no date after recalculation');
  let release;
  suggestDateReply=body=>body.time_window==='in two weeks'
    ?new Promise(resolve=>{release=()=>resolve({suggestion:suggestion('2026-11-16','in two weeks')});})
    :Promise.resolve({suggestion:suggestion('2026-12-23','before Christmas')});
  await editTiming('in two weeks');const firstRequest=timers.filter(Boolean).at(-1)();
  await editTiming('before Christmas');await timers.filter(Boolean).at(-1)();
  release();await firstRequest;
  assert.match(textOf(suggestionBox()),/2026-12-23/);assert.doesNotMatch(textOf(suggestionBox()),/2026-11-16/);
  passed.push('a late response for an older timing phrase is ignored');
  await useButton().fire('click');
  assert.equal(dueDate(),'2026-12-23');assert.equal(dueField().value,'2026-12-23');
  await editTiming('sometime');
  assert.equal(dueDate(),'2026-12-23');assert.equal(dueField().value,'2026-12-23');assert.equal(suggestionBox().hidden,true);
  passed.push('a date the user already accepted is kept when the timing text is edited');
  }
  {
    // Feedback is optional and never regenerates a question or approves an action.
    const beforeActions=fixture.actions.length;
    const pendingRatingTopics=get('suggest').fire('click');
    await new Promise(resolve=>setImmediate(resolve));
    suggestionResolve({ok:true,json:async()=>({items:[{question:'How are pilots evaluated?',rationale:'Synthetic',source_id:'contact:maya',quote:'Synthetic',feedback_id:'topic-feedback-1'}],sources:[],model:'fixture',seconds:0})});
    await pendingRatingTopics;
    const walk=el=>[el,...(el.children||[]).flatMap(walk)];
    const useful=walk(get('suggestions')).find(el=>el.textContent==='Useful');
    const notUseful=walk(get('suggestions')).find(el=>el.textContent==='Not useful');
    assert.ok(useful);assert.equal(ratings.length,0);
    await useful.fire('click');
    assert.deepEqual(ratings[0],{feedback_id:'topic-feedback-1',rating:'useful'});
    await notUseful.fire('click');
    assert.equal(ratings[1].rating,'not_useful');
    assert.equal(fixture.actions.length,beforeActions);
    passed.push('optional topic ratings save the displayed question id and can be changed without tracker changes');
    failRating=true;await useful.fire('click');failRating=false;
    assert.match(textOf(get('suggestions')),/Rating was not saved/);
    assert.equal(useful.disabled,false);assert.equal(notUseful.disabled,false);
    passed.push('failed topic rating keeps controls available and explains the failure');
    const approvals=captureRequests.filter(r=>r.url==='/api/approve');
    assert.ok(approvals.some(r=>r.body.review_items.length>r.body.items.length));
    for(const r of approvals)assert.deepEqual(r.body.review_items.filter(i=>i.selected!==false),r.body.items);
    passed.push('approval sends full review for feedback but only selected rows as tracker items');
  }
  // Issue #21: a long note is reviewed section by section.
  {
  const row=(index,text,extra)=>({index,text,selected:true,company_id:'n',target_contact_id:'maya',target_name:'Maya',status:'open',due_date:null,time_window:'',...extra});
  context.sectionedDraft={id:'long-review',contact_id:'maya',input:{date:'2026-12-01',text:'A long note.'},result:{items:[],complete:false,mode:'fixture',model:'fixture',
    warnings:['Stopped after 2026-11-24 Follow-up call: 2 timeouts in a row. Later sections were not extracted.','Possible duplicate across sections: "Await Dana\'s email" (Nov 17) and "Await Dana\'s answer" (Recap). Both are kept; untick one if they are the same task.'],
    sections:[{label:'2026-11-03 Coffee chat',status:'ok',items:2,reference_date:'2026-11-03'},{label:'Nov 17 Dana',status:'ok',items:1,reference_date:'2026-12-01'},
      {label:'2026-11-24 Follow-up call',status:'failed',items:0,reference_date:'2026-11-24',message:'OpenRouter did not respond'},{label:'Recap',status:'not run',items:0,reference_date:'2026-11-30'}]},
    review:[row(0,'Send the summary',{section:'2026-11-03 Coffee chat (also in: Recap)',reference_date:'2026-11-03',time_window:'this week'}),
      row(1,'Await Dana\'s email',{section:'Nov 17 Dana',reference_date:'2026-12-01',possible_duplicate_of:'Await Dana\'s answer (Recap)'}),
      row(null,'Added by hand',{})]};
  vm.runInContext('showReview(sectionedDraft)',context);
  const review=textOf(get('review'));
  assert.ok(review.includes('Sections of this note (4)'));
  for(const expected of ['2026-11-03 Coffee chat · 2 proposals · read against 2026-11-03','Nov 17 Dana · 1 proposal · read against 2026-12-01','2026-11-24 Follow-up call · failed · read against 2026-11-24 · OpenRouter did not respond','Recap · not run · read against 2026-11-30',
    'Stopped after 2026-11-24 Follow-up call: 2 timeouts in a row.','Possible duplicate across sections'])assert.ok(review.includes(expected),expected);
  assert.ok(review.includes('From: 2026-11-03 Coffee chat (also in: Recap) · timing read against 2026-11-03'));
  assert.ok(review.includes('From: Nov 17 Dana · timing read against 2026-12-01'));
  assert.ok(review.includes('Possible duplicate of: Await Dana\'s answer (Recap)'));
  assert.equal(review.split('From: ').length-1,2,'a row added by hand has no section tag');
  assert.equal(review.split('Possible duplicate of:').length-1,1);
  passed.push('a sectioned review shows each proposal\'s section and reading date, the duplicate badge, the sections panel and the partial-result warnings');
  const cards=get('review').children.filter(el=>el.className==='item');
  const timing=cards[0].children.find(el=>el.textContent==='Timing as written (optional; keep the date blank if no exact day was agreed)').children[0];
  timing.value='this week';dateRequests.length=0;await timing.fire('input');await timers.filter(Boolean).at(-1)();
  assert.deepEqual(dateRequests.at(-1),{time_window:'this week',date:'2026-11-03'});
  const manualTiming=cards[2].children.find(el=>el.textContent==='Timing as written (optional; keep the date blank if no exact day was agreed)').children[0];
  manualTiming.value='next week';await manualTiming.fire('input');await timers.filter(Boolean).at(-1)();
  assert.deepEqual(dateRequests.at(-1),{time_window:'next week',date:'2026-12-01'});
  passed.push('the date suggestion is read against the proposal\'s own section date, and against the note date for a row added by hand');
  context.shortDraft={id:'short-review',contact_id:'maya',input:{date:'2026-12-01',text:'A short note.'},result:{items:[],complete:true,mode:'fixture',model:'fixture'},review:[row(0,'Send it',{})]};
  vm.runInContext('showReview(shortDraft)',context);
  const shortReview=textOf(get('review'));
  assert.ok(!shortReview.includes('Sections of this note')&&!shortReview.includes('From: ')&&!shortReview.includes('timing read against'));
  passed.push('a short note\'s review has no section tags or sections panel');
  vm.runInContext('draft=null;reviewDirty=false',context);
  }
  // Issue #21 browser check: a note the server reports as already saved must show the Suggest button, whatever its spacing.
  {
  const savedText='2026-11-03 Coffee chat with Maya\n\nWe met at the cafe. I will send the outline by Friday.\nShe will check with her manager.';
  const before={notes:fixture.notes,text:get('note-text').value,date:get('note-date').value,contact:get('contact').value};
  vm.runInContext('draft=null;noteDirty=false;reviewDirty=false',context);
  fixture.notes=[{id:'spacing-note',contact_id:'maya',date:'2026-12-01',text:savedText}];
  get('contact').value='maya';get('note-date').value='2026-12-01';
  await vm.runInContext('refresh()',context);
  get('contact').value='maya';get('note-date').value='2026-12-01';
  const flow=text=>{get('note-text').value=text;vm.runInContext('updateCaptureFlow()',context);return {next:get('saved-note-next').hidden,save:get('save-note').disabled,extract:get('extract').disabled};};
  const variants={
    'the same text':savedText,
    'a trailing space on a line':savedText.replace('cafe. ','cafe.  ').replace('\n\n',' \n\n'),
    'an extra blank line':savedText.replace('\n\n','\n\n\n'),
    'Windows line endings':savedText.replace(/\n/g,'\r\n'),
    'spaces and blank lines around the note':'\n\n  '+savedText+'  \n\n',
    'tabs and a non-breaking space':savedText.replace('We met','We\tmet').replace('send the','send\u00a0the'),
    'different capitals':savedText.toUpperCase(),
    'a byte-order mark and zero-width characters around the note':'\ufeff\u200b'+savedText+'\u200d\ufeff'};
  for(const [name,text] of Object.entries(variants)){
    const shown=flow(text);
    assert.deepEqual(shown,{next:false,save:true,extract:false},name);
  }
  // A genuinely different note, date or contact is still not saved: Save stays available and there is no Suggest button.
  assert.deepEqual(flow(savedText.replace('Friday','Monday')),{next:true,save:false,extract:true});
  assert.deepEqual(flow(''),{next:true,save:false,extract:true});
  get('note-text').value=savedText;get('note-date').value='2026-12-02';vm.runInContext('updateCaptureFlow()',context);
  assert.equal(get('saved-note-next').hidden,true);
  get('note-date').value='2026-12-01';get('contact').value='samira';vm.runInContext('updateCaptureFlow()',context);
  assert.equal(get('saved-note-next').hidden,true);
  passed.push('a note the server would report as already saved shows the Suggest button despite spacing, line-ending, tab or capital differences; a different note, date or contact does not');
  // The browser rule mirrors the server's normalized(): the same table is checked in tests/test_app.py.
  const rule=[['  Hello   World  ','hello world'],['A\r\nB','a b'],['a\x85b','a b'],['a\x1cb','a b'],['a\u00a0b','a b'],['a\u3000b','a b'],['Stra\u00dfe','strasse'],
    ['a\ufeffb','a\ufeffb'],['TAB\tsep','tab sep'],['a\u200bb','a\u200bb'],['',''],['\ufeffHello','hello'],['\u200b \ufeff Hello \u200d','hello'],['hello\ufeff','hello'],['\u200e\u2060A  B','a b']];
  for(const [raw,expected] of rule){context.noteRuleInput=raw;assert.equal(vm.runInContext('normalizeNote(noteRuleInput)',context),expected,JSON.stringify(raw));}
  passed.push('the browser\'s note comparison rule gives the same results as the server\'s for whitespace, capitals and the sharp s');
  fixture.notes=before.notes;get('note-text').value=before.text;get('note-date').value=before.date;get('contact').value=before.contact;
  await vm.runInContext('refresh()',context);
  }
  // Issue #21: a long note says how it will be read while it waits, and the button cannot be pressed twice.
  {
  const before={notes:fixture.notes,text:get('note-text').value,date:get('note-date').value,contact:get('contact').value};
  const longText=('A sentence about a long conversation. '.repeat(120)).trim()+'\n\n'+('Another sentence about the same call. '.repeat(120)).trim();
  const shortText='A short saved note. I will send the outline.';
  const tick=async()=>{for(let n=0;n<5;n++)await new Promise(resolve=>setImmediate(resolve));};
  const prepare=async text=>{
    await tick();  // let any refresh started earlier finish, so it cannot overwrite the notes set below
    vm.runInContext('draft=null;noteDirty=false;reviewDirty=false',reloaded);
    fixture.notes=[{id:'progress-note',contact_id:'maya',date:'2026-12-01',text}];fixture.pending_drafts=[];
    get('contact').value='maya';get('note-date').value='2026-12-01';await vm.runInContext('refresh()',reloaded);await tick();
    get('contact').value='maya';get('note-date').value='2026-12-01';get('note-text').value=text;vm.runInContext('updateCaptureFlow()',reloaded);
    captureRequests.length=0;planRequests.length=0;
  };
  const progress=()=>get('extract-progress');
  const extractRequests=()=>captureRequests.filter(r=>r.url==='/api/extract').length;
  assert.ok(longText.length>4000);
  await prepare(longText);
  planFail=false;planReply={long:true,sections:['s1','s2','s3','s4','s5','s6'],seconds_limit:180};
  let release;holdExtract=new Promise(resolve=>release=resolve);
  const first=get('extract').fire('click');await tick();
  assert.equal(planRequests.length,1);assert.equal(planRequests[0].text,longText);
  assert.equal(progress().hidden,false);
  assert.match(progress().textContent,/This note is long: extracting it in 6 sections\./);assert.match(progress().textContent,/up to about 3 minutes/);assert.match(progress().textContent,/nothing is saved until you approve/);
  assert.equal(get('extract').disabled,true);assert.equal(get('save-note').disabled,true);assert.equal(get('manual-review').disabled,true);assert.equal(get('note-text').disabled,true);
  const second=get('extract').fire('click');await tick();
  assert.equal(extractRequests(),1,'a second press while it waits sends nothing');assert.equal(planRequests.length,1);
  release();await first;await second;holdExtract=null;
  assert.equal(extractRequests(),1);assert.equal(progress().hidden,true);assert.equal(progress().textContent,'');
  passed.push('a long note says it is extracting in N sections and for about 3 minutes while it waits, the buttons stay disabled, a second press sends nothing, and the message goes away');

  // The plan could not be fetched: a general message, and extraction still goes ahead.
  await prepare(longText);planFail=true;holdExtract=new Promise(resolve=>release=resolve);
  const unplanned=get('extract').fire('click');await tick();
  assert.match(progress().textContent,/This note is long and may be extracted in several sections\. This can take up to about 3 minutes\./);
  release();await unplanned;holdExtract=null;planFail=false;
  assert.equal(extractRequests(),1);assert.equal(progress().hidden,true);
  passed.push('if the plan cannot be fetched, a general long-note message is shown and extraction still runs');

  // A long note that is not split (one section) has no message, but still extracts.
  await prepare(longText);planReply={long:false,sections:[],seconds_limit:180};
  await get('extract').fire('click');
  assert.equal(planRequests.length,1);assert.equal(progress().hidden,true);assert.equal(extractRequests(),1);
  passed.push('a long note that will be one request shows no section message');

  // A short note is unchanged: no plan request, no message, one extraction request.
  await prepare(shortText);planReply={long:true,sections:['a','b'],seconds_limit:180};
  holdExtract=new Promise(resolve=>release=resolve);
  const shortRun=get('extract').fire('click');await tick();
  assert.equal(planRequests.length,0);assert.equal(progress().hidden,true);assert.equal(progress().textContent,'');
  release();await shortRun;holdExtract=null;
  assert.equal(planRequests.length,0);assert.equal(extractRequests(),1);assert.equal(progress().hidden,true);
  passed.push('a short note sends no plan request and shows no message');

  // An extraction that fails clears the message too.
  await prepare(longText);planReply={long:true,sections:['a','b','c'],seconds_limit:180};failExtraction=true;
  await get('extract').fire('click');
  assert.equal(progress().hidden,true);assert.equal(progress().textContent,'');assert.equal(get('extract').disabled,false);
  failExtraction=false;
  passed.push('a failed extraction clears the long-note message and frees the button');

  vm.runInContext('draft=null;noteDirty=false;reviewDirty=false',reloaded);
  fixture.notes=before.notes;fixture.pending_drafts=[];get('note-text').value=before.text;get('note-date').value=before.date;get('contact').value=before.contact;
  await vm.runInContext('refresh()',reloaded);
  }
  // Issue #38: add and edit contacts and companies.
  {
    const reset=()=>{vm.runInContext('draft=null;noteDirty=false;reviewDirty=false',context);get('note-text').value='';};
    const all=(el,test,out=[])=>{if(test(el))out.push(el);for(const child of el.children||[])all(child,test,out);return out;};
    const labelInput=(box,label)=>all(box,el=>el.tagName==='label'&&el.textContent===label)[0].children[0];
    const button=(box,text)=>all(box,el=>el.tagName==='button'&&el.textContent.startsWith(text))[0];
    const newContact=body=>({id:'user-'+body.name,company_id:body.company_id,name:body.name,role:body.role,context:body.context});
    reset();
    await vm.runInContext('refresh()',context);
    await get('add-contact').fire('click');
    assert.equal(get('contact-form').hidden,false);
    assert.match(textOf(get('contact-form')),/send a contact's details and notes to the AI provider/);
    passed.push('add-contact form opens only on request and shows the privacy notice');
    peopleReply=async(url,body)=>{const c=newContact(body);fixture.contacts.push(c);return {created:true,contact:c};};
    labelInput(get('contact-form'),'Name').value='Jordan Lee';labelInput(get('contact-form'),'Company').value='c';
    await button(get('contact-form'),'Save').fire('click');
    assert.deepEqual(peopleCalls.at(-1),{url:'/api/contact/create',body:{name:'Jordan Lee',company_id:'c',role:'',context:'',confirm_new:false}});
    assert.equal(get('contact-form').hidden,true);assert.equal(get('contact').value,'user-Jordan Lee');
    passed.push('a new contact is created on Save and selected when nothing is unsaved');
    get('contact').value='maya';await get('contact').fire('change');
    get('note-text').value='Half-typed note about Maya';await get('note-text').fire('input');
    await get('add-contact').fire('click');labelInput(get('contact-form'),'Name').value='Sam Ito';
    await button(get('contact-form'),'Save').fire('click');
    assert.equal(get('contact').value,'maya');assert.match(get('status').textContent,/picker stays on Maya/);
    assert.equal(get('note-text').value,'Half-typed note about Maya');
    passed.push('adding a contact does not switch the picker away from an unsaved note');
    reset();
    const before=fixture.contacts.length;
    peopleReply=async(url,body)=>body.confirm_new?{created:true,contact:newContact(body)}
      :{created:false,needs_decision:'duplicate_name',kind:'contact',existing:[{id:'maya',name:'Maya',role:'Lead',company_id:'n',company_name:'Northstar'}]};
    await get('add-contact').fire('click');labelInput(get('contact-form'),'Name').value='maya';
    await button(get('contact-form'),'Save').fire('click');
    assert.match(textOf(get('contact-form')),/named "Maya" already exists.*same person/);
    assert.equal(fixture.contacts.length,before);assert.ok(button(get('contact-form'),'Yes, use Maya'));
    await button(get('contact-form'),'No, add a different person').fire('click');
    assert.match(textOf(get('contact-form')),/Add a detail to the name so they can be told apart/);
    labelInput(get('contact-form'),'Name').value='Maya (Cedar Impact)';
    await button(get('contact-form'),'Save').fire('click');
    assert.equal(peopleCalls.at(-1).body.confirm_new,true);assert.equal(peopleCalls.at(-1).body.name,'Maya (Cedar Impact)');
    passed.push('an exact duplicate name asks whether it is the same person, then asks for a qualifier');
    reset();
    await get('add-contact').fire('click');labelInput(get('contact-form'),'Name').value='maya';
    peopleReply=async()=>({created:false,needs_decision:'duplicate_name',kind:'contact',existing:[{id:'maya',name:'Maya',role:'Lead',company_id:'n',company_name:'Northstar'}]});
    await button(get('contact-form'),'Save').fire('click');
    const created=fixture.contacts.length;
    await button(get('contact-form'),'Yes, use Maya').fire('click');
    assert.equal(get('contact').value,'maya');assert.equal(get('contact-form').hidden,true);assert.equal(fixture.contacts.length,created);
    passed.push('choosing the existing contact creates nothing and selects it');
    peopleReply=async()=>({__error:'Choose an existing company for the contact.'});
    await get('add-contact').fire('click');
    await button(get('contact-form'),'Save').fire('click');
    assert.match(all(get('contact-form'),el=>el.className==='small error')[0].textContent,/Choose an existing company/);
    assert.equal(get('contact-form').hidden,false);
    passed.push('a server error is shown inside the form and nothing closes');
    await button(get('contact-form'),'Cancel').fire('click');assert.equal(get('contact-form').hidden,true);
    peopleReply=async(url,body)=>({updated:true,contact:{...fixture.contacts[0],name:body.name}});
    get('contact').value='maya';await get('contact').fire('change');
    await get('edit-contact').fire('click');
    assert.match(textOf(get('contact-form')),/Choosing another company asks you to confirm first/);
    assert.equal(labelInput(get('contact-form'),'Company').value,'n');
    labelInput(get('contact-form'),'Name').value='Maya Chen';
    await button(get('contact-form'),'Save').fire('click');
    assert.equal(peopleCalls.at(-1).url,'/api/contact/update');assert.equal(peopleCalls.at(-1).body.contact_id,'maya');assert.equal(peopleCalls.at(-1).body.name,'Maya Chen');
    assert.equal(peopleCalls.at(-1).body.company_id,'n');assert.equal(peopleCalls.at(-1).body.confirm_move,undefined);
    passed.push('editing a contact sends its fields and its current company, with no move');
    // Issue #47: moving a contact needs a confirmation that says what stays and what changes.
    const moveReply=(notes,from,to,who)=>async(url,body)=>body.confirm_move===true
      ?{updated:true,moved:true,pinned_notes:notes,contact:{...fixture.contacts[0],company_id:body.company_id}}
      :{updated:false,needs_decision:'move_company',contact:{id:body.contact_id,name:who},notes,from,to};
    peopleReply=moveReply(4,{id:'n',name:'Northstar'},{id:'c',name:'Cedar'},'Maya');
    await get('edit-contact').fire('click');
    labelInput(get('contact-form'),'Company').value='c';
    await button(get('contact-form'),'Save').fire('click');
    assert.equal(peopleCalls.at(-1).body.confirm_move,undefined);
    assert.match(textOf(get('contact-form')),/Move Maya from Northstar to Cedar\? 4 saved notes stay credited to Northstar\. New notes count for Cedar, and existing actions keep their company tag\./);
    assert.equal(get('contact-form').hidden,false);
    const callsBefore=peopleCalls.length;
    await button(get('contact-form'),'Confirm move to Cedar').fire('click');
    assert.equal(peopleCalls.length,callsBefore+1);assert.equal(peopleCalls.at(-1).body.confirm_move,true);assert.equal(peopleCalls.at(-1).body.company_id,'c');
    assert.equal(get('contact-form').hidden,true);assert.match(get('status').textContent,/now belongs to Cedar\. Their 4 saved notes stay credited to Northstar\./);
    passed.push('choosing another company asks for confirmation naming the notes that stay, and only the confirmation moves the contact');
    peopleReply=moveReply(1,{id:'n',name:'Northstar'},{id:'c',name:'Cedar'},'Maya');
    await get('edit-contact').fire('click');labelInput(get('contact-form'),'Company').value='c';await button(get('contact-form'),'Save').fire('click');
    assert.match(textOf(get('contact-form')),/1 saved note stays credited to Northstar\./);
    await button(get('contact-form'),'Cancel').fire('click');
    peopleReply=moveReply(0,{id:'n',name:'Northstar'},{id:'c',name:'Cedar'},'Maya');
    await get('edit-contact').fire('click');labelInput(get('contact-form'),'Company').value='c';await button(get('contact-form'),'Save').fire('click');
    assert.doesNotMatch(textOf(get('contact-form')),/saved notes? stays? credited/);assert.match(textOf(get('contact-form')),/New notes count for Cedar/);
    const cancelCalls=peopleCalls.length;await button(get('contact-form'),'Cancel').fire('click');
    assert.equal(peopleCalls.length,cancelCalls);assert.equal(get('contact-form').hidden,true);
    passed.push('the confirmation reads correctly for one note and for none, and cancelling sends nothing');
    // The saved notes list shows the company each note is credited to.
    const savedNotes=fixture.notes;
    fixture.notes=[{id:'n-now',contact_id:'maya',date:'2026-11-01',text:'Recent conversation.',company_id:'c',company_name:'Cedar'},
      {id:'n-old',contact_id:'maya',date:'2026-09-01',text:'Older conversation.',company_id:'n',company_name:'Northstar'}];
    await vm.runInContext('refresh()',context);
    assert.match(textOf(get('history')),/Recent conversation\./);assert.match(textOf(get('history')),/Credited to Cedar/);assert.match(textOf(get('history')),/Credited to Northstar/);
    fixture.notes=savedNotes;await vm.runInContext('refresh()',context);
    passed.push('the saved notes list shows the company each note is credited to');
    // The duplicate-name prompt offers to move the person instead of adding them twice.
    const samiraAt=companyId=>({created:false,needs_decision:'duplicate_name',kind:'contact',existing:[{id:'samira',name:'Samira',role:'Manager',company_id:'c',company_name:'Cedar'}]});
    peopleReply=async(url,body)=>url==='/api/contact/create'?samiraAt()
      :body.confirm_move===true?{updated:true,moved:true,pinned_notes:1,contact:{...fixture.contacts[1],company_id:body.company_id}}
      :{updated:false,needs_decision:'move_company',contact:{id:'samira',name:'Samira'},notes:1,from:{id:'c',name:'Cedar'},to:{id:'n',name:'Northstar'}};
    reset();await get('add-contact').fire('click');
    labelInput(get('contact-form'),'Name').value='Samira';labelInput(get('contact-form'),'Company').value='n';
    await button(get('contact-form'),'Save').fire('click');
    assert.ok(button(get('contact-form'),'Move Samira to Northstar'));assert.ok(button(get('contact-form'),'Yes, use Samira'));
    await button(get('contact-form'),'Move Samira to Northstar').fire('click');
    assert.equal(peopleCalls.at(-1).url,'/api/contact/update');
    assert.deepEqual(peopleCalls.at(-1).body,{contact_id:'samira',name:'Samira',role:'Manager',context:'Samira context',company_id:'n'});
    assert.match(textOf(get('contact-form')),/Move Samira from Cedar to Northstar\? 1 saved note stays credited to Cedar\./);
    await button(get('contact-form'),'Confirm move to Northstar').fire('click');
    assert.equal(peopleCalls.at(-1).body.confirm_move,true);assert.equal(get('contact-form').hidden,true);
    passed.push('a duplicate at another company offers to move the person, with the same confirmation, and sends their own role and context');
    await get('add-contact').fire('click');
    labelInput(get('contact-form'),'Name').value='Samira';labelInput(get('contact-form'),'Company').value='c';
    await button(get('contact-form'),'Save').fire('click');
    assert.ok(button(get('contact-form'),'Yes, use Samira'));assert.equal(button(get('contact-form'),'Move Samira'),undefined);
    await button(get('contact-form'),'Cancel').fire('click');
    passed.push('no move is offered when the duplicate is already at the chosen company');
    // Choosing the contact that is already selected, with an unsaved note, no longer says the picker stays.
    peopleReply=async()=>({created:false,needs_decision:'duplicate_name',kind:'contact',existing:[{id:'maya',name:'Maya',role:'Lead',company_id:'n',company_name:'Northstar'}]});
    reset();get('contact').value='maya';await get('contact').fire('change');get('note-text').value='An unsaved note.';
    await get('add-contact').fire('click');labelInput(get('contact-form'),'Name').value='maya';
    await button(get('contact-form'),'Save').fire('click');await button(get('contact-form'),'Yes, use Maya').fire('click');
    assert.match(get('status').textContent,/Using the existing contact Maya\./);assert.doesNotMatch(get('status').textContent,/picker stays/);
    assert.equal(get('note-text').value,'An unsaved note.');
    passed.push('choosing the contact that is already selected says so plainly and keeps the unsaved note');
    const firstCompany=fixture.companies[0];
    peopleReply=async(url,body)=>({updated:true,company:{...firstCompany,priority:body.priority}});
    await all(get('companies'),el=>el.tagName==='button'&&el.textContent==='Edit')[0].fire('click');
    labelInput(get('company-form'),'Your priority').value='1';
    await button(get('company-form'),'Save').fire('click');
    assert.equal(peopleCalls.at(-1).url,'/api/company/update');assert.equal(peopleCalls.at(-1).body.priority,1);assert.equal(peopleCalls.at(-1).body.company_id,firstCompany.id);
    passed.push('editing a company sends its priority as a number and its id');
    peopleReply=async(url,body)=>body.confirm_new?{created:true,company:{id:'user-co',name:body.name,priority:body.priority,deadline:null,context:'',reasons:[]}}
      :{created:false,needs_decision:'duplicate_name',kind:'company',existing:[{id:firstCompany.id,name:firstCompany.name}]};
    await get('add-company').fire('click');labelInput(get('company-form'),'Company name').value=firstCompany.name.toLowerCase();
    await button(get('company-form'),'Save').fire('click');
    assert.match(textOf(get('company-form')),/company named .* already exists. Is this the same company/);
    assert.equal(peopleCalls.at(-1).body.priority,2);
    passed.push('adding a company with an exact existing name asks first');
    const html=fs.readFileSync(path.join(__dirname,'../static/index.html'),'utf8');
    for(const id of ['add-contact','edit-contact','add-company','contact-form','company-form'])assert.match(html,new RegExp('id="'+id+'"'));
    passed.push('real HTML has the add and edit controls');
  }
  return {passed:passed.length,checks:passed,scope:'Isolated mocked DOM contracts, not browser rendering or live inference.'};
};

if(require.main===module)module.exports().then(result=>console.log(JSON.stringify(result,null,2))).catch(error=>{console.error(error);process.exitCode=1;});
