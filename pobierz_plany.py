# -*- coding: utf-8 -*-
"""Pobieranie publicznych planów tygodniowych USOSweb Politechniki Śląskiej.
Python 3.9+, wyłącznie biblioteka standardowa.
"""
import argparse
import datetime as dt
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

def warsaw_now():
    try:
        return dt.datetime.now(ZoneInfo('Europe/Warsaw'))
    except ZoneInfoNotFoundError:
        # Windows bez pakietu tzdata: system musi być ustawiony na czas polski.
        return dt.datetime.now().astimezone()

ROOT = Path(__file__).resolve().parent
BASE = "https://usosweb.polsl.pl/kontroler.php"
ROOMS = [
    ("8",415,30),("101",416,60),("103",1805,None),("106",1474,None),
    ("107",1806,None),("110",1473,40),("201",417,60),("202",418,20),
    ("203",419,20),("209",1804,None),("301",421,48),("302",422,32),
    ("305",423,36),("308",424,30),("401",426,48),("402",427,100),
    ("403",428,32),("406",429,48),("502",430,48),("503",431,32),
    ("506",432,48),("602",433,10),("603",434,16)
]
DAYS = ["Poniedziałek","Wtorek","Środa","Czwartek","Piątek","Sobota","Niedziela"]

def url(room_id):
    return BASE+"?"+urllib.parse.urlencode({
        "_action":"katalog2/jednostki/pokazSale","sala_id":room_id,"plan_format":"html"
    }, safe="/")

def clock(n):
    return f"{n//60:02d}:{n%60:02d}"

def minute(s):
    h,m = map(int,s.split(":"))
    if not (0 <= h <= 24 and 0 <= m < 60 and (h != 24 or m == 0)):
        raise ValueError(f"Błędna godzina: {s}")
    return h*60+m

