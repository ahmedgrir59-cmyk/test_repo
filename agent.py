#!/usr/bin/env python3
from __future__ import annotations
import datetime as dt, json, os, py_compile, re, shutil, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

CODE_EXT={'.py','.js','.ts','.tsx','.jsx','.java','.cpp','.c','.cs','.go','.rs','.php','.rb','.swift','.kt','.kts','.html','.css','.scss','.json','.xml','.yml','.yaml','.sql','.sh','.ps1'}
TEXT_EXT=CODE_EXT|{'.txt','.md','.csv','.toml','.ini','.env','.env.example'}
CREATE_K='create make generate build write new اعمل اعملي انشئ أنشئ اكتب سوي صمم'.split()
MODIFY_K='modify update change edit fix refactor rewrite عدل عدلي صلح غير زود ضيف حسن استبدل'.split()
EXPLAIN_K='explain شرح اشرح فهمني وضح'.split()
READ_K='read show display اطبع اعرض وريني'.split()
RUN_K='run execute launch open شغل شغّل نفذ افتح افتحها شغلها'.split()
CONSOLE_K='console terminal cmd cli كونسول ترمينال ترمنال سي ام دي سطر_اوامر سطر_أوامر'.split()
GUI_K='gui tkinter ttkinter window interface واجهة رسومية نافذة شكل'.split()

class AgentError(Exception): pass

def load_env(file='.env'):
    p=Path(file)
    if not p.exists(): return
    for line in p.read_text(encoding='utf-8').splitlines():
        line=line.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        k,v=line.split('=',1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))

def has(text, words):
    t=text.lower().replace('سطر اوامر','سطر_اوامر').replace('سطر أوامر','سطر_أوامر')
    return any(w.lower() in t for w in words)

def strip_fences(s):
    s=str(s or '').strip()
    if s.startswith('```'):
        lines=s.splitlines()
        if lines and lines[0].strip().startswith('```'): lines=lines[1:]
        if lines and lines[-1].strip().startswith('```'): lines=lines[:-1]
        s='\n'.join(lines)
    return s.replace('```python','').replace('```','').strip()+('\n' if s.strip() else '')

