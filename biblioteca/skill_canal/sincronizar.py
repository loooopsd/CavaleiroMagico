"""copia o SKILL.md desta pasta para onde cada IA procura. Guarda a versão anterior em arquivo/skill_anterior/ e avisa se alguém editou uma cópia direto."""
import shutil,time,sys
from pathlib import Path
EU=Path(__file__).parent; R=Path('D:/medieval'); G=R/'arquivo/skill_anterior'; G.mkdir(parents=True,exist_ok=True); s=(EU/'SKILL.md').read_text(encoding='utf8')
NOTA='> Cópia gerada. Editar só em `D:\\medieval\\biblioteca\\skill_canal\\SKILL.md` e rodar `sincronizar.py`. Para o GPT: onde aparecer `mcp__Blender`, conector, subagente, Opus ou Sonnet, usar a ferramenta equivalente disponível. Caminhos `D:\\medieval` valem para todos.\n\n'
i=s.index('# ricksclips'); t=s[:i]+NOTA+s[i:]; ult=EU/'.ultima_copia'; velha=ult.read_text(encoding='utf8') if ult.exists() else None
for d in (R/'.claude/skills/ricksclips/SKILL.md',Path('C:/Users/user/.codex/skills/ricksclips/SKILL.md'),R/'para_gpt/ricksclips_SKILL.md'):
    if d.exists():
        a=d.read_text(encoding='utf8')
        if a==t: print('igual',d); continue
        b=G/f"{d.parts[-3] if d.name=='SKILL.md' else 'para_gpt'}_{d.parts[1] if d.parts[1]!='Users' else 'codex'}_{time.strftime('%Y%m%d_%H%M%S')}.md"; shutil.copy(d,b)
        if velha is not None and a!=velha: print('ATENÇÃO: esta cópia foi editada direto; trazer a diferença para a fonte:',d,'→ guardada em',b)
    d.parent.mkdir(parents=True,exist_ok=True); d.write_text(t,encoding='utf8',newline='\n'); print('copiado',d)
ult.write_text(t,encoding='utf8',newline='\n')
