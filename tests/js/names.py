# Makes the two tables of names in lib/jsbase.txt: names the engine uses itself (JN_) and objects every program has (JP_). Run it by hand after a change:
#   python3 tests/js/names.py > lib/jsbase.txt
names="""length prototype constructor name message stack cause errors value done next return throw get set enumerable configurable writable default raw
index input groups indices lastIndex source flags toString valueOf toJSON then resolve reject callee arguments __proto__ undefined object function string number boolean symbol
bigint true false null NaN Infinity -Infinity Object Array Function Error String Number global ignoreCase multiline dotAll unicode unicodeSets sticky hasIndices
has deleteProperty defineProperty getPrototypeOf setPrototypeOf isExtensible preventExtensions getOwnPropertyDescriptor ownKeys apply construct join size keys add
byteLength byteOffset buffer status reason fulfilled rejected proxy revoke exec year month day hour minute second locale type weekday literal era dayPeriod timeZoneName
promise maxByteLength suppressed error %this %new anonymous Date RegExp Boolean Arguments eval Promise Symbol BigInt transferList Set Map toLocaleString""".split()
protos="""OBJECT FUNCTION ARRAY STRING NUMBER BOOLEAN SYMBOL BIGINT ERROR TYPEERROR RANGEERROR SYNTAXERROR REFERENCEERROR EVALERROR URIERROR AGGREGATE DATE REGEXP MAP SET WEAKMAP WEAKSET
WEAKREF PROMISE BUFFER TYPED VIEW ITERATOR ARRAYITER MAPITER SETITER STRINGITER REGEXPITER GENERATOR ASYNCGEN ASYNCITER FINREG SHARED PROMISECTOR ARRAYCTOR GENFUNC ASYNCFUNC ASYNCGENFUNC
S_ITERATOR S_ASYNCITERATOR S_HASINSTANCE S_TOPRIMITIVE S_TAG S_SPECIES S_UNSCOPABLES S_ISCONCAT S_MATCH S_MATCHALL S_REPLACE S_SEARCH S_SPLIT THROWER EVAL ARRAYVALUES ARRAYITERNEXT
T0 T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 PROMISETHEN REGEXPCTOR REGEXPEXEC ITERHELP WRAPITER SYNCITER ARRAYJOIN OBJTOSTRING MAPSET SETADD DTF NF INTL REGISTRY PROMISERESOLVE REGLASTINPUT SPARE1 SPARE2 SEGMENTS COLLATOR PLURAL LISTF RTF DISPOSABLE""".split()
def out(pre,base,l):
    line=""
    for i,x in enumerate(l):
        n=x.replace('%','P_').replace('-Infinity','MINUS')
        s=f"const {pre}{n} = {base+i*8} "
        if len(line)+len(s)>155: print(line.rstrip()); line=""
        line+=s
    print(line.rstrip())
print("# Places in h of names and objects that every program has, in bytes. Made by tests/js/names.py")
print("use jsobj, jsnum")
out("JN_",256*8,names)
print(f"const JN_COUNT = {len(names)}")
print('data JSNAMES = "'+"\\0".join(names)+'\\0"')
out("JP_",64*8,protos)
assert len(protos)<192 and len(names)<700, (len(protos),len(names))