TEMPLATES={
'calculator.py': r'''import tkinter as tk
from tkinter import messagebox
import math

class Calculator:
    def __init__(self, root):
        self.root=root; self.root.title('Calculator'); self.root.geometry('380x520'); self.expr=''
        self.display=tk.Entry(root,font=('Segoe UI',24),justify='right'); self.display.pack(fill='x',padx=12,pady=12,ipady=10)
        grid=tk.Frame(root); grid.pack(fill='both',expand=True,padx=12,pady=12)
        buttons=[['C','⌫','√','/'],['7','8','9','*'],['4','5','6','-'],['1','2','3','+'],['0','.','π','=']]
        for r,row in enumerate(buttons):
            grid.rowconfigure(r,weight=1)
            for c,b in enumerate(row):
                grid.columnconfigure(c,weight=1)
                tk.Button(grid,text=b,font=('Segoe UI',16,'bold'),command=lambda x=b:self.press(x)).grid(row=r,column=c,sticky='nsew',padx=4,pady=4)
    def press(self,k):
        if k=='C': self.expr=''
        elif k=='⌫': self.expr=self.expr[:-1]
        elif k=='√': self.expr+='math.sqrt('
        elif k=='π': self.expr+=str(math.pi)
        elif k=='=':
            try: self.expr=str(eval(self.expr, {'__builtins__':{}}, {'math':math}))
            except Exception as e: messagebox.showerror('Error',str(e))
        else: self.expr+=k
        self.display.delete(0,tk.END); self.display.insert(0,self.expr)

if __name__=='__main__':
    root=tk.Tk(); Calculator(root); root.mainloop()
''',
'snake_game.py': r'''import tkinter as tk
import random

CELL=20; WIDTH=600; HEIGHT=420
class SnakeGame:
    def __init__(self, root):
        self.root=root; self.root.title('Snake Game'); self.running=True; self.direction='Right'; self.next_direction='Right'; self.score=0
        self.label=tk.Label(root,text='Score: 0',font=('Segoe UI',14,'bold')); self.label.pack()
        self.canvas=tk.Canvas(root,width=WIDTH,height=HEIGHT,bg='black'); self.canvas.pack()
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.root.bind('<Up>',lambda e:self.turn('Up')); self.root.bind('<Down>',lambda e:self.turn('Down'))
        self.root.bind('<Left>',lambda e:self.turn('Left')); self.root.bind('<Right>',lambda e:self.turn('Right'))
        self.reset(); self.loop()
    def reset(self):
        self.snake=[(100,100),(80,100),(60,100)]; self.food=self.new_food(); self.draw()
    def new_food(self):
        while True:
            p=(random.randrange(0,WIDTH,CELL), random.randrange(0,HEIGHT,CELL))
            if p not in self.snake: return p
    def turn(self,d):
        bad={('Up','Down'),('Down','Up'),('Left','Right'),('Right','Left')}
        if (self.direction,d) not in bad: self.next_direction=d
    def draw(self):
        if not self.running or not self.canvas.winfo_exists(): return
        self.canvas.delete('all')
        x,y=self.food; self.canvas.create_oval(x,y,x+CELL,y+CELL,fill='red',outline='')
        for x,y in self.snake: self.canvas.create_rectangle(x,y,x+CELL,y+CELL,fill='lime',outline='black')
        self.label.config(text=f'Score: {self.score}')
    def loop(self):
        if not self.running or not self.canvas.winfo_exists(): return
        self.direction=self.next_direction; x,y=self.snake[0]
        if self.direction=='Up': y-=CELL
        elif self.direction=='Down': y+=CELL
        elif self.direction=='Left': x-=CELL
        else: x+=CELL
        head=(x,y)
        if x<0 or x>=WIDTH or y<0 or y>=HEIGHT or head in self.snake:
            self.running=False; self.canvas.create_text(WIDTH//2,HEIGHT//2,text='GAME OVER',fill='white',font=('Segoe UI',26,'bold')); return
        self.snake.insert(0,head)
        if head==self.food: self.score+=1; self.food=self.new_food()
        else: self.snake.pop()
        self.draw(); self.root.after(120,self.loop)
    def close(self):
        self.running=False; self.root.destroy()

if __name__=='__main__':
    root=tk.Tk(); SnakeGame(root); root.mainloop()
''',
'todo_app.py': r'''import tkinter as tk
from tkinter import messagebox

class TodoApp:
    def __init__(self, root):
        self.root=root; self.root.title('To-Do List'); self.root.geometry('480x440')
        self.entry=tk.Entry(root,font=('Segoe UI',13)); self.entry.pack(fill='x',padx=12,pady=12,ipady=6)
        self.listbox=tk.Listbox(root,font=('Segoe UI',12)); self.listbox.pack(fill='both',expand=True,padx=12)
        bar=tk.Frame(root); bar.pack(fill='x',padx=12,pady=12)
        tk.Button(bar,text='Add',command=self.add).pack(side='left')
        tk.Button(bar,text='Delete',command=self.delete).pack(side='left',padx=8)
        tk.Button(bar,text='Clear',command=lambda:self.listbox.delete(0,tk.END)).pack(side='left')
    def add(self):
        task=self.entry.get().strip()
        if not task: messagebox.showwarning('Missing task','Write a task first.'); return
        self.listbox.insert(tk.END,task); self.entry.delete(0,tk.END)
    def delete(self):
        for i in reversed(self.listbox.curselection()): self.listbox.delete(i)

if __name__=='__main__':
    root=tk.Tk(); TodoApp(root); root.mainloop()
''',
'expense_tracker.py': r'''import tkinter as tk
from tkinter import ttk, messagebox

class ExpenseTracker:
    def __init__(self, root):
        self.root=root; self.root.title('Expense Tracker'); self.root.geometry('720x460'); self.total=0.0
        top=tk.Frame(root); top.pack(fill='x',padx=12,pady=12)
        self.name=tk.Entry(top); self.amount=tk.Entry(top); self.cat=tk.Entry(top)
        for label,entry in [('Name',self.name),('Amount',self.amount),('Category',self.cat)]:
            tk.Label(top,text=label).pack(side='left'); entry.pack(side='left',padx=5)
        tk.Button(top,text='Add',command=self.add).pack(side='left',padx=8)
        self.tree=ttk.Treeview(root,columns=('name','amount','category'),show='headings')
        for c in ('name','amount','category'): self.tree.heading(c,text=c.title())
        self.tree.pack(fill='both',expand=True,padx=12,pady=6)
        bottom=tk.Frame(root); bottom.pack(fill='x',padx=12,pady=10)
        tk.Button(bottom,text='Delete Selected',command=self.delete).pack(side='left')
        self.total_label=tk.Label(bottom,text='Total: 0.00',font=('Segoe UI',12,'bold')); self.total_label.pack(side='right')
    def add(self):
        try: amount=float(self.amount.get())
        except ValueError: messagebox.showerror('Error','Amount must be a number.'); return
        name=self.name.get().strip() or 'Expense'; cat=self.cat.get().strip() or 'General'
        self.tree.insert('',tk.END,values=(name,f'{amount:.2f}',cat)); self.total+=amount; self.refresh()
        self.name.delete(0,tk.END); self.amount.delete(0,tk.END); self.cat.delete(0,tk.END)
    def delete(self):
        for item in self.tree.selection():
            self.total-=float(self.tree.item(item,'values')[1]); self.tree.delete(item)
        self.refresh()
    def refresh(self): self.total_label.config(text=f'Total: {self.total:.2f}')

if __name__=='__main__':
    root=tk.Tk(); ExpenseTracker(root); root.mainloop()
'''
}

