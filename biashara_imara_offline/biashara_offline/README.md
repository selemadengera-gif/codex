# Biashara Imara — mfumo wa usimamizi wa biashara wa ndani

Mfumo huu ni programu ya wavuti inayotumia Flask na SQLite. Inafanya kazi bila intaneti baada ya Python na tegemezi kusakinishwa. Hifadhidata inabaki kwenye kompyuta inayoendesha seva (`instance/biashara.sqlite3`); kivinjari ni kiolesura tu.

## Mahitaji
- Python 3.10 au mpya zaidi.
- Kompyuta ya ndani inayoweza kuwashwa kama seva.
- Mara ya kwanza, sakinisha Flask na pytest kwa kutumia kifurushi cha Python kilichopakuliwa mapema au mazingira yenye intaneti. Baada ya hapo mfumo hauhitaji intaneti.

## Usakinishaji na uanzishaji
1. Fungua ZIP kwenye folda, kisha fungua terminal ndani ya folda `biashara_offline`.
2. Tengeneza mazingira: `python -m venv .venv`
3. Washa mazingira:
   - Windows: `.venv\\Scripts\\activate`
   - Linux/macOS: `source .venv/bin/activate`
4. Sakinisha tegemezi: `pip install -r requirements.txt`
5. (Muhimu kwa uzalishaji) Weka siri ya kikao:
   - Linux/macOS: `export SECRET_KEY='weka-siri-nzito-ya-kipekee'`
   - Windows PowerShell: `$env:SECRET_KEY='weka-siri-nzito-ya-kipekee'`
6. Anzisha: `python run.py`
7. Fungua `http://127.0.0.1:5000` kwenye kivinjari. Hifadhidata na akaunti ya awali hutengenezwa moja kwa moja.

## Kuingia kwa mara ya kwanza
- Jina la mtumiaji: `admin`
- Nywila: `Badili123!`
- Badilisha nywila mara moja kupitia **Mipangilio na usalama**. Tumia `SECRET_KEY` ya kipekee kabla ya matumizi halisi.

## Ufikiaji kupitia LAN
1. Unganisha kompyuta ya seva na simu/kompyuta nyingine kwenye mtandao mmoja wa ndani (router/hotspot).
2. Pata anwani ya IP ya kompyuta ya seva (kwa mfano `192.168.1.20`).
3. Ruhusu TCP port `5000` kwenye firewall ya kompyuta ya seva kwa mtandao binafsi tu.
4. Kwenye kifaa kingine fungua `http://192.168.1.20:5000`.
5. Usifungue port hii moja kwa moja kwenye intaneti. Kwa matumizi ya taasisi, weka HTTPS/reverse proxy na uimarishaji wa seva.

## Moduli na data
- **Dashibodi:** mauzo, manunuzi, matumizi, matokeo halisi ya uendeshaji na arifa za stoku ndogo kwa kipindi.
- **Bidhaa na stoku:** SKU, jina, kategoria, gharama, bei, idadi na kiwango cha chini; utafutaji wa haraka.
- **Wateja:** majina, simu, barua pepe na anuani.
- **Wasambazaji:** majina, simu, barua pepe na anuani.
- **Mauzo:** bidhaa, idadi, bei ya kuuza, punguzo, kodi, kiasi kilicholipwa na salio; hupunguza stoku kwa muamala mmoja.
- **Manunuzi:** bidhaa, idadi, gharama, punguzo, kodi na malipo; huongeza stoku na kusasisha gharama ya sasa ya bidhaa.
- **Matumizi:** gharama za uendeshaji.
- **Ripoti:** mauzo, manunuzi, hali ya stoku na muhtasari wa faida/hasara; inaweza kuchapishwa kwa kivinjari.
- **CSV:** bidhaa, mauzo, manunuzi na matumizi zinaweza kuhamishwa.
- **Mipangilio:** kubadilisha akaunti ya msimamizi, nakala/rejesho la SQLite na kumbukumbu za shughuli.

## Dhana na hesabu
- Usakinishaji mmoja unasimamia biashara moja.
- Sarafu chaguomsingi ni TZS; thamani za fedha huhifadhiwa kama namba kamili za senti (cents) ili kuepuka makosa ya floating-point.
- Kodi chaguomsingi ni 18% na inaweza kubadilishwa kwenye `biashara/__init__.py` (`TAX_RATE`). Badilisha kulingana na sheria na hali ya biashara yako.
- Mfumo huhesabu kodi juu ya jumla baada ya punguzo.
- Faida ya dashibodi ni makadirio ya mauzo ukiondoa gharama iliyohifadhiwa ya bidhaa zilizouzwa na matumizi. Si taarifa ya kodi iliyokaguliwa.
- Mfumo huu haujumuishi malipo ya kielektroniki, ankara za kisheria za EFD, mishahara, multi-currency, multi-branch au uhasibu wa double-entry.

## Backup na restore
- Msimamizi: **Mipangilio → Pakua nakala** ili kupakua SQLite.
- Hifadhi nakala nje ya kompyuta ya seva na linda faili hilo.
- Kurejesha: chagua faili `.sqlite3` au `.db` kupitia sehemu ya **Rejesha hifadhidata**. Rejesho hubadilisha data ya sasa; hakikisha una nakala ya sasa kwanza. Mfumo hukagua uadilifu wa faili kabla ya kulikubali.

## Majaribio
Sakinisha pytest kisha endesha: `pytest -q`

Majaribio yanashughulikia ubadilishaji wa fedha kuwa senti, punguzo, kodi, faida ya bidhaa, kuingia na kuhifadhi bidhaa.

## Usalama na uendeshaji
- Nywila huhifadhiwa kwa hash salama kupitia Werkzeug.
- Majukumu ya `admin` na `staff` yapo kwenye schema; akaunti ya awali ni admin. Katika toleo hili, usajili wa watumiaji wa ziada haujawezeshwa kwenye kiolesura.
- Hifadhi `SECRET_KEY` nje ya msimbo na zuia ufikiaji wa port kwa LAN inayoaminika.
- Tumia backup za mara kwa mara. Kwa matumizi ya uzalishaji ya taasisi, fanya ukaguzi wa usalama, sera ya faragha, HTTPS, udhibiti wa akaunti za wafanyakazi na majaribio ya kurejesha nakala.

## Muundo wa folda
```
biashara_offline/
├── biashara/
│   ├── __init__.py
│   ├── db.py
│   ├── finance.py
│   ├── routes.py
│   ├── templates/
│   └── static/style.css
├── tests/
├── requirements.txt
├── run.py
└── README.md
```
