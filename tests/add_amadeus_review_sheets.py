from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
f=P/'tests/review_sheets.py'
s=f.read_text(encoding='utf-8')
marker='report={}\n'
assert marker in s and "counts.update(" not in s
s=s.replace(marker,"counts.update({'amadeus_hinge':24,'amadeus_morph':24,'amadeus_f03':24,'amadeus_cycle':96})\n"+marker)
f.write_text(s,encoding='utf-8')
