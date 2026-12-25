# makes the numbered words of the parser (JW_) and the names of the engine (JN_): run by hand when a word is added
res="break case catch class const continue debugger default delete do else enum export extends false finally for function if import in instanceof new null return super switch this throw true try typeof var void while with".split()
strict="implements interface let package private protected public static yield".split()
ctx="await async of get set eval arguments constructor prototype target meta from as accessor name use undefined %this %new %func %home".split()
w=res+strict+ctx
print("# Words the parser knows, by their number: made by tests/js/words.py")
line=""
for i,x in enumerate(w):
    n=x.replace('%','P_')
    s=f"const JW_{n} = {i+1} "
    if len(line)+len(s)>150: print(line); line=""
    line+=s
print(line)
print(f"const JW_RESERVED = {len(res)} const JW_STRICT = {len(res)+len(strict)}")
print('data JWORDS = "'+"\\0".join(w).replace("\\0u","\\0u")+'\\0"')
