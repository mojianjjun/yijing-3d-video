"""
可移植性检查：技能换一个 Agent 工具（Claude Code / Codex / ZCode）或换一台机器还能不能用。
本机没装其他 Agent 命令行时，这是能做的最近一步：查文档里有没有宿主特有的工具名、脚本里有没有写死的绝对路径。

  python portability_check.py
检查三件事：
  1. SKILL.md 与 references/*.md 不引用宿主特有工具（subagent、Skill 工具、read_page、present_files、ask_user_question 等），
     流程里凡是要「派一个子代理」的地方，写成任何 Agent 都能执行的说法。
  2. tools/*.py 与 template/scripts/* 不含写死的本机绝对路径（允许：默认值、注释、--help 文案里的示例）。
  3. bash 环境有 scaffold.sh，与 scaffold.ps1 对等。
退出码：有问题 1，否则 0。
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
HOST_TOOLS = ['subagent', 'subagent_fork', 'Skill(', 'skill(', 'read_page', 'present_files', 'ask_user_question', 'browser_snapshot', 'win_bash', 'ssh_exec', 'dsh_', 'DSH']
problems = []
# 1 文档
for rel in ['SKILL.md'] + [os.path.join('references', f) for f in os.listdir(os.path.join(ROOT, 'references')) if f.endswith('.md')]:
    p = os.path.join(ROOT, rel)
    for i, l in enumerate(open(p, encoding='utf-8'), 1):
        for t in HOST_TOOLS:
            if t in l: problems.append(f'{rel}:{i} 引用宿主特有工具「{t}」：{l.strip()[:70]}')
# 2 脚本绝对路径（排除 default=、默认、注释行、示例）
for d in ('tools', os.path.join('template', 'scripts')):
    for f in os.listdir(os.path.join(ROOT, d)):
        if not f.endswith(('.py', '.ps1', '.sh')): continue
        p = os.path.join(ROOT, d, f)
        for i, l in enumerate(open(p, encoding='utf-8', errors='ignore'), 1):
            # 盘符后必须是路径分隔（D:\ 或 D:/），排除正则转义（I:\s*）与环境变量默认值（WINDIR）
            if re.search(r"(?<![A-Za-z])[A-Z]:[\\/](?![sSwWdD]\b)", l) and not re.search(r'default=|默认|YJ_PROJECT|WINDIR|^\s*#|usage|用法|示例|--project', l):
                problems.append(f'{os.path.join(d, f)}:{i} 写死绝对路径：{l.strip()[:70]}')
# 3 scaffold.sh
if not os.path.exists(os.path.join(ROOT, 'scripts', 'scaffold.sh')): problems.append('scripts/scaffold.sh 不存在：bash 环境无法建工程')
print(f'可移植性检查：问题 {len(problems)} 条'); [print('  ' + x) for x in problems]
sys.exit(1 if problems else 0)