class PageParser(HTMLParser):
    """Przechowuje wiersze z rozpiętością komórek i tekst nagłówków godzin."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables=[]; self.stack=[]; self.text=[]; self.skip=0
        self.cell=None; self.note=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("script","style"):
            self.skip+=1
        if tag=="table":
            self.stack.append([])
        elif tag=="tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td","th") and self.stack and self.stack[-1]:
            self.cell={"tag":tag,"rs":int(a.get("rowspan") or "1"),
                       "cs":int(a.get("colspan") or "1"),"text":"","note":""}
            self.stack[-1][-1].append(self.cell)
        elif tag=="span" and self.cell is not None and "note" in a.get("class","").split():
            self.note=True
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.skip=max(0,self.skip-1)
        if tag=="span": self.note=False
        if tag in ("td","th"): self.cell=None;self.note=False
        if tag=="table" and self.stack:
            self.tables.append(self.stack.pop())
    def handle_data(self,data):
        if self.skip:return
        self.text.append(data)
        if self.cell is not None:
            self.cell["text"]+=data
            if self.note: self.cell["note"]+=data

def norm(s):return " ".join(s.split())

def parse_page(source, room, expected_monday=None):
    p=PageParser();p.feed(source);p.close()
    text=norm(" ".join(p.text))
    if not re.search(r"Plan zajęć odbywających się w sali\s+"+re.escape(room)+r"(?!\d)",text):
        raise ValueError("Brak właściwego nagłówka sali; możliwa zmiana strony albo błąd dostępu.")
    if "BU/0019" not in text:
        raise ValueError("Nie znaleziono identyfikatora budynku BU/0019.")
    dates=set(re.findall(r"(\d{4}-\d{2}-\d{2})\s*[-–]\s*(\d{4}-\d{2}-\d{2})",text))
    weeks=[]
    for a,b in dates:
        first,last=dt.date.fromisoformat(a),dt.date.fromisoformat(b)
        if first.weekday()==0 and (last-first).days==6:weeks.append(first)
    if len(weeks)!=1:raise ValueError("Brak jednoznacznego zakresu tygodnia.")
    monday=weeks[0]
    if expected_monday is not None and monday!=expected_monday:
        raise ValueError(f"Nieoczekiwany tydzień: {monday}; oczekiwano {expected_monday}.")
    candidates=[t for t in p.tables if t and any(norm(c["text"]) in DAYS for c in t[0])]
    if len(candidates)!=1:
        raise ValueError("Brak jednoznacznej tabeli tygodniowej (także pustej); dostępność niepotwierdzona.")
    rows=candidates[0]; header=rows[0]
    day_by_col={}; col=0; visible_days=[]
    for cell in header:
        label=norm(cell["text"])
        if label in DAYS:
            idx=DAYS.index(label);visible_days.append(idx)
            for x in range(col,col+cell["cs"]):day_by_col[x]=idx
        elif col!=0 or label:
            raise ValueError("Nieznany nagłówek kolumny.")
        col+=cell["cs"]
    if not visible_days or len(set(visible_days))!=len(visible_days):raise ValueError("Błędne dni tygodnia.")
    width=col
    active=[0]*width
    placed=[]; time_rows=[]
    for ri,row in enumerate(rows[1:],1):
        col=0
        for c in row:
            while col<width and active[col]>ri:col+=1
            if c["rs"]<1 or c["cs"]<1 or col+c["cs"]>width:
                raise ValueError("Błędna rozpiętość komórki.")
            if any(active[x]>ri for x in range(col,col+c["cs"])):raise ValueError("Nakładająca się siatka.")
            for x in range(col,col+c["cs"]):active[x]=ri+c["rs"]
            value=norm(c["text"])
            if col==0:
                if not re.fullmatch(r"\d{1,2}:\d{2}",value):raise ValueError("Nieznana etykieta osi czasu.")
                time_rows.append((ri,minute(value)))
            else:
                day_set={day_by_col.get(x) for x in range(col,col+c["cs"])}
                if len(day_set)!=1 or None in day_set:raise ValueError("Komórka przecina kolumny dni.")
                if value:
                    note=norm(c["note"])
                    m=re.match(r"^(\d{1,2}:\d{2})\s*,",note)
                    if not m:raise ValueError("Nieznany niepusty blok planu.")
                    placed.append((ri,c["rs"],day_set.pop(),minute(m.group(1))))
            col+=c["cs"]
        if any(end<=ri for end in active):raise ValueError("Niekompletna siatka wiersza.")
    if len(time_rows)<2:raise ValueError("Brak wystarczających etykiet osi.")
    # Zgodność faktycznych etykiet z pięciominutową siatką, nie założenie o początku o 7.
    r0,t0=time_rows[0]
    if any((ri-r0)*5!=t-t0 for ri,t in time_rows):
        raise ValueError("Siatka czasu nie ma potwierdzonego kroku 5 minut.")
    events=[]
    known=[(monday+dt.timedelta(days=d)).isoformat() for d in visible_days]
    for ri,rs,day,start in placed:
        if start != t0+(ri-r0)*5:raise ValueError("Godzina bloku nie zgadza się z osią.")
        end=start+5*rs
        if end>1440 or ri+rs>len(rows):raise ValueError("Koniec bloku wykracza poza dzień lub tabelę.")
        events.append({"data":(monday+dt.timedelta(days=day)).isoformat(),
                       "poczatek":clock(start),"koniec":clock(end)})
    return monday,known,sorted(events,key=lambda e:(e["data"],e["poczatek"],e["koniec"]))

OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

def get_page(room_id):
    request=urllib.request.Request(url(room_id),headers={
      "User-Agent":"Mozilla/5.0",
      "Accept":"text/html,application/xhtml+xml"
    })
    with OPENER.open(request,timeout=18) as response:
        if response.status!=200:raise ValueError(f"HTTP {response.status}")
        content=response.read(5_000_001)
        if len(content)>5_000_000:raise ValueError("Nadmierny rozmiar strony.")
        return content.decode(response.headers.get_content_charset() or "utf-8",errors="strict")

def empty_dataset():
    return {"version":1,"source":"Brak pobranego planu","updated_at":None,"week_start":None,
            "rooms":[{"sala":r,"sala_id":str(i),"miejsca":n,
                      "url":url(i),"days":[],"events":[],"error":"Nie pobrano"}
                     for r,i,n in ROOMS]}

def run(offline_dir=None):
    data=empty_dataset()
    data["source"]="USOSweb Politechniki Śląskiej – plan tygodniowy"
    now=warsaw_now()
    expected=now.date()-dt.timedelta(days=now.weekday())
    data["week_start"]=expected.isoformat()
    for i,room in enumerate(data["rooms"],1):
        print(f'[{i:02d}/{len(ROOMS)}] Sala {room["sala"]}: ',end="",flush=True)
        try:
            if offline_dir:
                source=(offline_dir/(room["sala_id"]+".html")).read_text(encoding="utf-8")
            else:source=get_page(room["sala_id"])
            _,days,events=parse_page(source,room["sala"],expected)
            room.update(days=days,events=events,error=None)
            print(f"OK ({len(events)} bloków, {len(days)} dni)",flush=True)
        except Exception as exc:
            room["error"]=str(exc)
            print(f"BRAK DANYCH – {exc}",flush=True)
        if not offline_dir and i<len(ROOMS):time.sleep(1.0)
    data["updated_at"]=warsaw_now().isoformat(timespec="seconds")
    return data

def save(data, output_dir=ROOT, json_only=False):
    raw=json.dumps(data,ensure_ascii=False,indent=2)
    target=output_dir/"plan_sal.json"
    app=output_dir/"plan_zajetosci.html"
    if json_only:
        temp=target.with_suffix(".json.tmp")
        temp.write_text(raw,encoding="utf-8")
        temp.replace(target)
        return
    # Plik HTML zawiera aktualną kopię JSON, więc działa bez serwera i bez CORS.
    source=app.read_text(encoding="utf-8")
    safe=raw.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    pattern=r'(<script id="embedded-data" type="application/json">).*?(</script>)'
    result,n=re.subn(pattern,lambda m:m.group(1)+"\n"+safe+"\n"+m.group(2),source,count=1,flags=re.S)
    if n!=1:raise RuntimeError("Nie znaleziono bloku danych w pliku HTML.")
    for path,content in [(target,raw),(app,result)]:
        temp=path.with_suffix(path.suffix+".tmp")
        temp.write_text(content,encoding="utf-8")
        temp.replace(path)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline-dir",type=Path,help="Test na zapisanych stronach HTML (bez połączenia)")
    parser.add_argument("--output-dir",type=Path,default=ROOT,help="Folder publiczny zawierający plan_sal.json")
    parser.add_argument("--json-only",action="store_true",help="Aktualizuj tylko JSON, bez zmieniania HTML")
    args=parser.parse_args()
    if not args.output_dir.is_dir():parser.error("Folder docelowy nie istnieje.")
    data=run(args.offline_dir)
    ok=sum(not r["error"] for r in data["rooms"])
    save(data,args.output_dir,args.json_only)
    print(f"\nZaktualizowano: {ok}/{len(ROOMS)} sal. Reszta: brak danych.\nOtwórz plan_zajetosci.html.")
    return 0 if ok else 1

if __name__=="__main__":
    sys.exit(main())