class Agent:
    def __init__(self, workspace, model, base_url='http://127.0.0.1:11434', timeout=180):
        self.root=Path(workspace).expanduser().resolve(); self.root.mkdir(parents=True,exist_ok=True)
        if not self.root.is_dir(): raise AgentError('Workspace path is not a folder.')
        self.model=model; self.base_url=base_url.rstrip('/'); self.timeout=timeout; self.last_file=''

    def api(self, path, payload=None):
        data=None if payload is None else json.dumps(payload).encode('utf-8')
        req=urllib.request.Request(self.base_url+path,data=data,headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=self.timeout) as r: return json.loads(r.read().decode('utf-8'))
        except urllib.error.URLError as e: raise AgentError('Could not reach Ollama. Make sure Ollama is running.') from e
        except json.JSONDecodeError as e: raise AgentError('Ollama returned invalid JSON.') from e

    def chat(self, system, user, json_mode=False, temp=.15):
        payload={'model':self.model,'stream':False,'messages':[{'role':'system','content':system},{'role':'user','content':user}], 'options':{'temperature':temp}}
        if json_mode: payload['format']='json'
        data=self.api('/api/chat',payload); content=data.get('message',{}).get('content','').strip()
        if not content: raise AgentError('The model returned an empty response.')
        return content

    def chat_json(self, system, user):
        s=self.chat(system,user,True)
        try: return json.loads(s)
        except json.JSONDecodeError:
            m=re.search(r'\{.*\}',s,re.S)
            if m: return json.loads(m.group(0))
            raise AgentError('The model returned invalid JSON.')

    def safe_rel(self, value):
        raw=str(value or '').strip().strip('"\'')
        if not raw or raw.startswith(('/','\\')) or ':' in raw: raise AgentError('Use a relative file name inside the workspace.')
        parts=[p for p in raw.replace('\\','/').split('/') if p not in ('','.')]
        if not parts or any(p=='..' for p in parts): raise AgentError('Paths outside the workspace are not allowed.')
        return '/'.join(parts)

    def path(self, rel):
        p=(self.root/self.safe_rel(rel)).resolve()
        try: p.relative_to(self.root)
        except ValueError as e: raise AgentError('The requested path is outside the workspace.') from e
        return p

    def files(self, exts=CODE_EXT, limit=200):
        out=[]
        for p in self.root.rglob('*'):
            if p.is_file() and (exts is None or p.suffix.lower() in exts): out.append(p.relative_to(self.root).as_posix())
            if len(out)>=limit: break
        return sorted(out)

    def file_ref(self, text):
        for pat in (r'`([^`]+\.\w+)`',r'"([^"]+\.\w+)"',r"'([^']+\.\w+)'",r'\b([A-Za-z0-9_\-./\\]+\.\w+)\b'):
            m=re.search(pat,text)
            if m: return m.group(1)
        return None

    def pick_file(self, text, explicit=''):
        ref=explicit or self.file_ref(text) or (self.last_file if has(text,RUN_K) and self.last_file else '')
        if ref:
            p=self.path(ref)
            if p.exists() and p.is_file(): return p,p.relative_to(self.root).as_posix()
            matches=[x for x in self.root.rglob(Path(ref).name) if x.is_file()]
            if len(matches)==1: return matches[0],matches[0].relative_to(self.root).as_posix()
            if len(matches)>1: raise AgentError('Multiple files match: '+', '.join(x.relative_to(self.root).as_posix() for x in matches[:8]))
            raise AgentError(f'File does not exist: {ref}')
        fs=self.files()
        if len(fs)==1: return self.path(fs[0]),fs[0]
        raise AgentError('Name the file clearly. Available files: '+(', '.join(fs[:8]) if fs else 'no code files'))

    def unique(self, rel):
        p=self.path(rel)
        if not p.exists(): return p,p.relative_to(self.root).as_posix()
        for i in range(1,1000):
            alt=p.with_name(f'{p.stem}_{i}{p.suffix}')
            if not alt.exists(): return alt,alt.relative_to(self.root).as_posix()
        raise AgentError('Could not find a free file name.')

    def backup(self, p):
        b=p.with_name(f"{p.name}.{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.bak")
        shutil.copy2(p,b); return b.name

    def intent(self, text):
        t=text.lower()
        if has(t,CREATE_K) and not has(t,MODIFY_K): return 'create',''
        if has(t,MODIFY_K): return 'modify',self.file_ref(text) or ''
        if has(t,EXPLAIN_K): return 'explain',self.file_ref(text) or ''
        if has(t,READ_K): return 'read',self.file_ref(text) or ''
        if has(t,RUN_K): return 'run',self.file_ref(text) or self.last_file
        data=self.chat_json('Classify coding-agent request. Return JSON only: {"action":"create|explain|modify|read|run|unclear","file":""}. Use create for making new programs.', f'Request: {text}\nFiles: {json.dumps(self.files()[:80],ensure_ascii=False)}')
        return str(data.get('action','unclear')).lower(),str(data.get('file','') or '')

    def wants_run(self, text): return has(text,RUN_K)
    def wants_console(self, text): return has(text,CONSOLE_K)
    def wants_gui(self, text): return (has(text,GUI_K) or self.wants_run(text)) and not self.wants_console(text)

    def local_template(self, text):
        t=text.lower(); gui=self.wants_gui(text)
        pairs=[('snake_game.py',['snake','الثعبان','ثعبان']),('calculator.py',['calculator','حاسبة','كالكوليتر','آلة حاسبة','اله حاسبه']),('todo_app.py',['todo','to do','مهام','تودو']),('expense_tracker.py',['expense','مصاريف','مصروف','ميزانية','budget'])]
        for name,keys in pairs:
            if gui and any(k in t for k in keys): return [name],TEMPLATES[name],f'Created a verified Tkinter template: {name}'
        return None

    def create(self, text):
        local=self.local_template(text)
        if local: suggestions,content,summary=local
        else:
            sys_prompt='Return JSON only with keys paths, content, summary. Generate one complete source code file. paths is 3 safe relative filenames. No markdown. If user says open/run and does not say console/terminal/CLI, make a Tkinter GUI for Python. Treat ttkinter as tkinter.'
            data=self.chat_json(sys_prompt, f'Request: {text}\nExisting files: {json.dumps(self.files()[:80],ensure_ascii=False)}')
            suggestions=data.get('paths') or data.get('suggested_paths') or ['main.py']
            if isinstance(suggestions,str): suggestions=[suggestions]
            suggestions=[self.safe_rel(x) for x in suggestions if Path(str(x)).suffix][:3] or ['main.py']
            content=strip_fences(data.get('content','')); summary=str(data.get('summary','') or '')
            if not content: raise AgentError('The model did not return code content.')
        rel=self.choose_name(suggestions)
        p,final=self.unique(rel); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(strip_fences(content),encoding='utf-8')
        self.last_file=final; print(f'[created] {final}')
        if summary: print(summary)
        if self.wants_run(text): self.run_file(final,text)

    def choose_name(self, suggestions):
        print('\nSuggested file names:')
        for i,s in enumerate(suggestions,1): print(f'  [{i}] {s}' + (' (default)' if i==1 else ''))
        ans=input('Choose number, type custom name, or press Enter for default: ').strip()
        if not ans: return suggestions[0]
        if ans.isdigit() and 1<=int(ans)<=len(suggestions): return suggestions[int(ans)-1]
        if ans.isdigit(): raise AgentError('Invalid choice number.')
        return self.safe_rel(ans)

    def read(self, text, explicit=''):
        p,rel=self.pick_file(text,explicit)
        if p.suffix.lower() not in TEXT_EXT: raise AgentError('This file type is not handled as UTF-8 text.')
        print(f'[read] {rel}\n'); print(p.read_text(encoding='utf-8'))

    def explain(self, text, explicit=''):
        p,rel=self.pick_file(text,explicit); code=p.read_text(encoding='utf-8')
        print(self.chat('Explain code clearly: purpose, main parts, and how it works.', f'File: {rel}\n\nCode:\n{code}'))

    def modify(self, text, explicit=''):
        p,rel=self.pick_file(text,explicit); old=p.read_text(encoding='utf-8'); bak=self.backup(p)
        data=self.chat_json('Return JSON only with keys updated_content, summary. Rewrite the complete final file. No markdown.', f'Request: {text}\nFile: {rel}\n\nCurrent code:\n{old}')
        new=strip_fences(data.get('updated_content',''))
        if not new: raise AgentError('The model did not return updated code.')
        p.write_text(new,encoding='utf-8'); self.last_file=rel
        print(f'[modified] {rel}\n[backup] {bak}')
        if data.get('summary'): print(data['summary'])
        if self.wants_run(text): self.run_file(rel,text)

    def compile_py(self, rel):
        p=self.path(rel)
        if p.suffix.lower()!='.py': raise AgentError('For safety, this agent only runs Python files.')
        try: py_compile.compile(str(p),doraise=True); return 'OK'
        except py_compile.PyCompileError as e: return 'COMPILE_ERROR:\n'+e.msg

    def repair(self, rel, original_request, error_text):
        p=self.path(rel); old=p.read_text(encoding='utf-8'); bak=self.backup(p)
        prompt='Return JSON only with keys updated_content, summary. Repair this Python file by rewriting the complete file. No markdown. Code must compile. For Tkinter use import tkinter as tk and safe root.after callbacks.'
        data=self.chat_json(prompt, f'Original request: {original_request}\nFile: {rel}\nError:\n{error_text}\n\nBroken code:\n{old}')
        new=strip_fences(data.get('updated_content',''))
        if not new: raise AgentError('The model did not return repaired code.')
        p.write_text(new,encoding='utf-8'); print(f'[repaired] {rel}\n[backup] {bak}')

    def run_capture(self, rel, timeout=6):
        p=self.path(rel)
        try:
            r=subprocess.run([sys.executable,str(p)],cwd=str(self.root),text=True,capture_output=True,timeout=timeout,shell=False)
            return r.returncode, (r.stdout.strip()+('\n' if r.stdout.strip() and r.stderr.strip() else '')+r.stderr.strip()).strip()
        except subprocess.TimeoutExpired: return 0,'TIMEOUT: app is still running; probably GUI/long-running app.'

    def run_file(self, rel, original_request=''):
        p=self.path(rel)
        if p.suffix.lower()!='.py': raise AgentError('For safety, this agent only runs Python files.')
        for attempt in range(2):
            c=self.compile_py(rel)
            if c=='OK': break
            print('[error] '+c); self.repair(rel,original_request,c)
        if self.wants_console(original_request):
            code,out=self.run_capture(rel,12); print(out or f'Exit code: {code}')
            if code!=0: self.repair(rel,original_request,out); code,out=self.run_capture(rel,12); print(out or f'Exit code: {code}')
            return
        subprocess.Popen([sys.executable,str(p)],cwd=str(self.root),shell=False)
        self.last_file=rel; print(f'[launch] {rel}\nLaunched: {rel}')

    def handle(self, text):
        action,file=self.intent(text)
        if action=='create': self.create(text)
        elif action=='modify': self.modify(text,file)
        elif action=='explain': self.explain(text,file)
        elif action=='read': self.read(text,file)
        elif action=='run': self.run_file(file or self.pick_file(text)[1],text)
        else: raise AgentError('Request is unclear. Try: create, explain, modify, read, or run with a file name.')

def ask_workspace():
    default=os.getenv('WORKSPACE_DIR','').strip()
    while True:
        prompt=f'Workspace folder [{default}]: ' if default else 'Workspace folder: '
        value=input(prompt).strip() or default
        if value: return value
        print('[error] Please enter a workspace folder.')

def main():
    load_env(); model=os.getenv('OLLAMA_MODEL','qwen2.5-coder:3b'); base=os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434')
    try: agent=Agent(ask_workspace(),model,base)
    except AgentError as e: print('[error]',e); return 1
    print(f'Workspace: {agent.root}\nModel: {model}\nType exit to stop.')
    while True:
        try:
            text=input('agent> ').strip()
            if text.lower() in {'exit','quit'}: return 0
            if text: agent.handle(text)
        except (AgentError,UnicodeDecodeError) as e: print('[error]',e)
        except KeyboardInterrupt: print(); return 0

if __name__=='__main__': sys.exit(main())
