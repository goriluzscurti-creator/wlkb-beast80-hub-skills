// Touch-first tasks. Only committed tasks are sent to the device bridge.
const TODO_PRESETS = [
  {name:'常用',items:['喝水','休息一下','活动身体','吃饭','专注工作','早点休息']},
  {name:'工作',items:['开会','回复消息','回复邮件','整理文档','完成工作','检查日程']},
  {name:'生活',items:['取快递','买东西','打电话','浇花','收拾桌面','运动']}
];
function normalizeTodos(items){
  if(!Array.isArray(items))return [];
  const seen=new Set();
  return items.filter(t=>t&&typeof t.id==='string'&&!seen.has(t.id)&&seen.add(t.id)&&typeof t.text==='string').slice(0,50).map(t=>({id:t.id,text:t.text.slice(0,80),done:!!t.done}));
}
function todoPage(page){
  if(page==='todoPresets'){
    const category=state.todoCategory||0;
    return `${title('新增待办',true,'<button class="save-task" data-custom-todo>自定义</button>')}<div class="todo-categories" role="tablist" aria-label="待办分类">${TODO_PRESETS.map((c,i)=>`<button role="tab" aria-selected="${i===category}" data-todo-category="${i}">${tr(c.name)}</button>`).join('')}</div><div class="todo-presets" role="tabpanel">${TODO_PRESETS[category].items.map((text,i)=>`<button data-todo-preset="${category}:${i}"><span class="preset-mark">${String(i+1).padStart(2,'0')}</span><span>${tr(text)}</span>${actionChevron}</button>`).join('')}</div><p class="todo-hint">选择事项，确认内容后保存</p>`;
  }
  if(page==='todoEdit'){
    const draft=state.todoDraft||{text:''};
    return `${title(draft.id?'编辑待办':'新增待办',true,'<button class="save-task" data-save-task>保存</button>')}<textarea class="task-input" id="task-text" maxlength="80" placeholder="请输入待办" aria-label="待办内容" data-user-text>${esc(draft.text)}</textarea><p class="todo-editor-hint">保存到待办清单，完成后勾选即可</p><p class="todo-form-error" role="status" aria-live="polite"></p>`;
  }
  const pending=state.todos.filter(t=>!t.done).length;
  return `${title('待办',true,'<button class="add-task" data-new-todo aria-label="新增待办">＋</button>')}<div class="todo-summary"><span>${pending} 项待完成</span><small>${state.todos.length-pending} 项已完成</small></div><div class="todo-list">${state.todos.length?state.todos.map(t=>`<div class="todo-item ${t.done?'done':''}"><button class="task-check" data-task-toggle="${esc(t.id)}" aria-label="${t.done?'取消完成':'完成待办'}">${t.done?'✓':''}</button><div class="todo-item-content"><button class="task-title" data-edit-task="${esc(t.id)}" data-user-text>${esc(t.text)}</button></div><button class="task-delete" data-delete-task="${esc(t.id)}" aria-label="删除待办">×</button></div>`).join(''):'<div class="empty todo-empty">'+icon('check')+'<b>今天，从一件小事开始</b><span>点击 ＋ 添加待办</span></div>'}</div>`;
}
function todoFormError(message){const el=live.querySelector('.todo-form-error');if(el)el.textContent=tr(message);}
function commitTodo(){
  const d=state.todoDraft;if(!d)return;
  const text=d.text.trim();if(!text){todoFormError('请输入待办内容');live.querySelector('#task-text').focus();return;}
  const original=state.todos.find(t=>t.id===d.id);
  if(original)original.text=text;
  else{if(state.todos.length>=50){todoFormError('最多保存50项待办');return;}state.todos.unshift({id:crypto.randomUUID(),text,done:false});}
  saveTodos();state.todoDraft=null;
  while(['todoEdit','todoPresets'].includes(state.history.at(-1)?.page))state.history.pop();
  back();renderGallery();
}
function handleTodoClick(b){
  if(b.hasAttribute('data-new-todo')){if(state.todos.length>=50){toast('最多保存50项待办');return;}state.todoCategory=0;state.todoDraft={text:''};go('todoPresets');}
  if(b.dataset.todoCategory!==undefined){state.todoCategory=+b.dataset.todoCategory;render();}
  if(b.dataset.todoPreset){const [c,i]=b.dataset.todoPreset.split(':').map(Number);state.todoDraft={text:tr(TODO_PRESETS[c].items[i])};go('todoEdit');}
  if(b.hasAttribute('data-custom-todo')){state.todoDraft={text:''};state.todoFocusInput=true;go('todoEdit');}
  if(b.dataset.editTask){const task=state.todos.find(t=>t.id===b.dataset.editTask);if(task){state.todoDraft={...task};go('todoEdit');}}
  if(b.hasAttribute('data-save-task'))commitTodo();
  if(b.dataset.taskToggle){const task=state.todos.find(t=>t.id===b.dataset.taskToggle);if(task){task.done=!task.done;saveTodos();render();}}
  if(b.dataset.deleteTask){const index=state.todos.findIndex(t=>t.id===b.dataset.deleteTask);if(index<0)return;const [removed]=state.todos.splice(index,1);saveTodos();render();const bar=document.createElement('div');bar.className='undo-task';bar.innerHTML=`<span>${tr('已删除')}</span><button>${tr('撤销')}</button>`;live.append(bar);bar.querySelector('button').onclick=()=>{if(state.todos.length<50){state.todos.splice(index,0,removed);saveTodos();render();}};setTimeout(()=>bar.remove(),4500);}
}
