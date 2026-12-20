'use strict';
const $ = id => document.getElementById(id);
const names = {plastic:'Plastic',paper:'Paper',metal:'Metal',glass:'Glass',organic:'Organic',electronic:'Electronic waste',other:'Other / unsupported'};
let selected = null, previewURL = null, modelReady = false, scanning = false;
let toastTimer;
function text(id, value){ $(id).textContent = value; }
function show(id, visible){ $(id).hidden = !visible; }
function notify(message){text('toast',message);show('toast',true);clearTimeout(toastTimer);toastTimer=setTimeout(()=>show('toast',false),3500);}
function showError(message=''){text('upload-error',message);show('upload-error',Boolean(message));}
function setScanButton(){ $('scan-btn').disabled = !selected || !modelReady || scanning; text('scan-text',scanning?'Classifying…':'Classify waste'); $('remove-file').disabled=scanning; $('file-input').disabled=scanning; }
async function requestJSON(url,options={}){
  const response=await fetch(url,options);
  let body;
  try{body=await response.json();}catch{throw new Error('Server returned an unexpected response.');}
  if(!response.ok)throw new Error(body.error||'Something went wrong.');
  return body;
}
function resetResult(){show('result-content',false);show('result-empty',true);text('result-tag','Awaiting scan');$('result-tag').className='result-tag';}
function clearFile(){if(scanning)return;selected=null;$('file-input').value='';if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null;}$('image-preview').removeAttribute('src');show('preview-wrap',false);show('upload-empty',true);text('file-info','No image selected');showError();resetResult();setScanButton();}
function selectImage(file){
  if(scanning||!file)return;
  showError();
  if(!(/\.(jpe?g|png|webp)$/i.test(file.name))||file.size===0||file.size>8*1024*1024){showError('Choose a non-empty JPEG, PNG or WebP file up to 8 MB.');return;}
  if(file.type&&!['image/jpeg','image/png','image/webp'].includes(file.type)){showError('This image format is not supported.');return;}
  if(previewURL)URL.revokeObjectURL(previewURL);
  selected=file;previewURL=URL.createObjectURL(file);$('image-preview').src=previewURL;
  show('preview-wrap',true);show('upload-empty',false);text('file-info',`${file.name} · ${(file.size/1024/1024).toFixed(2)} MB`);resetResult();setScanButton();
}
$('image-preview').addEventListener('error',()=>{clearFile();showError('The selected file could not be displayed as an image.');});
$('choose-file').addEventListener('click',()=>$('file-input').click());
$('file-input').addEventListener('change',e=>selectImage(e.target.files[0]));
$('remove-file').addEventListener('click',clearFile);
$('drop-zone').addEventListener('dragover',e=>{e.preventDefault();if(!scanning)$('drop-zone').classList.add('dragging');});
$('drop-zone').addEventListener('dragleave',()=>$('drop-zone').classList.remove('dragging'));
$('drop-zone').addEventListener('drop',e=>{e.preventDefault();$('drop-zone').classList.remove('dragging');selectImage(e.dataTransfer.files[0]);});
async function refreshModel(){
  $('refresh-model').disabled=true;
  try{const data=await requestJSON('/api/status');modelReady=data.ready;
    text('model-title',data.ready?'AI model ready':'AI model not ready');text('model-message',data.message);
    text('sidebar-status',data.ready?'Model ready':'Model not loaded');
  }catch(e){modelReady=false;text('model-title','Cannot connect to classifier');text('model-message','Start or restart the local Flask server.');text('sidebar-status','Offline');}
  finally{$('model-notice').classList.toggle('ready',modelReady);$('sidebar-pip').classList.toggle('ready',modelReady);$('refresh-model').disabled=false;setScanButton();}
}
$('refresh-model').addEventListener('click',refreshModel);
function renderResult(result,category){
  show('result-empty',false);show('result-content',true);
  text('result-tag',result.uncertain?'Needs review':'Scan complete');$('result-tag').className='result-tag '+(result.uncertain?'review':'ready');
  text('result-name',result.uncertain?'Needs manual review':category.name);text('result-icon',result.uncertain?'?':category.icon);$('result-icon').className='category-icon '+(result.uncertain?'review-icon':result.label);
  text('result-caption',result.review_reason==='other'?'Other / unsupported class':result.uncertain?`Closest class: ${category.name}`:'Predicted material');text('result-confidence',`${result.confidence.toFixed(1)}%`);show('uncertain-note',result.uncertain);text('uncertain-note',result.review_reason==='other'?'This resembles the Other / unsupported examples. Inspect the item and find the correct local collection route.':'The model is uncertain. Do not use this prediction as a disposal decision. Check the item manually.');
  const list=$('score-list');list.replaceChildren();
  for(const item of result.scores){const row=document.createElement('div');row.className='score-row';const label=document.createElement('span');label.textContent=names[item.label];const progress=document.createElement('progress');progress.max=100;progress.value=item.confidence;progress.setAttribute('aria-label',`${names[item.label]} confidence`);const score=document.createElement('span');score.className='score-value';score.textContent=`${item.confidence.toFixed(1)}%`;row.append(label,progress,score);list.append(row);}
  text('disposal-tip',result.uncertain?'Confirm the material before using any recycling or organic waste route.':category.tip);
}
$('scan-btn').addEventListener('click',async()=>{
  if(!selected||!modelReady||scanning)return;
  scanning=true;showError();resetResult();text('result-tag','Analysing…');setScanButton();
  const form=new FormData();form.append('image',selected);
  try{const data=await requestJSON('/api/classify',{method:'POST',body:form});renderResult(data.result,data.category);await refreshHistory();}
  catch(e){resetResult();showError(e.message);await refreshModel();}
  finally{scanning=false;setScanButton();}
});
async function refreshHistory(){
  try{const {scans,stats}=await requestJSON('/api/history');show('history-error',false);text('total-scans',stats.total);text('average-confidence',stats.average==null?'—':`${stats.average.toFixed(1)}%`);
    show('history-empty',scans.length===0);show('history-table-wrap',scans.length>0);$('clear-history').disabled=scans.length===0;
    const body=$('history-tbody');body.replaceChildren();
    for(const scan of scans){const row=document.createElement('tr');const values=[names[scan.label]||scan.label,`${scan.confidence.toFixed(1)}%`,scan.uncertain?'Needs review':'Classified',new Date(scan.created_at).toLocaleString()];for(const value of values){const td=document.createElement('td');td.textContent=value;row.append(td);}body.append(row);}
  }catch(e){text('history-error',e.message);show('history-error',true);$('clear-history').disabled=true;}
}
$('clear-history').addEventListener('click',async()=>{
  if(!window.confirm('Delete all saved scan records? This cannot be undone.'))return;
  $('clear-history').disabled=true;
  try{await requestJSON('/api/history/clear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({confirm:true})});await refreshHistory();notify('Scan history cleared.');}catch(e){notify(e.message);$('clear-history').disabled=false;}
});
function navigate(view){
  if(!['scan','history','analytics','guide'].includes(view))view='scan';
  for(const v of ['scan','history','analytics','guide'])show(`view-${v}`,v===view);
  for(const node of document.querySelectorAll('.nav-link')){const active=node.dataset.view===view;node.classList.toggle('active',active);if(active)node.setAttribute('aria-current','page');else node.removeAttribute('aria-current');}
  if(view==='history')refreshHistory();
  document.dispatchEvent(new CustomEvent('ecosort:view',{detail:view}));
  window.scrollTo({top:0,behavior:'auto'});
}
for(const node of document.querySelectorAll('[data-view]'))node.addEventListener('click',()=>{if(location.hash===`#${node.dataset.view}`)navigate(node.dataset.view);else location.hash=node.dataset.view;});
window.addEventListener('hashchange',()=>navigate(location.hash.slice(1)));
window.addEventListener('beforeunload',()=>{if(previewURL)URL.revokeObjectURL(previewURL);});
navigate(location.hash.slice(1));refreshModel();refreshHistory();
