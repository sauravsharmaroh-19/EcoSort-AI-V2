'use strict';
// Camera is only started after explicit user action. Capturing never auto-submits.
let cameraStream = null, cameraRequest = 0;
const cameraDialog = $('camera-dialog'), cameraVideo = $('camera-video');
function stopCamera(){
  cameraRequest++;
  if(cameraStream){for(const track of cameraStream.getTracks())track.stop();cameraStream=null;}
  cameraVideo.srcObject=null;$('capture-photo').disabled=true;
  if(cameraDialog.open)cameraDialog.close();
}
$('open-camera').addEventListener('click',async()=>{
  if(scanning)return;
  if(!navigator.mediaDevices?.getUserMedia){showError('Camera requires a supported browser on localhost or HTTPS. You can still choose a photo.');return;}
  const current=++cameraRequest;
  $('capture-photo').disabled=true;
  show('camera-status',true);text('camera-status','Requesting camera permission…');
  cameraDialog.showModal();
  try{
    const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:720}},audio:false});
    if(current!==cameraRequest||!cameraDialog.open){stream.getTracks().forEach(track=>track.stop());return;}
    cameraStream=stream;cameraVideo.srcObject=stream;await cameraVideo.play();
    if(current!==cameraRequest||!cameraDialog.open)return;
    if(!cameraVideo.videoWidth)throw new Error('Camera not ready');
    show('camera-status',false);$('capture-photo').disabled=false;
  }catch(e){
    if(current!==cameraRequest)return;
    if(cameraStream){cameraStream.getTracks().forEach(track=>track.stop());cameraStream=null;}
    cameraVideo.srcObject=null;
    show('camera-status',true);text('camera-status','Camera unavailable. Check browser permissions and webcam connection, or close and upload an image.');
  }
});
$('close-camera').addEventListener('click',stopCamera);
cameraDialog.addEventListener('cancel',e=>{e.preventDefault();stopCamera();});
$('capture-photo').addEventListener('click',()=>{
  if(!cameraStream||!cameraVideo.videoWidth)return;
  const current=cameraRequest;
  const canvas=$('capture-canvas'), scale=Math.min(1,1280/Math.max(cameraVideo.videoWidth,cameraVideo.videoHeight));
  canvas.width=Math.round(cameraVideo.videoWidth*scale);canvas.height=Math.round(cameraVideo.videoHeight*scale);
  canvas.getContext('2d').drawImage(cameraVideo,0,0,canvas.width,canvas.height);
  $('capture-photo').disabled=true;
  canvas.toBlob(blob=>{
    if(current!==cameraRequest)return;
    stopCamera();
    if(!blob){showError('Photo capture failed. Try again.');return;}
    selectImage(new File([blob],'camera-capture.jpg',{type:'image/jpeg'}));
  },'image/jpeg',.90);
});
window.addEventListener('pagehide',stopCamera);

// Analytics: actual SQLite records and metrics computed from metadata, never sample numbers.
function percent(n){return `${Number(n).toFixed(2)}%`;}
function node(tag,value,cls){const el=document.createElement(tag);if(value!==undefined)el.textContent=value;if(cls)el.className=cls;return el;}
function renderAnalytics(data){
  const {stats,daily,evaluation}=data;
  text('analytics-total',stats.total);text('analytics-review',stats.uncertain);
  text('analytics-accuracy',evaluation.available?percent(evaluation.accuracy):'—');
  const materials=$('material-bars');materials.replaceChildren();
  const total=Math.max(0,stats.total-stats.uncertain);
  for(const [key,label] of Object.entries(names)){
    if(key==='other')continue;
    const count=stats.by_category[key]||0;
    const row=node('div',undefined,'material-row');
    const title=node('span',label);const bar=document.createElement('progress');bar.max=total||1;bar.value=count;bar.setAttribute('aria-label',`${label} scans`);
    row.append(title,bar,node('strong',String(count)));materials.append(row);
  }
  const activity=$('activity-bars');activity.replaceChildren();
  const max=Math.max(1,...daily.map(v=>v.total));
  for(const day of daily){
    const col=node('div',undefined,'activity-col');
    const meter=document.createElement('progress');meter.max=max;meter.value=day.total;meter.setAttribute('aria-label',`${day.date}: ${day.total} scans`);
    col.append(node('strong',String(day.total)),meter,node('small',day.date.slice(5)));activity.append(col);
  }
  show('evaluation-content',evaluation.available);show('evaluation-empty',!evaluation.available);
  if(!evaluation.available){text('evaluation-message',evaluation.message);return;}
  text('test-count',evaluation.test_images);text('correct-count',evaluation.correct);text('macro-f1',percent(evaluation.macro_f1));
  const tbody=$('metrics-body');tbody.replaceChildren();
  for(const c of evaluation.classes){const tr=node('tr');for(const val of [names[c.label],percent(c.precision),percent(c.recall),percent(c.f1),String(c.support)])tr.append(node('td',val));tbody.append(tr);}
  const table=$('confusion-table');table.replaceChildren();
  const thead=node('thead');const header=node('tr');header.append(node('th','Actual ↓'));
  for(const label of evaluation.labels){const th=node('th',names[label]);th.scope='col';header.append(th);}
  thead.append(header);table.append(thead);const body=node('tbody');
  evaluation.matrix.forEach((row,i)=>{const tr=node('tr'), th=node('th',names[evaluation.labels[i]]);th.scope='row';tr.append(th);row.forEach((count,j)=>tr.append(node('td',String(count),i===j?'matrix-diagonal':count?'matrix-error':'')));body.append(tr);});table.append(body);
}
async function refreshAnalytics(){
  $('refresh-analytics').disabled=true;show('analytics-error',false);
  try{renderAnalytics(await requestJSON('/api/analytics'));}
  catch(e){text('analytics-error',e.message);show('analytics-error',true);}
  finally{$('refresh-analytics').disabled=false;}
}
$('refresh-analytics').addEventListener('click',refreshAnalytics);
document.addEventListener('ecosort:view',e=>{if(e.detail==='analytics')refreshAnalytics();else stopCamera();});
if(location.hash==='#analytics')refreshAnalytics();
